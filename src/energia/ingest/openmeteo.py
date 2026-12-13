"""Clima de Open-Meteo: Single Runs (ECMWF IFS 00z), Previous Runs (`previous_day2`) y ERA5.

Reglas (SINTESIS D9, informe 04):
- Todo se pide en GMT (`timezone=GMT`) y se guarda en UTC (`ts_utc`, inicio de la hora).
- Single Runs `ecmwf_ifs`, corrida 00z de D−1, es la única fuente que decide en backtest.
- `previous_day2` solo para dispersión entre modelos; `previous_day1` y la Historical
  Forecast API están prohibidas como insumo (filtran).
- ERA5 (archive) es observación ("clima perfecto"), nunca pronóstico.

Plan gratuito no comercial: 600/min, 5.000/h, 10.000/día por IP. Cuento "llamadas
ponderadas" (ubicaciones × max(1, variables/10) × max(1, días/14)) en un registro en disco
y me detengo al 70 % de cada límite. Cada respuesta cruda queda en caché
(`data/raw/clima/...json` + `.meta.json` con `descargado_el`), así que todo es reanudable.

Uso:
    uv run python -m energia.ingest.openmeteo singleruns [--start 2024-03-15] [--end D]
    uv run python -m energia.ingest.openmeteo era5 [--start 2017-12-01] [--end D]
    uv run python -m energia.ingest.openmeteo prevruns [--start 2024-02-01] [--end D]
    uv run python -m energia.ingest.openmeteo presupuesto
"""

from __future__ import annotations

import argparse
import json
import logging
import time
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
import requests

from energia.timeutil import TZ_LOCAL, gate

log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[3]
POINTS_CSV = ROOT / "data" / "reference" / "clima_puntos.csv"
RAW_DIR = ROOT / "data" / "raw" / "clima"
INTERIM_DIR = ROOT / "data" / "interim" / "clima"
LEDGER = RAW_DIR / "openmeteo_ledger.jsonl"

URL_SINGLE = "https://single-runs-api.open-meteo.com/v1/forecast"
URL_PREV = "https://previous-runs-api.open-meteo.com/v1/forecast"
URL_ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"

VARIABLES = [
    "temperature_2m",
    "apparent_temperature",
    "dew_point_2m",
    "relative_humidity_2m",
    "cloud_cover",
    "shortwave_radiation",
    "wind_speed_10m",
    "precipitation",
]

# Single Runs
SINGLE_MODEL = "ecmwf_ifs"
SINGLE_FIRST_RUN = date(2024, 3, 14)  # primera corrida archivada (medido: 03-13 no existe)
SINGLE_FORECAST_HOURS = 53  # pasos 0..52: de 00 UTC de D−1 a 04 UTC de D+1 (cubre D local)
# Latencia conservadora: medí 00z/06z de ecmwf_ifs disponibles a +6,0 h (meta.json,
# 2026-12-13); ECMWF disemina la 00z entre 05:45 y 07:34 UTC. Uso +8 h.
SINGLE_LATENCY = timedelta(hours=8)

# Previous Runs (`previous_day2`): modelo → ciclo entre corridas (h)
PREV_MODELS = {"ecmwf_ifs025": 6, "gfs_seamless": 6, "icon_global": 6, "gem_global": 12}
PREV_LEAD = timedelta(hours=48)
PREV_LATENCY = timedelta(hours=8)

# ERA5: Open-Meteo publica ERA5 con ~5 días de retraso.
ERA5_LAG = timedelta(days=5)

# Límites del plan gratuito y fracción a la que me detengo
LIMITS = {"minute": 600, "hour": 5_000, "day": 10_000}
SAFETY = 0.70
MIN_INTERVAL_S = 2.0
RETRY_STATUS = {429, 500, 502, 503, 504}
MAX_ATTEMPTS = 5
TIMEOUT_S = (10, 180)


class BudgetExhausted(RuntimeError):
    """Se alcanzó el 70 % del límite diario: reanudar mañana (la caché conserva lo bajado)."""


class RunNotAvailable(RuntimeError):
    """Open-Meteo respondió que la corrida pedida no está archivada."""


# --------------------------------------------------------------------------- puntos


def load_points(path: Path = POINTS_CSV) -> pd.DataFrame:
    return pd.read_csv(path)


def _groups(points: pd.DataFrame, size: int) -> list[pd.DataFrame]:
    return [points.iloc[i : i + size] for i in range(0, len(points), size)]


