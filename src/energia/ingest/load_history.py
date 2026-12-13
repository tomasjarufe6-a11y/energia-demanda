"""Carga histórica reanudable del Coordinador (demanda neta y pronóstico de demanda).

Límites duros (términos del Coordinador, SINTESIS D2): como máximo 60 llamadas por hora y una
cada >= 4 s. Aquí: ventana deslizante de 56 llamadas/hora y 4,2 s mínimo, persistida en
`data/raw/coordinador/_llamadas.log` para que el límite valga entre reinicios. Cada llamada
real se cuenta y se registra; las respuestas ya en caché no cuestan llamadas.

Convención horaria (ver docs/fuentes.md, "Carga histórica"): `fecha_hora` es la hora LOCAL
(America/Santiago) de INICIO de la hora y `hora` (hora_cen) es su ordinal 1..24 del día local.
`ts_utc` = inicio de la hora en UTC. En días de 23/25 horas se marca `dst_ambiguo`.

Los pronósticos descargados son "la versión vigente al descargar", no necesariamente la
emitida en D−1.
"""

from __future__ import annotations

import argparse
import json
import logging
import time
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pandas as pd

from energia.ingest.coordinador import RAW_DIR, _rows, _total_pages, fetch_page, page_cache_path
from energia.timeutil import local_day_hours_utc

log = logging.getLogger("load_history")

INTERIM_DIR = Path("data/interim/coordinador")
CALL_LOG = RAW_DIR / "_llamadas.log"
MAX_PER_HOUR = 56  # tope duro 60; margen por reintentos internos del cliente
MIN_GAP_S = 4.2  # tope duro 4 s
LIMIT = 10_000

DN = ("demanda-neta", "v4")
PR = ("pronosticos-demanda-corto-plazo", "v4")
PRIORITY_MONTHS = ["2024-12", "2025-06", "2025-08", "2025-09", "2025-12", "2026-03", "2026-06"]


class Budget(Exception):
    """Se agotó el presupuesto de tiempo de la corrida."""


# --------------------------------------------------------------------------- llamadas
class Throttle:
    def __init__(self, deadline: float | None = None, gap_s: float = MIN_GAP_S,
                 max_per_hour: int | None = MAX_PER_HOUR):
        self.deadline = deadline
        self.gap_s = gap_s
        self.max_per_hour = max_per_hour
        self.n = 0  # llamadas reales de esta corrida
        self._last = 0.0

    def _recent(self) -> list[float]:
        if not CALL_LOG.exists():
            return []
        now = time.time()
        ts = [float(x) for x in CALL_LOG.read_text().split() if x]
        return [t for t in ts if now - t < 3600]

    def wait(self) -> None:
        while True:
            now = time.time()
            if self.deadline and now > self.deadline:
                raise Budget
            recent = self._recent()
            need = 0.0
            if self.max_per_hour and len(recent) >= self.max_per_hour:
                need = max(need, recent[-self.max_per_hour] + 3600 + 1 - now)
            if recent:
                need = max(need, recent[-1] + self.gap_s - now)
            need = max(need, self._last + self.gap_s - now)
            if need <= 0:
                return
            time.sleep(min(need, 30))

    def get(self, resource: str, version: str, start: date, end: date, page: int, cache_dir: Path,
            limit: int = LIMIT):
        path = page_cache_path(resource, version, start, end, page, limit, cache_dir)
        if not path.exists():
            self.wait()
            CALL_LOG.parent.mkdir(parents=True, exist_ok=True)
            with CALL_LOG.open("a") as f:  # se registra antes de llamar (cuenta aunque falle)
                f.write(f"{time.time():.1f}\n")
            self.n += 1
            self._last = time.time()
            log.info("llamada %d: %s %s..%s p%d", self.n, resource, start, end, page)
        return fetch_page(resource, version, start, end, page, limit, cache_dir, self.gap_s)

    def range(self, resource: str, version: str, start: date, end: date, cache_dir: Path) -> int:
        """Descarga todas las páginas de un rango; devuelve filas."""
        page, total = 1, 0
        while True:
            payload = self.get(resource, version, start, end, page, cache_dir)
            total += len(_rows(payload))
            tp = _total_pages(payload) or 0
            if page >= tp:
                return total
            page += 1


# --------------------------------------------------------------------------- rangos
def month_ranges(first: date, last: date) -> list[tuple[date, date]]:
    out, d = [], first.replace(day=1)
    while d <= last:
        nxt = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
        out.append((max(d, first), min(nxt - timedelta(days=1), last)))
        d = nxt
    return out


