"""Operación en vivo del Proyecto C (PLAN.md, C.7 y C.10): sello del plan y liquidación.

`plan` (workflow `bess-plan`, antes de la compuerta de las 08:00 locales de D−1):
1. D = mañana en hora local. Si `predictions/bess/D.json` ya existe, no hace nada (el cron de
   respaldo nunca re-sella ni pisa un sello).
2. Completa el almacén con el CMg **en línea** horario de las 8 barras, desde D−2 hacia atrás
   (máximo `BACKFILL_DAYS` días). No depende de que otro workflow haya corrido: si `settle` ya
   bajó D−2, no gasta llamadas.
3. Pronostica y resuelve con las estrategias congeladas del vivo (S3 k = 4, S2 y S1b), en las
   8 barras, con la batería `REFERENCE`, con la historia truncada a lo disponible en `gate(D)`.
   El SoC inicial de cada estrategia es el SoC final de lo ejecutado el día anterior.
4. Escribe el JSON con el plan horario, los precios pronosticados (solo derivados propios: S2
   repite el CMg de D−2, que es dato de terceros, así que sus precios no se publican),
   `emitido_el` (UTC), la compuerta, `antes_de_compuerta`, `tardio` y la huella del código.
   Un plan emitido después de la compuerta queda con `tardio: true` y no cuenta como sello.

`settle` (workflow `bess-settle`, diario): para cada plan de un día ya terminado, liquidación
**provisoria** con el CMg en línea (D+1) y **definitiva** con el CMg real (desde ~D+15, cuando
la API lo publica completo). Escribe `predictions/bess/settled/D.json` con el margen de cada
estrategia y el del techo del día (LP de 24 h con los precios reales, s0 = s_min, valor final
0). Antes de liquidar llama a `split.check_scored_day(D)`: solo pasan los días `live`. Un día
con plan tardío se liquida, en todas las estrategias, con el plan de S3 (C.10).

El almacén (CMg de terceros) vive fuera del repo público, en `$BESS_STORE_DIR` (por defecto
`data/store/bess`): `cmg_online_hourly/AAAA-MM.parquet` y `cmg_real_hourly/AAAA-MM.parquet`.
Las páginas crudas de la API van a `$BESS_RAW_DIR` (por defecto la caché de `ingest.cmg`).
Ningún JSON público lleva precios de terceros: solo planes, pronósticos propios y márgenes.

CLI:
    uv run python -m energia.bess.live plan [--now ISO --dry-run] [--max-calls N]
    uv run python -m energia.bess.live settle [--dry-run] [--max-calls N]
    uv run python -m energia.bess.live seed --from HIST.parquet --kind real
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import logging
import os
import shutil
import sys
import types
from collections.abc import Callable, Iterator
from dataclasses import asdict
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from energia.bess import split
from energia.bess.backtest import code_fingerprint, plan_day
from energia.bess.battery import REFERENCE, Battery
from energia.bess.contracts import TZ, day_index, gate, last_complete_price_day
from energia.bess.optimizer import SOLVERS, margin
from energia.bess.strategies import (
    LastAvailableDay,
    SeasonalNaive,
    SimpleRule,
    available_at_gate,
    daily_profiles,
)
from energia.ingest import cmg, http
from energia.ingest.http import FetchError

log = logging.getLogger(__name__)

STORE_ENV = "BESS_STORE_DIR"
RAW_ENV = "BESS_RAW_DIR"
DEFAULT_STORE = Path("data/store/bess")
PRED_DIR = Path("predictions/bess")
SETTLED_SUBDIR = "settled"
KINDS = ("online", "real")

BACKFILL_DAYS = 35  # D−2 y los 34 anteriores (S3 con k = 4 usa 28)
REAL_LAG_DAYS = 15  # desde D+15 se intenta el CMg real (el CEN lo publica ~D+18)
REAL_MIN_ROWS = 100_000  # filas del día en la API real para darlo por publicado (~150 mil)
MAX_REAL_DAYS_PER_RUN = 2  # días reales nuevos por corrida de settle (≈ 10 llamadas cada uno)
DEADLINE_MARGIN = timedelta(minutes=15)  # el relleno se corta 15 min antes de la compuerta
S3_NAME = "S3(k=4)"
SOLVER = "linprog"
TERMINAL = "free"
DIGITS_MW = 4
DIGITS_USD = 2

Fetcher = Callable[[str, date], pd.DataFrame]
RealReady = Callable[[date], bool]


def live_strategies() -> list:
    """Estrategias congeladas del vivo. Instancias nuevas por barra (S1b guarda caché)."""
    return [SeasonalNaive(k=4), LastAvailableDay(), SimpleRule.monthly()]


def store_dir() -> Path:
    return Path(os.environ.get(STORE_ENV) or DEFAULT_STORE)


def raw_dir() -> Path:
    return Path(os.environ.get(RAW_ENV) or cmg.RAW_V4_DIR)


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _iso_utc(t: datetime) -> str:
    return t.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


# ---------------------------------------------------------------- presupuesto de llamadas


class BudgetExhausted(RuntimeError):
    """Se agotó el presupuesto de llamadas a la API."""


class CallBudget:
    """Cuenta las llamadas HTTP reales (cada reintento cuenta) y corta al llegar al tope."""

    def __init__(self, max_calls: int | None):
        self.max_calls = max_calls
        self.used = 0

    @contextlib.contextmanager
    def active(self) -> Iterator[CallBudget]:
        real = http.requests
        if self.max_calls is None:
            yield self
            return

        def get(*args, **kwargs):
            if self.used >= self.max_calls:
                raise BudgetExhausted(f"presupuesto de {self.max_calls} llamadas agotado")
            self.used += 1
            return real.get(*args, **kwargs)

        http.requests = types.SimpleNamespace(get=get, RequestException=real.RequestException)
        try:
            yield self
        finally:
            http.requests = real


# ---------------------------------------------------------------- almacén


class Store:
    """CMg horario de las 8 barras en parquet mensuales (mes de la hora local)."""

    def __init__(self, root: Path | str):
        self.root = Path(root)

    def path(self, kind: str, month: str) -> Path:
        return self.root / f"cmg_{kind}_hourly" / f"{month}.parquet"

    @staticmethod
    def _months(first: date, last: date) -> list[str]:
        out, m = [], date(first.year, first.month, 1)
        while m <= last:
            out.append(f"{m:%Y-%m}")
            m = date(m.year + (m.month == 12), m.month % 12 + 1, 1)
        return out

    def read(self, kind: str, first: date, last: date) -> pd.DataFrame:
        parts = [pd.read_parquet(p) for m in self._months(first, last)
                 if (p := self.path(kind, m)).exists()]
        parts = [p for p in parts if not p.empty]
        if not parts:
            return pd.DataFrame(columns=cmg.HOURLY_COLS)
        df = pd.concat(parts, ignore_index=True)
        df["ts_utc"] = pd.to_datetime(df["ts_utc"], utc=True)
        local = df["ts_utc"].dt.tz_convert(TZ)
        keep = (local.dt.date >= first) & (local.dt.date <= last)
        return df[keep].reset_index(drop=True)

    def upsert(self, kind: str, new: pd.DataFrame) -> None:
        if new.empty:
            return
        new = new.copy()
        new["ts_utc"] = pd.to_datetime(new["ts_utc"], utc=True)
        months = new["ts_utc"].dt.tz_convert(TZ).dt.strftime("%Y-%m")
        for month, part in new.groupby(months):
            p = self.path(kind, str(month))
            p.parent.mkdir(parents=True, exist_ok=True)
            old = pd.read_parquet(p) if p.exists() else None
            df = part if old is None or old.empty else pd.concat([old, part], ignore_index=True)
            df["ts_utc"] = pd.to_datetime(df["ts_utc"], utc=True)
            df = (df.drop_duplicates(["barra", "ts_utc"], keep="last")
                  .sort_values(["barra", "ts_utc"]))
            df["ts_local_inicio"] = df["ts_utc"].dt.tz_convert(TZ)
            if "n_cuartos" in df:
                df["n_cuartos"] = pd.array(df["n_cuartos"], dtype="Int64")
            tmp = p.with_suffix(".tmp")
            df[cmg.HOURLY_COLS].reset_index(drop=True).to_parquet(tmp, index=False)
            tmp.replace(p)

    def day_complete(self, kind: str, d: date) -> bool:
        """Las 8 barras con todas las horas del día (en el día de 25 h basta con 24)."""
        df = self.read(kind, d, d)
        need = min(len(day_index(d)), 24)
        if df.empty:
            return False
        counts = df.groupby("barra")["ts_utc"].nunique()
        return all(int(counts.get(b, 0)) >= need for b in cmg.BARRAS)

    def series(self, barra: str, first: date, last: date, kind: str | None = None) -> pd.Series:
        """Precios horarios de `barra` (índice local). Sin `kind`: en línea, rellenado con real."""
        kinds = [kind] if kind else ["online", "real"]
        out: pd.Series | None = None
        for k in kinds:
            df = self.read(k, first, last)
            df = df[df["barra"] == barra]
            if df.empty:
                s = pd.Series(dtype=float, index=pd.DatetimeIndex([], tz=TZ))
                out = s if out is None else out
                continue
            s = pd.Series(df["cmg_usd_mwh"].to_numpy(float),
                          index=pd.DatetimeIndex(df["ts_utc"]).tz_convert(TZ))
            s = s[~s.index.duplicated(keep="last")]
            out = s if out is None else out.combine_first(s)
        assert out is not None
        return out.sort_index().rename(barra)

    def versions(self, kind: str, d: date) -> list[str]:
        df = self.read(kind, d, d)
        return sorted({str(v) for v in df["version"].dropna()}) if not df.empty else []


# ---------------------------------------------------------------- descarga (API v4)


def v4_fetcher(raw: Path | None = None) -> Fetcher:
    """Baja un día (9 llamadas con `limit` 18.000) y devuelve el horario de las 8 barras."""
    raw = Path(raw or raw_dir())

    def fetch_day(kind: str, d: date) -> pd.DataFrame:
        paths = cmg.download_day(kind, d, raw_dir=raw)
        rows: list[dict] = []
        stamps: list[str] = []
        for p in paths:
            rows.extend(json.loads(p.read_text(encoding="utf-8")).get("data") or [])
            stamps.append(cmg._descargado_el(p))
        q = cmg.parse_v4_rows(rows, max(stamps) if stamps else None)
        h = cmg.to_hourly(q, f"v4_{kind}")
        if not h.empty:
            h = h[pd.to_datetime(h["ts_utc"], utc=True).dt.tz_convert(TZ).dt.date == d]
        return h

    return fetch_day


def v4_real_ready(raw: Path | None = None) -> RealReady:
    """1 llamada con `limit=1`: `totalPages` es el número de filas del día en la API real."""
    raw = Path(raw or raw_dir())

    def ready(d: date) -> bool:
        url = f"{cmg.BASE_URL}/{cmg.RESOURCES['real']}/v4/findByDate"
        params = {"startDate": str(d), "endDate": str(d), "page": 0, "limit": 1}
        payload = http.fetch(url, params, raw / "probe" / f"real_{d}.json",
                             cmg.MIN_INTERVAL_S, refresh=True)
        return int(payload.get("totalPages") or 0) >= REAL_MIN_ROWS

    return ready


def _drop_raw_day(kind: str, d: date, raw: Path) -> None:
    """Borra la caché cruda de un día incompleto para que la próxima corrida lo repita."""
    day_dir = cmg.page_path(kind, d, 0, raw).parent
    if day_dir.exists():
        shutil.rmtree(day_dir, ignore_errors=True)


def ensure_day(store: Store, kind: str, d: date, fetcher: Fetcher,
               raw: Path | None = None) -> bool:
    """Trae `d` si no está completo. Propaga `BudgetExhausted`; un `FetchError` da False."""
    if store.day_complete(kind, d):
        return True
    try:
        store.upsert(kind, fetcher(kind, d))
    except FetchError as exc:
        log.warning("no pude bajar %s %s: %s", kind, d, exc)
        return False
    ok = store.day_complete(kind, d)
    if not ok:
        log.warning("%s %s quedó incompleto; se repetirá", kind, d)
        if raw is not None:
            _drop_raw_day(kind, d, raw)
    return ok


def backfill(store: Store, kind: str, days: list[date], fetcher: Fetcher, *,
             deadline: datetime | None = None, clock: Callable[[], datetime] = _utc_now,
             raw: Path | None = None) -> dict:
    """Completa `days` (en el orden dado). Se detiene sin error al agotar presupuesto o plazo."""
    rep: dict[str, list[str]] = {"bajados": [], "ya_estaban": [], "faltan": []}
    stop = None
    for d in days:
        if store.day_complete(kind, d):
            rep["ya_estaban"].append(str(d))
            continue
        if stop is None and deadline is not None and clock() >= deadline:
            stop = "plazo"
        if stop:
            rep["faltan"].append(str(d))
            continue
        try:
            ok = ensure_day(store, kind, d, fetcher, raw)
        except BudgetExhausted:
            stop = "presupuesto"
            ok = False
        rep["bajados" if ok else "faltan"].append(str(d))
    rep["corte"] = [stop] if stop else []
    return rep


# ---------------------------------------------------------------- plan


def plan_path(out_dir: Path, d: date) -> Path:
    return Path(out_dir) / f"{d.isoformat()}.json"


def _load(path: Path) -> dict | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def _write_json(path: Path, doc: dict, *, overwrite: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not overwrite:
        raise FileExistsError(f"{path} ya existe: un sello no se pisa")
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tmp.replace(path)


def executed(doc: dict | None, strategy: str, barra: str) -> dict | None:
    """Plan que se ejecutó ese día: el propio si hubo sello; si fue tardío, el de S3 (C.10)."""
    if doc is None:
        return None
    name = S3_NAME if doc.get("tardio") else strategy
    return doc.get("estrategias", {}).get(name, {}).get(barra)


def _soc_path(soc0: float, c: np.ndarray, dis: np.ndarray, b: Battery) -> np.ndarray:
    soc = soc0 + np.cumsum(b.eta_charge * c - dis / b.eta_discharge)
    return np.clip(soc, b.soc_min_mwh, b.soc_max_mwh)


def _code() -> dict:
    fp = code_fingerprint()
    fp["live_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    return fp


def _uses_protected_prices(d: date, lookback_days: int = 400) -> bool:
    """True si la ventana de historia de las estrategias del vivo (hasta 400 días antes de D)
    toca la prueba final o la réplica protegidas."""
    first = d - timedelta(days=lookback_days)
    return first <= split.REPLICA_END and last_complete_price_day(d) >= split.TEST_START


def _rounded(x, digits: int) -> list[float]:
    return [round(float(v), digits) for v in np.asarray(x, dtype=float)]


def build_plan(d: date, store: Store, prev: dict | None, battery: Battery = REFERENCE) -> dict:
    """Planes de D por estrategia y barra (sin metadatos de emisión)."""
    last = last_complete_price_day(d)
    first = d.replace(day=1) - timedelta(days=2 + 366)  # ventana de S1b con holgura
    estr: dict[str, dict] = {}
    errores: list[str] = []
    datos: dict[str, dict] = {}
    for barra in cmg.BARRAS:
        hist = available_at_gate(store.series(barra, first, last), d)
        s3_days, _ = daily_profiles(hist, last - timedelta(days=27), last)
        datos[barra] = {"dias_ventana_S3": len(s3_days),
                        "tiene_D_menos_2": bool(daily_profiles(hist, last, last)[0])}
        for strat in live_strategies():
            prev_exec = executed(prev, strat.name, barra)
            soc0 = float(prev_exec["soc_final_mwh"]) if prev_exec else battery.soc_min_mwh
            try:
                p = plan_day(strat, hist, d, battery, soc0, solver=SOLVER, terminal=TERMINAL)
            except (ValueError, RuntimeError) as exc:
                errores.append(f"{strat.name} {barra}: {exc}")
                continue
            c = np.round(np.asarray(p["charge"], float), DIGITS_MW)
            dis = np.round(np.asarray(p["discharge"], float), DIGITS_MW)
            soc = _soc_path(soc0, c, dis, battery)
            entry: dict = {
                "soc_inicial_mwh": round(soc0, DIGITS_MW),
                "carga_mw": _rounded(c, DIGITS_MW),
                "descarga_mw": _rounded(dis, DIGITS_MW),
                "soc_final_mwh": round(float(soc[-1]), DIGITS_MW),
                "objetivo_plan_usd": (None if p["plan_objective"] is None
                                      else round(float(p["plan_objective"]), DIGITS_USD)),
            }
            if isinstance(strat, LastAvailableDay):
                # S2 = CMg de D−2 tal cual: dato de terceros, no se publica.
                entry["precio_pronosticado_usd_mwh"] = None
            elif not split.final_test_open() and _uses_protected_prices(d):
                # Decisión 2026-12-15: el pronóstico se calcula con precios de la réplica
                # protegida (2026-01..11). La estrategia congelada puede consumirlos como
                # entrada, pero sus precios pronosticados no se publican hasta abrir la prueba:
                # serían un resumen visible de ese tramo. El plan (carga/descarga) sí se sella.
                entry["precio_pronosticado_usd_mwh"] = None
                entry["precio_oculto_hasta_abrir_prueba"] = True
            elif p["forecast"] is not None:
                entry["precio_pronosticado_usd_mwh"] = _rounded(p["forecast"], DIGITS_USD)
            if isinstance(strat, SimpleRule):
                blocks = strat.blocks_for(d, hist, battery)
                f1 = d.replace(day=1)
                l1 = last_complete_price_day(f1)
                n, _ = daily_profiles(available_at_gate(hist, f1),
                                      l1 - timedelta(days=strat.lookback_days - 1), l1)
                entry["bloques"] = asdict(blocks)
                entry["dias_ventana"] = len(n)
            estr.setdefault(strat.name, {})[barra] = entry
    return {"estrategias": estr, "datos": datos, "errores": errores}


def plan(*, now: datetime | None = None, store: Store | None = None,
         out_dir: Path = PRED_DIR, fetcher: Fetcher | None = None, dry_run: bool = False,
         clock: Callable[[], datetime] = _utc_now, raw: Path | None = None,
         battery: Battery = REFERENCE) -> dict:
    """Sella el plan de D = mañana (hora local). `now` simula la hora de emisión."""
    store = store or Store(store_dir())
    t0 = now or clock()
    d = t0.astimezone(TZ).date() + timedelta(days=1)
    g = gate(d)
    path = plan_path(out_dir, d)
    if path.exists():
        doc = _load(path) or {}
        log.info("%s ya existe (tardio=%s): no se re-sella", path, doc.get("tardio"))
        return {"estado": "ya_existe", "dia": str(d), "ruta": str(path),
                "tardio": doc.get("tardio")}
    days = [last_complete_price_day(d) - timedelta(days=i) for i in range(BACKFILL_DAYS)]
    deadline = g - DEADLINE_MARGIN if (now is None and clock() < g) else None
    rep = backfill(store, "online", days, fetcher or v4_fetcher(raw), deadline=deadline,
                   clock=clock, raw=raw)
    prev = _load(plan_path(out_dir, d - timedelta(days=1)))
    body = build_plan(d, store, prev, battery)
    emitted = now or clock()
    before = emitted < g
    doc = {
        "proyecto": "C",
        "dia": str(d),
        "compuerta": g.isoformat(),
        "emitido_el": _iso_utc(emitted),
        "antes_de_compuerta": before,
        "tardio": not before,
        "simulado": now is not None,
        "bateria": asdict(battery),
        "horizonte_h": 48,
        "ejecuta_h": len(day_index(d)),
        "solver": SOLVER,
        "terminal": TERMINAL,
        "horas_local": [t.isoformat() for t in day_index(d, 2)],
        "cmg_hasta": str(last_complete_price_day(d)),
        "fuente_rezagos": "costo-marginal-online/v4 (relleno con costo-marginal-real/v4)",
        "datos": {"relleno": rep, "por_barra": body["datos"]},
        "estrategias": body["estrategias"],
        "errores": body["errores"],
        "codigo": _code(),
    }
    n_ok = sum(len(v) for v in body["estrategias"].values())
    estado = "sin_plan" if n_ok == 0 else ("tardio" if doc["tardio"] else "sellado")
    if n_ok and not dry_run:
        _write_json(path, doc, overwrite=False)
    return {"estado": estado, "dia": str(d), "ruta": str(path), "tardio": doc["tardio"],
            "planes": n_ok, "relleno": rep, "errores": body["errores"], "doc": doc}


# ---------------------------------------------------------------- liquidación


def _day_prices(store: Store, barra: str, d: date, kind: str) -> tuple[np.ndarray, int]:
    idx = day_index(d)
    s = store.series(barra, d, d, kind).reindex(idx)
    n_fill = int(s.isna().sum())
    s = s.ffill(limit=1).bfill(limit=1)
    if s.isna().any():
        raise ValueError(f"faltan precios {kind} de {barra} el {d}")
    return s.to_numpy(float), n_fill


def ceiling_day(p: np.ndarray, battery: Battery = REFERENCE) -> float:
    """Techo del día: LP de 24 h con precios reales, s0 = s_min, energía final valorada en 0."""
    sched = SOLVERS[SOLVER](p, battery, soc0=battery.soc_min_mwh, terminal=0.0)
    return margin(p, sched.charge, sched.discharge, battery)


def settle_doc(d: date, plan_doc: dict, store: Store, kind: str, now: datetime,
               battery: Battery = REFERENCE) -> dict:
    split.check_scored_day(d)  # justo antes de liquidar
    sealed = not plan_doc.get("tardio", True)
    barras: dict[str, dict] = {}
    for barra in cmg.BARRAS:
        try:
            p, n_fill = _day_prices(store, barra, d, kind)
        except ValueError as exc:
            barras[barra] = {"error": str(exc)}
            continue
        techo = ceiling_day(p, battery)
        est: dict[str, dict] = {}
        for name, by_barra in plan_doc.get("estrategias", {}).items():
            own = by_barra.get(barra)
            used = executed(plan_doc, name, barra)
            if own is None or used is None:
                continue
            m = margin(p, used["carga_mw"], used["descarga_mw"], battery)
            m_own = margin(p, own["carga_mw"], own["descarga_mw"], battery)
            est[name] = {
                "margen_usd": round(m, DIGITS_USD),
                "margen_plan_propio_usd": round(m_own, DIGITS_USD),
                "liquidado_con": name if sealed else S3_NAME,
                "captura": round(m / techo, 6) if techo > 0 else None,
            }
        barras[barra] = {"techo_usd": round(techo, DIGITS_USD), "horas_rellenadas": n_fill,
                         "estrategias": est}
    return {
        "proyecto": "C",
        "dia": str(d),
        "tipo": "definitiva" if kind == "real" else "provisoria",
        "fuente_precios": cmg.RESOURCES[kind] + "/v4",
        "versiones": store.versions(kind, d),
        "liquidado_el": _iso_utc(now),
        "sellado": sealed,
        "plan_emitido_el": plan_doc.get("emitido_el"),
        "bateria": asdict(battery),
        "barras": barras,
        "codigo": _code(),
    }


def settle(*, store: Store | None = None, pred_dir: Path = PRED_DIR,
           fetcher: Fetcher | None = None, real_ready: RealReady | None = None,
           now: datetime | None = None, clock: Callable[[], datetime] = _utc_now,
           dry_run: bool = False, raw: Path | None = None,
           max_real_days: int = MAX_REAL_DAYS_PER_RUN) -> dict:
    """Liquida los días con plan. Provisoria con en línea; definitiva con real."""
    store = store or Store(store_dir())
    fetcher = fetcher or v4_fetcher(raw)
    real_ready = real_ready or v4_real_ready(raw)
    t = now or clock()
    today = t.astimezone(TZ).date()
    out_dir = Path(pred_dir) / SETTLED_SUBDIR
    rep: dict[str, list[str]] = {"provisoria": [], "definitiva": [], "pendiente": [],
                                 "bloqueado": [], "sin_cambio": []}
    real_tries = 0
    budget_out = False
    for path in sorted(Path(pred_dir).glob("????-??-??.json")):
        d = date.fromisoformat(path.stem)
        if d >= today:
            continue
        try:
            split.check_scored_day(d)
        except split.FinalTestLocked:
            rep["bloqueado"].append(str(d))
            continue
        out = out_dir / path.name
        prev = _load(out)
        if prev and prev.get("tipo") == "definitiva":
            continue
        kind = None
        if store.day_complete("real", d):
            kind = "real"
        elif (d <= today - timedelta(days=REAL_LAG_DAYS) and real_tries < max_real_days
              and not budget_out):
            real_tries += 1
            try:
                if real_ready(d) and ensure_day(store, "real", d, fetcher, raw):
                    kind = "real"
            except BudgetExhausted:
                budget_out = True
            except FetchError as exc:
                log.warning("real %s: %s", d, exc)
        if kind is None and prev is None and not budget_out:
            try:
                if ensure_day(store, "online", d, fetcher, raw):
                    kind = "online"
            except BudgetExhausted:
                budget_out = True
        if kind is None:
            rep["sin_cambio" if prev else "pendiente"].append(str(d))
            continue
        doc = settle_doc(d, _load(path) or {}, store, kind, t)
        if not dry_run:
            _write_json(out, doc, overwrite=True)
        rep["definitiva" if kind == "real" else "provisoria"].append(str(d))
    rep["presupuesto_agotado"] = [str(budget_out).lower()] if budget_out else []
    return rep


# ---------------------------------------------------------------- CLI


def _github_output(**kv: object) -> None:
    target = os.environ.get("GITHUB_OUTPUT")
    if target:
        with open(target, "a", encoding="utf-8") as f:
            for k, v in kv.items():
                f.write(f"{k}={v}\n")


def _summary(res: dict) -> dict:
    doc = res.get("doc") or {}
    return {k: v for k, v in {
        "estado": res.get("estado"),
        "dia": res.get("dia"),
        "ruta": res.get("ruta"),
        "compuerta": doc.get("compuerta"),
        "emitido_el": doc.get("emitido_el"),
        "tardio": res.get("tardio"),
        "planes": res.get("planes"),
        "estrategias": sorted(doc.get("estrategias", {})),
        "relleno": res.get("relleno"),
        "dias_ventana_S3": {b: v["dias_ventana_S3"]
                            for b, v in doc.get("datos", {}).get("por_barra", {}).items()},
        "errores": res.get("errores"),
    }.items() if v is not None}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "settle"):
        sp = sub.add_parser(name)
        sp.add_argument("--dry-run", action="store_true", help="no escribe en predictions/")
        sp.add_argument("--max-calls", type=int, default=None, help="tope de llamadas a la API")
        sp.add_argument("--out", type=Path, default=PRED_DIR)
    sub.choices["plan"].add_argument("--now", help="hora simulada ISO (solo con --dry-run)")
    sd = sub.add_parser("seed", help="importa un parquet horario (HOURLY_COLS) al almacén")
    sd.add_argument("--from", dest="src", type=Path, required=True)
    sd.add_argument("--kind", choices=KINDS, required=True)
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    store = Store(store_dir())
    if args.cmd == "seed":
        df = pd.read_parquet(args.src)
        store.upsert(args.kind, df[df["barra"].isin(list(cmg.BARRAS))])
        print(f"importadas {len(df)} filas a {store.root} ({args.kind})")
        return 0
    budget = CallBudget(args.max_calls)
    if args.cmd == "plan":
        now = None
        if args.now:
            if not args.dry_run:
                ap.error("--now solo se permite con --dry-run (un sello lleva la hora real)")
            now = (_utc_now() if args.now == "now" else
                   datetime.fromisoformat(args.now.replace("Z", "+00:00")))
            if now.tzinfo is None:
                now = now.replace(tzinfo=TZ)
        with budget.active():
            res = plan(now=now, store=store, out_dir=args.out, dry_run=args.dry_run)
        out = _summary(res) | {"llamadas": budget.used}
        print(json.dumps(out, ensure_ascii=False, indent=1))
        _github_output(estado=res["estado"], dia=res["dia"])
        if res["estado"] == "tardio":
            print(f"::warning::Plan de {res['dia']} emitido después de la compuerta (tardío)")
        return 1 if res["estado"] == "sin_plan" else 0
    with budget.active():
        rep = settle(store=store, pred_dir=args.out, dry_run=args.dry_run)
    print(json.dumps(rep | {"llamadas": budget.used}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