# --------------------------------------------------------------------------- presupuesto


def call_weight(n_locations: int, n_variables: int, n_days: float) -> float:
    """Llamadas ponderadas (regla de pricing: >10 variables o >2 semanas cuentan de más).

    Supongo además que cada ubicación de una petición multi-ubicación cuenta como una
    llamada (conservador; la documentación no lo dice explícitamente).
    """
    return n_locations * max(1.0, n_variables / 10) * max(1.0, n_days / 14)


@dataclass
class Budget:
    ledger: Path = LEDGER
    safety: float = SAFETY

    def _entries(self) -> list[tuple[float, float]]:
        if not self.ledger.exists():
            return []
        out = []
        for line in self.ledger.read_text(encoding="utf-8").splitlines():
            if line.strip():
                e = json.loads(line)
                out.append((float(e["t"]), float(e["w"])))
        return out

    def used(self, seconds: float, now: float | None = None) -> float:
        now = time.time() if now is None else now
        return sum(w for t, w in self._entries() if now - t < seconds)

    def status(self) -> dict[str, float]:
        return {
            "minute": self.used(60),
            "hour": self.used(3600),
            "day": self.used(86400),
            "total": sum(w for _, w in self._entries()),
        }

    def acquire(self, weight: float) -> None:
        """Espera si el minuto u hora están llenos; lanza BudgetExhausted si el día lo está."""
        cap = {k: v * self.safety for k, v in LIMITS.items()}
        if self.used(86400) + weight > cap["day"]:
            raise BudgetExhausted(
                f"día: {self.used(86400):.0f} + {weight:.0f} > {cap['day']:.0f} ponderadas"
            )
        for window, secs in (("hour", 3600), ("minute", 60)):
            while self.used(secs) + weight > cap[window]:
                log.info("límite por %s al 70 %%: espero 30 s", window)
                time.sleep(30)

    def record(self, weight: float, label: str) -> None:
        self.ledger.parent.mkdir(parents=True, exist_ok=True)
        with self.ledger.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"t": time.time(), "w": weight, "label": label}) + "\n")


# --------------------------------------------------------------------------- HTTP

_last_call = 0.0


def _pause() -> None:
    global _last_call
    delta = time.monotonic() - _last_call
    if delta < MIN_INTERVAL_S:
        time.sleep(MIN_INTERVAL_S - delta)
    _last_call = time.monotonic()


def _meta_path(p: Path) -> Path:
    return p.with_name(p.name + ".meta.json")


def read_meta(p: Path) -> dict[str, Any]:
    return json.loads(_meta_path(p).read_text(encoding="utf-8"))


def fetch_json(
    url: str,
    params: dict[str, Any],
    cache_path: Path,
    weight: float,
    budget: Budget,
) -> Any:
    """GET con caché en disco, pausa, reintentos y registro de llamadas ponderadas.

    Una corrida no archivada (400 "not available") también se cachea, para no volver a
    pedirla, y se informa con RunNotAvailable.
    """
    if cache_path.exists():
        meta = read_meta(cache_path)
        payload = json.loads(cache_path.read_text(encoding="utf-8"))
        if meta.get("status") == 400:
            raise RunNotAvailable(payload.get("reason", ""))
        return payload

    budget.acquire(weight)
    last_err = ""
    for attempt in range(MAX_ATTEMPTS):
        _pause()
        try:
            r = requests.get(url, params=params, timeout=TIMEOUT_S)
        except requests.RequestException as exc:
            last_err = repr(exc)
            time.sleep(5 * 2**attempt)
            continue
        budget.record(weight, cache_path.name)
        if r.status_code in RETRY_STATUS:
            last_err = f"HTTP {r.status_code}: {r.text[:200]}"
            wait = 65 if r.status_code == 429 else 5 * 2**attempt
            log.warning("%s; reintento en %s s", last_err, wait)
            time.sleep(wait)
            continue
        body = r.json()
        not_available = r.status_code == 400 and "not available" in str(body.get("reason", ""))
        if r.status_code != 200 and not not_available:
            raise RuntimeError(f"HTTP {r.status_code}: {body}")
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(body), encoding="utf-8")
        meta = {
            "url": url,
            "params": params,
            "status": r.status_code,
            "weight": weight,
            "descargado_el": datetime.now(UTC).isoformat(timespec="seconds"),
        }
        _meta_path(cache_path).write_text(json.dumps(meta, indent=1), encoding="utf-8")
        if not_available:
            raise RunNotAvailable(body.get("reason", ""))
        return body
    raise RuntimeError(f"falló tras {MAX_ATTEMPTS} intentos: {last_err}")