def find_first_day(th: Throttle, lo: date, hi: date, cache_dir: Path) -> date:
    """Bisección del primer día con datos (lo sin datos, hi con datos); 1 llamada por paso."""
    def has(d: date) -> bool:
        p = th.get(*PR, d, d, 1, cache_dir, limit=1)
        return bool(_rows(p))

    while (hi - lo).days > 1:
        mid = lo + (hi - lo) // 2
        lo, hi = (lo, mid) if has(mid) else (mid, hi)
    return hi


def pron_blocks(first: date, last: date, days: int = 2) -> list[tuple[date, date]]:
    out, d = [], first
    while d <= last:
        out.append((d, min(d + timedelta(days=days - 1), last)))
        d += timedelta(days=days)
    return out


def order_blocks(blocks: list[tuple[date, date]]) -> list[tuple[date, date]]:
    pri = []
    for m in PRIORITY_MONTHS:
        y, mo = map(int, m.split("-"))
        a = date(y, mo, 1)
        b = (a.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
        pri.append((a, b))
    inside = [bl for a, b in pri for bl in blocks if bl[0] <= b and bl[1] >= a]
    seen = set(inside)
    centers = [a + (b - a) / 2 for a, b in pri]
    rest = [bl for bl in blocks if bl not in seen]
    rest.sort(key=lambda bl: min(abs((bl[0] - c).days) for c in centers))
    return list(dict.fromkeys(inside)) + rest


# --------------------------------------------------------------------------- normalizar
def cen_to_utc(fecha_hora: pd.Series, hora: pd.Series) -> pd.DataFrame:
    """Hora local CEN -> UTC. Devuelve ts_utc, fecha_local, hora_cen, dst_ambiguo, hora_fantasma.

    Convención inferida de los datos crudos (abril y septiembre de 2024):
    - Siempre hay `hora` 1..24; el día de 25 horas trae además `hora` 25.
    - `fecha_hora` es la hora local de inicio de la hora (hora 1 = 00:00 local).
    - Día de 25 horas (2024-04-06): `hora` 1..25 es el orden cronológico; la 25 viene
      con `fecha_hora` 00:00 (mal sellada) y es la última hora UTC del día. ts = idx[hora-1].
    - Día de 23 horas (2024-09-08): el CEN publica la hora inexistente 00:00 (`hora` 1)
      con valor 0.0. Ese registro queda con ts_utc = NaT y `hora_fantasma` = True (se conserva
      el crudo, no se inventa instante); las demás se ubican por su reloj local.
    """
    f = pd.to_datetime(fecha_hora)
    fecha = f.dt.normalize()
    hh = hora.astype("int64").to_numpy()
    days = {d: local_day_hours_utc(d.date()) for d in fecha.unique()}
    ts, amb, ghost = [], [], []
    for d, fh, h in zip(fecha, f, hh, strict=True):
        idx = days[d]
        n = len(idx)
        if n == 25:
            t = idx[h - 1] if 1 <= h <= 25 else pd.NaT
            g = False
        elif n == 23:
            # la hora local 00:00 no existe: el reloj k >= 1 es la posición k-1
            t = idx[fh.hour - 1] if fh.hour >= 1 else pd.NaT
            g = pd.isna(t)
        else:
            t = idx[h - 1] if 1 <= h <= n else pd.NaT
            g = False
        ts.append(t)
        amb.append(n != 24)
        ghost.append(bool(g))
    out = pd.DataFrame({"fecha_local": fecha, "hora_cen": hh})
    out["ts_utc"] = pd.to_datetime(ts, utc=True)
    out["dst_ambiguo"] = amb
    out["hora_fantasma"] = ghost
    return out[["ts_utc", "fecha_local", "hora_cen", "dst_ambiguo", "hora_fantasma"]]


def _load_raw(cache_dir: Path) -> pd.DataFrame:
    parts = []
    for f in sorted(cache_dir.glob("*.json")):
        meta = f.with_name(f.name + ".meta.json")
        rows = _rows(json.loads(f.read_text(encoding="utf-8")))
        if not rows or f.name.endswith("_limit1.json"):
            continue  # vacío o sonda de bisección (1 fila)
        df = pd.DataFrame(rows)
        df["descargado_el"] = (
            json.loads(meta.read_text(encoding="utf-8"))["descargado_el"] if meta.exists() else None
        )
        parts.append(df)
    if not parts:
        return pd.DataFrame()
    out = pd.concat(parts, ignore_index=True)
    out["descargado_el"] = pd.to_datetime(out["descargado_el"], utc=True)
    return out


def normalize_demanda_neta() -> Path | None:
    raw = _load_raw(RAW_DIR / DN[0])
    if raw.empty:
        return None
    t = cen_to_utc(raw["fecha_hora"], raw["hora"])
    df = pd.concat([t, raw.drop(columns=["fecha_hora", "hora"])], axis=1)
    df = df[~df["hora_fantasma"]].drop(columns="hora_fantasma")  # el crudo conserva la fila
    df = df.sort_values(["fecha_local", "hora_cen", "descargado_el"])
    df = df.drop_duplicates(["fecha_local", "hora_cen"], keep="last").reset_index(drop=True)
    return _write(df, "demanda_neta.parquet")


def aggregate_system(barra: pd.DataFrame) -> pd.DataFrame:
    g = barra.groupby(["fecha_local", "hora_cen"], sort=True)
    out = g.agg(ts_utc=("ts_utc", "first"), dst_ambiguo=("dst_ambiguo", "first"),

                energia_mwh=("energia_mwh", "sum"), n_barras=("barra", "nunique"),
                descargado_el=("descargado_el", "max")).reset_index()
    return out[["ts_utc", "fecha_local", "hora_cen", "dst_ambiguo", "energia_mwh", "n_barras",
                "descargado_el"]]


def normalize_pronostico() -> tuple[Path, Path] | None:
    raw = _load_raw(RAW_DIR / PR[0])
    if raw.empty:
        return None
    t = cen_to_utc(raw["fecha_hora"], raw["hora"])
    df = pd.concat([t, raw.drop(columns=["fecha_hora", "hora", "anio", "mes", "dia"],
                                errors="ignore")], axis=1)
    df = df[~df["hora_fantasma"]].drop(columns="hora_fantasma")  # el crudo conserva la fila
    df = df.sort_values(["fecha_local", "hora_cen", "barra", "descargado_el"])
    df = df.drop_duplicates(["fecha_local", "hora_cen", "barra"], keep="last")
    df = df.reset_index(drop=True)
    return _write(df, "pronostico_barra.parquet"), _write(aggregate_system(df),
                                                          "pronostico_sistema.parquet")


def _write(df: pd.DataFrame, name: str) -> Path:
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    p = INTERIM_DIR / name
    df.to_parquet(p, index=False)
    log.info("escrito %s (%d filas)", p, len(df))
    return p


# --------------------------------------------------------------------------- comandos
def run_demanda_neta(th: Throttle) -> None:
    yesterday = datetime.now(UTC).astimezone().date() - timedelta(days=1)
    for a, b in month_ranges(date(2018, 1, 1), yesterday):
        th.range(*DN, a, b, RAW_DIR / DN[0])


def run_pronostico(th: Throttle, first: date | None = None) -> None:
    cache = RAW_DIR / PR[0]
    first = first or find_first_day(th, date(2022, 6, 15), date(2024, 6, 15), cache)
    log.info("primer día con datos del pronóstico: %s", first)
    (RAW_DIR / "_primer_dia_pronostico.txt").write_text(str(first))
    tomorrow = datetime.now(UTC).astimezone().date() + timedelta(days=1)
    for a, b in order_blocks(pron_blocks(first, tomorrow)):
        th.range(*PR, a, b, cache)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["demanda-neta", "pronostico", "todo", "normalizar"])
    ap.add_argument("--max-hours", type=float, default=6.0)
    ap.add_argument("--gap-s", type=float, default=MIN_GAP_S, help="segundos entre llamadas")
    ap.add_argument("--max-per-hour", type=int, default=MAX_PER_HOUR,
                    help="0 = sin tope horario")
    ap.add_argument("--first-day", type=date.fromisoformat, default=None)
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    th = Throttle(time.time() + a.max_hours * 3600, a.gap_s, a.max_per_hour or None)
    try:
        if a.cmd in ("demanda-neta", "todo"):
            run_demanda_neta(th)
        if a.cmd in ("pronostico", "todo"):
            run_pronostico(th, a.first_day)
    except Budget:
        log.warning("presupuesto de tiempo agotado; reanudable")
    finally:
        log.info("llamadas reales en esta corrida: %d", th.n)
        normalize_demanda_neta()
        normalize_pronostico()


if __name__ == "__main__":
    main()
