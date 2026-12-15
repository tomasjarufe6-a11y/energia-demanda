"""CMg real horario del régimen antiguo (API v2 `costos_marginales_reales`), solo 8 barras.

El recurso entrega un día completo (~1.120 barras × 24 h ≈ 26.900 filas) en páginas de **100
filas como máximo** (`limit`/`offset`), sin filtro por barra (`barra`, `barra__in` y
`ordering` se ignoran). Pero las filas vienen **ordenadas por id de barra ascendente, con las
24 (23/25) horas de cada barra seguidas** (medido el 2026-12-15). Por eso no hace falta bajar el
día entero: basta ubicar el bloque de cada barra.

Algoritmo por día (`locate_blocks`):
1. Conjetura: el `offset` de inicio de cada barra el día anterior ya descargado (los días se
   recorren hacia atrás, así que es el día siguiente en el calendario), más el corrimiento ya
   observado ese día en las barras anteriores.
2. Se trae una ventana de 100 filas que parte un poco antes de la conjetura y se verifica el
   id de cada fila. El bloque está completo cuando se ven la fila anterior y la posterior (o el
   borde de los datos).
3. Si no calza, búsqueda por interpolación/bisección sobre el `offset`, usando los ids ya vistos
   como cotas (los ids crecen con el `offset`). Si las cotas quedan contiguas sin el id, la
   barra no existe ese día.

Costo medido: ver `docs/fuentes.md` (≈ 6–8 llamadas por día con conjetura buena).

Ids: los de `cmg.BARRAS` (`id_info` de v4) son ids de Infotécnica. Verificados el 2026-12-15 con
`/api/v2/recursos/infotecnica/barras/?id_infotecnica=N` (nombre "BA S/E … 220KV …") y por
continuidad 2024-07-14 (v2) → 2024-07-15 (web).

Horas: `hora` 1–24 es "hora que termina" en hora local. Días de cambio de hora (misma regla
que `load_history.cen_to_utc`): en el de 25 h, la hora k es la k-ésima cronológica; en el de
23 h con 24 horas publicadas, la hora 1 (00:00 local, inexistente) es la "hora fantasma" y se
descarta.

La respuesta trae la clave en los campos `next`/`previous`: este módulo los quita antes de
escribir nada a disco. La clave nunca se imprime ni se registra.

Uso (reanudable; salta los días ya hechos):
    uv run python -m energia.ingest.cmg_v2 --start 2023-01-01 --end 2024-07-14 --max-calls 8000
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pandas as pd
import requests

from energia.ingest import http
from energia.ingest.cmg import BARRAS, HOURLY_COLS
from energia.timeutil import TZ_LOCAL, local_day_hours_utc

log = logging.getLogger(__name__)

URL = "https://sipub.api.coordinador.cl/api/v2/recursos/costos_marginales_reales/"
RAW_DIR = Path("data/raw/coordinador/cmg_v2")
OUT_DIR = Path("data/interim/bess/cmg_v2")
STATE_FILE = "_estado.jsonl"
CALL_LOG = "_llamadas.csv"
PAGE = 100  # máximo que acepta el recurso
MIN_INTERVAL_S = 4.0
RETRY_404 = 3
IDS: dict[int, str] = {v["id_info"]: k for k, v in BARRAS.items()}
DAY_COLS = ["barra", "id_barra", "fecha", "hora", "cmg_usd_mwh", "cmg_clp_kwh", "offset"]


class LocateError(RuntimeError):
    """No se pudo ubicar un bloque (orden inesperado o demasiadas llamadas)."""


# --------------------------------------------------------------------------------------------
# HTTP (propio para poder quitar `next`/`previous`, que traen la clave, antes de cachear)
# --------------------------------------------------------------------------------------------

_last_call = 0.0


def _strip(data: dict) -> dict:
    return {k: v for k, v in data.items() if k not in ("next", "previous")}


def _log_call(raw_dir: Path, day: date, offset: int, limit: int, status: object,
              note: str = "") -> None:
    p = Path(raw_dir) / CALL_LOG
    p.parent.mkdir(parents=True, exist_ok=True)
    new = not p.exists()
    with p.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["ts_utc", "dia", "offset", "limit", "status", "nota"])
        w.writerow([datetime.now(UTC).isoformat(timespec="seconds"), day, offset, limit, status,
                    note])


def get_page(day: date, offset: int, limit: int = PAGE, *, raw_dir: Path = RAW_DIR,
             min_interval_s: float = MIN_INTERVAL_S) -> dict:
    """Una página de v2 (con caché en disco). Devuelve `{"count", "results"}`."""
    global _last_call
    cache = Path(raw_dir) / str(day) / f"o{offset}_l{limit}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    key = http.get_key()
    params = {"fecha": str(day), "limit": limit, "offset": offset, http.KEY_PARAM: key}
    last = ""
    status: int | None = None
    for attempt in range(http.MAX_ATTEMPTS + RETRY_404):
        wait = min_interval_s - (time.monotonic() - _last_call)
        if wait > 0:
            time.sleep(wait)
        _last_call = time.monotonic()
        try:
            resp = requests.get(URL, params=params, timeout=http.TIMEOUT_S)
            status = resp.status_code
        except requests.RequestException as exc:
            status, last = None, http.mask(f"{type(exc).__name__}: {exc}", key)
        else:
            _log_call(raw_dir, day, offset, limit, status)
            if status == 200:
                data = _strip(resp.json())
                cache.parent.mkdir(parents=True, exist_ok=True)
                cache.write_text(json.dumps(data), encoding="utf-8")
                meta = {"descargado_el": datetime.now(UTC).isoformat(), "url": URL,
                        "params": {k: v for k, v in params.items() if k != http.KEY_PARAM}}
                cache.with_name(cache.name + ".meta.json").write_text(
                    http.mask(json.dumps(meta), key), encoding="utf-8")
                return data
            last = f"HTTP {status}"
            if status not in http.RETRY_STATUS and status != 404:
                raise http.FetchError(f"{last} en v2 CMg {day} offset {offset}", status)
        if attempt < http.MAX_ATTEMPTS + RETRY_404 - 1:
            back = min(2.0 * 2 ** min(attempt, 5), 60.0)
            if status == 429:
                back = max(back, 15.0)
            log.warning("reintento %d en v2 CMg %s offset %d (%s)", attempt + 1, day, offset,
                        last)
            time.sleep(back)
    raise http.FetchError(f"Falló v2 CMg {day} offset {offset}: {last}", status)


# --------------------------------------------------------------------------------------------
# Búsqueda de bloques
# --------------------------------------------------------------------------------------------

Getter = Callable[[int, int], dict]  # (offset, limit) → {"count", "results"}


@dataclass
class DayIndex:
    """Lo que se sabe de un día: id de barra por `offset` y filas de las barras pedidas."""

    getter: Getter
    count: int | None = None
    ids: dict[int, int] = field(default_factory=dict)
    rows: dict[int, dict] = field(default_factory=dict)
    starts: set[int] = field(default_factory=set)
    calls: int = 0

    def fetch(self, start: int) -> None:
        start = max(0, start)
        if self.count is not None:
            start = min(start, max(0, self.count - 1))
        self.starts.add(start)
        data = self.getter(start, PAGE)
        self.calls += 1
        self.count = int(data.get("count") or 0)
        prev = self.ids.get(start - 1)
        for k, r in enumerate(data.get("results") or []):
            bid = int(r["barra"])
            if prev is not None and bid < prev:
                raise LocateError(f"filas no ordenadas por barra en offset {start + k}")
            prev = bid
            self.ids[start + k] = bid
            if bid in IDS:
                self.rows[start + k] = r

    def bounds(self, target: int) -> tuple[int, int, list[int]]:
        """(última fila vista con id < target, primera con id > target, filas con id == target).
        Sin cota superior vista, la cota es `count`."""
        lo, hi, hits = -1, self.count if self.count is not None else 10**9, []
        for o, bid in self.ids.items():
            if bid < target:
                lo = max(lo, o)
            elif bid > target:
                hi = min(hi, o)
            else:
                hits.append(o)
        return lo, hi, sorted(hits)

    def block(self, target: int) -> tuple[int, int] | None | bool:
        """(inicio, fin) si el bloque está completo; None si la barra no está ese día; False si
        falta información."""
        if self.count is None:
            return False
        lo, hi, hits = self.bounds(target)
        if hits:
            first, last = hits[0], hits[-1]
            contiguous = len(hits) == last - first + 1
            left = first == 0 or lo == first - 1
            right = last == self.count - 1 or hi == last + 1
            return (first, last) if (contiguous and left and right) else False
        return None if hi - lo <= 1 else False

    def next_start(self, target: int, guess: int | None, pad: int) -> int:
        lo, hi, hits = self.bounds(target)
        if hits:
            first, last = hits[0], hits[-1]
            if not (first == 0 or lo == first - 1):
                return max(lo, first - 26)
            return last + 1
        if guess is not None and lo < guess < hi:
            start = max(lo, guess - pad - 1)
            if start not in self.starts:
                return start
        if hi - lo <= PAGE:
            return max(lo, 0)
        id_lo, id_hi = self.ids.get(lo), self.ids.get(hi)
        if id_lo is None or id_hi is None or id_hi <= id_lo:
            est = (lo + hi) // 2
        else:
            est = lo + int((target - id_lo) / (id_hi - id_lo) * (hi - lo))
        return min(max(est - 26, lo), hi - PAGE // 2)


def locate_blocks(getter: Getter, targets: list[int], guesses: dict[int, int] | None = None,
                  *, pad: int = 2, max_calls: int = 60
                  ) -> tuple[DayIndex, dict[int, tuple[int, int]]]:
    """Ubica los bloques de `targets` (ids) en un día. Devuelve el índice y {id: (ini, fin)};
    las barras ausentes ese día no aparecen."""
    idx = DayIndex(getter)
    guesses = dict(guesses or {})
    found: dict[int, tuple[int, int]] = {}
    delta = 0
    for t in sorted(targets):
        g = guesses.get(t)
        g = None if g is None else g + delta
        while True:
            state = idx.block(t)
            if state is None:
                log.info("barra %d ausente este día", t)
                break
            if state is not False:
                found[t] = state
                if t in guesses:
                    delta = state[0] - guesses[t]
                break
            if idx.calls >= max_calls:
                raise LocateError(f"no ubico la barra {t} tras {idx.calls} llamadas")
            if idx.count is None:
                start = max(0, g - pad - 1) if g is not None else 0
            else:
                start = idx.next_start(t, g, pad)
                if start in idx.starts:  # no repetir una ventana: ir al primer hueco
                    lo, hi, _ = idx.bounds(t)
                    start = next((o for o in range(max(lo, 0), hi) if o not in idx.ids), lo)
            idx.fetch(start)
    return idx, found


# --------------------------------------------------------------------------------------------
# Día, estado y corrida
# --------------------------------------------------------------------------------------------


def day_frame(idx: DayIndex, found: dict[int, tuple[int, int]], day: date) -> pd.DataFrame:
    recs = []
    for bid, (a, b) in found.items():
        for o in range(a, b + 1):
            r = idx.rows[o]
            recs.append({"barra": IDS[bid], "id_barra": bid, "fecha": str(r.get("fecha", day)),
                         "hora": int(r["hora"]), "cmg_usd_mwh": r.get("costo_en_dolares"),
                         "cmg_clp_kwh": r.get("costo_en_pesos"), "offset": o})
    df = pd.DataFrame(recs, columns=DAY_COLS)
    df["cmg_usd_mwh"] = pd.to_numeric(df["cmg_usd_mwh"], errors="coerce")
    df["cmg_clp_kwh"] = pd.to_numeric(df["cmg_clp_kwh"], errors="coerce")
    return df.sort_values(["barra", "hora"]).reset_index(drop=True)


def load_state(out_dir: Path = OUT_DIR) -> dict[str, dict]:
    p = Path(out_dir) / STATE_FILE
    if not p.exists():
        return {}
    out = {}
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rec = json.loads(line)
            out[rec["dia"]] = rec
    return out


def _nearest_offsets(state: dict[str, dict], day: date) -> dict[int, int]:
    if not state:
        return {}
    best = min(state, key=lambda d: abs((date.fromisoformat(d) - day).days))
    return {int(k): v[0] for k, v in state[best]["bloques"].items()}


def run(start: date, end: date, *, max_calls: int = 8000, raw_dir: Path = RAW_DIR,
        out_dir: Path = OUT_DIR, min_interval_s: float = MIN_INTERVAL_S,
        backwards: bool = True) -> dict:
    """Baja [start, end] día a día (por defecto de `end` hacia atrás). Reanudable."""
    out_dir, raw_dir = Path(out_dir), Path(raw_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    state = load_state(out_dir)
    days = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    if backwards:
        days.reverse()
    used = 0
    done = 0
    for d in days:
        if str(d) in state and (out_dir / f"{d}.parquet").exists():
            continue
        if used >= max_calls:
            log.info("presupuesto de %d llamadas agotado", max_calls)
            break
        guesses = _nearest_offsets(state, d)

        def getter(o: int, lim: int, _d: date = d) -> dict:
            return get_page(_d, o, lim, raw_dir=raw_dir, min_interval_s=min_interval_s)

        idx, found = locate_blocks(getter, sorted(IDS), guesses)
        df = day_frame(idx, found, d)
        df.to_parquet(out_dir / f"{d}.parquet", index=False)
        rec = {"dia": str(d), "count": idx.count, "llamadas": idx.calls,
               "bloques": {str(k): list(v) for k, v in found.items()},
               "ausentes": [k for k in IDS if k not in found],
               "horas_por_barra": df.groupby("id_barra").size().astype(int).to_dict(),
               "hecho_el": datetime.now(UTC).isoformat(timespec="seconds")}
        rec["horas_por_barra"] = {str(k): v for k, v in rec["horas_por_barra"].items()}
        with (out_dir / STATE_FILE).open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
        state[str(d)] = rec
        used += idx.calls
        done += 1
        log.info("%s: %d llamadas, %d barras, count=%s (acumulado %d llamadas, %d días)",
                 d, idx.calls, len(found), idx.count, used, done)
    return {"dias": done, "llamadas": used}


# --------------------------------------------------------------------------------------------
# Horario normalizado
# --------------------------------------------------------------------------------------------


def to_hourly(df: pd.DataFrame, descargado_el: str | None = None) -> pd.DataFrame:
    """Filas v2 de las 8 barras → `HOURLY_COLS` (fuente "v2"). Ver regla de horas arriba."""
    if df.empty:
        return pd.DataFrame(columns=HOURLY_COLS)
    recs = []
    for (barra, fecha), g in df.groupby(["barra", "fecha"]):
        d = date.fromisoformat(str(fecha)[:10])
        idx = local_day_hours_utc(d)
        n = len(idx)
        hmax = int(g["hora"].max())
        for h, v in zip(g["hora"].astype(int), g["cmg_usd_mwh"], strict=True):
            k = h - 1
            if n == 23 and hmax == 24:
                if h == 1:  # 00:00 local no existe: hora fantasma
                    continue
                k = h - 2
            if 0 <= k < n:
                recs.append((barra, idx[k], v))
    out = pd.DataFrame(recs, columns=["barra", "ts_utc", "cmg_usd_mwh"])
    out["ts_utc"] = pd.to_datetime(out["ts_utc"], utc=True)
    out["ts_local_inicio"] = out["ts_utc"].dt.tz_convert(TZ_LOCAL)
    out["n_cuartos"] = pd.array([pd.NA] * len(out), dtype="Int64")
    out["version"] = "REAL (v2)"
    out["fuente"] = "v2"
    out["descargado_el"] = descargado_el or datetime.now(UTC).isoformat()
    return out[HOURLY_COLS].sort_values(["barra", "ts_utc"]).reset_index(drop=True)


def load_hourly(out_dir: Path = OUT_DIR) -> pd.DataFrame:
    files = sorted(Path(out_dir).glob("*.parquet"))
    if not files:
        return pd.DataFrame(columns=HOURLY_COLS)
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    stamp = datetime.fromtimestamp(max(f.stat().st_mtime for f in files), UTC).isoformat()
    return to_hourly(df, stamp)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="CMg real v2 (8 barras), reanudable")
    ap.add_argument("--start", default="2023-01-01")
    ap.add_argument("--end", default="2024-07-14")
    ap.add_argument("--max-calls", type=int, default=8000)
    ap.add_argument("--min-interval", type=float, default=MIN_INTERVAL_S)
    ap.add_argument("--forward", action="store_true", help="recorre de start a end")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    res = run(date.fromisoformat(args.start), date.fromisoformat(args.end),
              max_calls=args.max_calls, min_interval_s=args.min_interval,
              backwards=not args.forward)
    log.info("fin: %s", res)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