def _coords(points: pd.DataFrame) -> dict[str, str]:
    return {
        "latitude": ",".join(f"{x:.2f}" for x in points["lat"]),
        "longitude": ",".join(f"{x:.2f}" for x in points["lon"]),
    }


# --------------------------------------------------------------------------- parsing


def parse_payload(payload: Any, punto_ids: list[str]) -> pd.DataFrame:
    """Respuesta (una o varias ubicaciones) → tabla larga ts_utc, punto, variables..."""
    items = payload if isinstance(payload, list) else [payload]
    if len(items) != len(punto_ids):
        raise ValueError(f"{len(items)} ubicaciones en la respuesta, {len(punto_ids)} pedidas")
    frames = []
    for item, pid in zip(items, punto_ids, strict=True):
        if item.get("utc_offset_seconds", 0) != 0:
            raise ValueError("la respuesta no viene en GMT")
        h = dict(item["hourly"])
        ts = pd.to_datetime(h.pop("time"), format="%Y-%m-%dT%H:%M").tz_localize("UTC")
        df = pd.DataFrame(h)
        df.insert(0, "punto", pid)
        df.insert(0, "ts_utc", ts)
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


# --------------------------------------------------------------------------- Single Runs


def single_run_for(target_day: date) -> pd.Timestamp:
    """Corrida asignada al día objetivo D: 00z de D−1."""
    return pd.Timestamp(target_day - timedelta(days=1)).tz_localize("UTC")


def single_disponible_desde(run_utc: pd.Timestamp) -> pd.Timestamp:
    return run_utc + SINGLE_LATENCY


def _single_cache(run_utc: pd.Timestamp) -> Path:
    return RAW_DIR / "singleruns" / SINGLE_MODEL / f"run_{run_utc:%Y%m%dT%H}.json"


def download_singleruns(start: date, end: date, budget: Budget, points: pd.DataFrame) -> dict:
    """Descarga las corridas 00z de D−1 para cada D en [start, end] (más recientes al final)."""
    stats = {"nuevas": 0, "en_cache": 0, "no_disponibles": [], "pendientes": 0}
    days = list(_daterange(start, end))
    w = call_weight(len(points), len(VARIABLES), SINGLE_FORECAST_HOURS / 24)
    for i, d in enumerate(days):
        run = single_run_for(d)
        cache = _single_cache(run)
        cached = cache.exists()
        params = {
            **_coords(points),
            "models": SINGLE_MODEL,
            "run": f"{run:%Y-%m-%dT%H:%M}",
            "hourly": ",".join(VARIABLES),
            "timezone": "GMT",
            "forecast_hours": SINGLE_FORECAST_HOURS,
        }
        try:
            fetch_json(URL_SINGLE, params, cache, w, budget)
            stats["en_cache" if cached else "nuevas"] += 1
        except RunNotAvailable:
            stats["no_disponibles"].append(str(d))
        except BudgetExhausted as exc:
            stats["pendientes"] = len(days) - i
            log.warning("presupuesto diario agotado (%s); faltan %d días", exc, len(days) - i)
            break
        if (i + 1) % 25 == 0:
            log.info("singleruns %s (%d/%d)", d, i + 1, len(days))
    return stats


def build_singleruns(points: pd.DataFrame) -> pd.DataFrame:
    """Normaliza todas las corridas en caché a data/interim/clima/singleruns_ecmwf_ifs.parquet."""
    ids = points["punto"].tolist()
    frames = []
    for f in sorted((RAW_DIR / "singleruns" / SINGLE_MODEL).glob("run_*T??.json")):
        meta = read_meta(f)
        if meta.get("status") != 200:
            continue
        df = parse_payload(json.loads(f.read_text(encoding="utf-8")), ids)
        run = pd.Timestamp(meta["params"]["run"]).tz_localize("UTC")
        df["run_utc"] = run
        df["plazo_h"] = ((df["ts_utc"] - run).dt.total_seconds() // 3600).astype("int16")
        df["dia_objetivo"] = (run + timedelta(days=1)).date()
        df["disponible_desde"] = single_disponible_desde(run)
        df["descargado_el"] = pd.Timestamp(meta["descargado_el"])
        frames.append(df)
    if not frames:
        return pd.DataFrame()
    out = pd.concat(frames, ignore_index=True)
    gates = {d: gate(d) for d in out["dia_objetivo"].unique()}
    out["cumple_compuerta"] = out["disponible_desde"] <= out["dia_objetivo"].map(gates)
    if not out["cumple_compuerta"].all():
        log.warning("hay corridas con disponible_desde > compuerta: revisar")
    _write(out, "singleruns_ecmwf_ifs.parquet")
    return out


# --------------------------------------------------------------------------- Previous Runs


def prev_run_estimate(ts_utc: pd.Series, cycle_h: int) -> pd.Series:
    """Corrida que alimenta `previous_day2` en la hora válida t: la última con init ≤ t−48 h.

    Open-Meteo descarta las primeras 48 h de cada corrida para `previous_day2`, así que el
    plazo es ≥ 48 h y la corrida es la más reciente con init ≤ t−48 h (piso al ciclo). Si la
    corrida archivada fuera más antigua, el dato es aún más conservador.
    """
    return (ts_utc - PREV_LEAD).dt.floor(f"{cycle_h}h")


def _months(start: date, end: date) -> Iterable[tuple[date, date]]:
    cur = start.replace(day=1)
    while cur <= end:
        nxt = (cur.replace(day=28) + timedelta(days=4)).replace(day=1)
        yield max(cur, start), min(nxt - timedelta(days=1), end)
        cur = nxt


def download_prevruns(start: date, end: date, budget: Budget, points: pd.DataFrame) -> dict:
    hourly = [f"{v}_previous_day2" for v in VARIABLES]
    stats = {"nuevas": 0, "en_cache": 0, "pendientes": 0}
    chunks = list(_months(start, end))
    for i, (a, b) in enumerate(chunks):
        cache = RAW_DIR / "prevruns" / f"prev_day2_{a:%Y%m%d}_{b:%Y%m%d}.json"
        cached = cache.exists()
        n_days = (b - a).days + 1
        w = call_weight(len(points), len(hourly) * len(PREV_MODELS), n_days)
        params = {
            **_coords(points),
            "models": ",".join(PREV_MODELS),
            "hourly": ",".join(hourly),
            "timezone": "GMT",
            "start_date": f"{a}",
            "end_date": f"{b}",
        }
        try:
            fetch_json(URL_PREV, params, cache, w, budget)
            stats["en_cache" if cached else "nuevas"] += 1
        except BudgetExhausted as exc:
            stats["pendientes"] = len(chunks) - i
            log.warning("presupuesto diario agotado (%s)", exc)
            break
    return stats


def build_prevruns(points: pd.DataFrame) -> pd.DataFrame:
    """Tabla larga por modelo: ts_utc, punto, modelo, variables, run_utc_estimado, ..."""
    ids = points["punto"].tolist()
    frames = []
    for f in sorted((RAW_DIR / "prevruns").glob("prev_day2_*_????????.json")):
        meta = read_meta(f)
        if meta.get("status") != 200:
            continue
        wide = parse_payload(json.loads(f.read_text(encoding="utf-8")), ids)
        for model, cycle in PREV_MODELS.items():
            cols = {f"{v}_previous_day2_{model}": v for v in VARIABLES}
            present = [c for c in cols if c in wide.columns]
            df = wide[["ts_utc", "punto", *present]].rename(columns=cols)
            df.insert(2, "modelo", model)
            df["run_utc_estimado"] = prev_run_estimate(df["ts_utc"], cycle)
            df["disponible_desde"] = df["run_utc_estimado"] + PREV_LATENCY
            df["descargado_el"] = pd.Timestamp(meta["descargado_el"])
            frames.append(df)
    if not frames:
        return pd.DataFrame()
    out = pd.concat(frames, ignore_index=True)
    out = out.dropna(subset=[v for v in VARIABLES if v in out.columns], how="all")
    local_day = out["ts_utc"].dt.tz_convert(TZ_LOCAL).dt.date
    gates = {d: gate(d) for d in local_day.unique()}
    out["cumple_compuerta"] = out["disponible_desde"] <= local_day.map(gates)
    if not out["cumple_compuerta"].all():
        log.warning("previous_day2 con disponible_desde > compuerta: revisar")
    _write(out, "prevruns_day2.parquet")
    return out


# --------------------------------------------------------------------------- ERA5


ERA5_GROUP_SIZE = 7


def download_era5(start: date, end: date, budget: Budget, points: pd.DataFrame) -> dict:
    """ERA5 por año y grupo de ≤7 puntos. El año en curso se nombra con su fecha final."""
    stats = {"nuevas": 0, "en_cache": 0, "pendientes": 0}
    jobs = []
    for year in range(start.year, end.year + 1):
        a, b = max(date(year, 1, 1), start), min(date(year, 12, 31), end)
        for g, grp in enumerate(_groups(points, ERA5_GROUP_SIZE)):
            jobs.append((a, b, g, grp))
    for i, (a, b, g, grp) in enumerate(jobs):
        cache = RAW_DIR / "era5" / f"era5_{a:%Y%m%d}_{b:%Y%m%d}_g{g}.json"
        cached = cache.exists()
        w = call_weight(len(grp), len(VARIABLES), (b - a).days + 1)
        params = {
            **_coords(grp),
            "models": "era5",
            "hourly": ",".join(VARIABLES),
            "timezone": "GMT",
            "start_date": f"{a}",
            "end_date": f"{b}",
        }
        try:
            fetch_json(URL_ARCHIVE, params, cache, w, budget)
            stats["en_cache" if cached else "nuevas"] += 1
        except BudgetExhausted as exc:
            stats["pendientes"] = len(jobs) - i
            log.warning("presupuesto diario agotado (%s)", exc)
            break
    return stats


def build_era5(points: pd.DataFrame) -> pd.DataFrame:
    groups = _groups(points, ERA5_GROUP_SIZE)
    frames = []
    for f in sorted((RAW_DIR / "era5").glob("era5_*_g?.json")):
        meta = read_meta(f)
        if meta.get("status") != 200:
            continue
        g = int(f.stem.rsplit("_g", 1)[1])
        df = parse_payload(json.loads(f.read_text(encoding="utf-8")), groups[g]["punto"].tolist())
        df["descargado_el"] = pd.Timestamp(meta["descargado_el"])
        frames.append(df)
    if not frames:
        return pd.DataFrame()
    out = pd.concat(frames, ignore_index=True)
    out = out.dropna(subset=VARIABLES, how="all")
    # Si el año en curso se bajó varias veces, me quedo con la descarga más reciente.
    out = out.sort_values("descargado_el").drop_duplicates(["ts_utc", "punto"], keep="last")
    out["tipo"] = "observado_era5"
    out["disponible_desde"] = out["ts_utc"] + ERA5_LAG
    out = out.sort_values(["punto", "ts_utc"]).reset_index(drop=True)
    _write(out, "era5.parquet")
    return out


# --------------------------------------------------------------------------- utilidades


def _daterange(a: date, b: date) -> Iterable[date]:
    for k in range((b - a).days + 1):
        yield a + timedelta(days=k)


def _write(df: pd.DataFrame, name: str) -> Path:
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    p = INTERIM_DIR / name
    df.to_parquet(p, index=False)
    log.info("escrito %s (%d filas)", p, len(df))
    return p


def _today_utc() -> date:
    return datetime.now(UTC).date()


def main(argv: list[str] | None = None) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    ap = argparse.ArgumentParser(prog="energia.ingest.openmeteo")
    sub = ap.add_subparsers(dest="cmd", required=True)
    today = _today_utc()
    defaults = {
        "singleruns": (SINGLE_FIRST_RUN + timedelta(days=1), today + timedelta(days=1)),
        "era5": (date(2017, 12, 1), today - timedelta(days=6)),
        "prevruns": (date(2024, 2, 1), today),
    }
    for name, (a, b) in defaults.items():
        sp = sub.add_parser(name)
        sp.add_argument("--start", type=date.fromisoformat, default=a)
        sp.add_argument("--end", type=date.fromisoformat, default=b)
        sp.add_argument("--solo-normalizar", action="store_true",
                        help="no descarga; rehace el parquet desde la caché")
    sub.add_parser("presupuesto")
    args = ap.parse_args(argv)

    budget = Budget()
    if args.cmd == "presupuesto":
        print(json.dumps({k: round(v, 1) for k, v in budget.status().items()}))
        return
    points = load_points()
    download = {"singleruns": download_singleruns, "era5": download_era5,
                "prevruns": download_prevruns}[args.cmd]
    build = {"singleruns": build_singleruns, "era5": build_era5,
             "prevruns": build_prevruns}[args.cmd]
    if not args.solo_normalizar:
        stats = download(args.start, args.end, budget, points)
        print(json.dumps(stats, default=str))
    df = build(points)
    print(f"{args.cmd}: {len(df)} filas; presupuesto {budget.status()}")


if __name__ == "__main__":
    main()

