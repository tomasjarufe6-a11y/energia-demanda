"""Suma horaria de retiros por tipo (`demanda-real-estimada/v4`), a partir del caché de páginas.

Hallazgos (2026-12-15, ver reports/b_mape_retiros_2024-12.md):
- `fecha_hora` marca el **inicio** de la hora. Su zona no está cerrada: el informe 12
  (sept-2026, contra la Qlik) dijo UTC−4 fija; en dic-2024 la forma horaria calza mucho
  mejor con hora local (correlación de las diferencias horarias contra la real v2: 0,86/0,84
  con hora local contra 0,49/0,58 con UTC−4 fija). Por eso hay dos convenciones:
  `"local"` (por defecto: reloj de America/Santiago) y `"utc-4"` (en verano, el día local
  D va de `D−1 23:00` a `D 22:00`). Los días de cambio de hora no están verificados.
- `medida_kwh` viene con signo negativo (retiro). La demanda en MWh es `−Σ medida_kwh / 1000`.
- Tipos vistos: R (regulados), L (libres), L_D (libres en distribución), entre otros.
- Las páginas vienen ordenadas por `fecha_hora`; un día trae ~395.000 filas
  (`limit=20000` funciona, 20 páginas; `limit` ≥ 30.000 responde 502).

Los archivos de caché los escribe `energia.ingest.coordinador.fetch_page`:
`<cache_dir>/demanda-real-estimada_v4_<D>_<D>_p<n>_limit<L>.json`.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Sequence
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from energia.timeutil import TZ_LOCAL

RESOURCE = "demanda-real-estimada"
VERSION = "v4"
CACHE_DIR = Path("data/raw/coordinador") / RESOURCE
TIPOS_DEMANDA = ("R", "L", "L_D")
FIXED_TZ = "Etc/GMT+4"  # UTC−4 fija (signo POSIX invertido)
CONVENCIONES = ("local", "utc-4")

_PAGE_RE = re.compile(r"_p(\d+)_limit(\d+)\.json$")


def _page_files(day: date, cache_dir: Path) -> dict[int, dict[int, Path]]:
    """{limit: {página: ruta}} de las páginas en caché para un día (consulta de un solo día)."""
    out: dict[int, dict[int, Path]] = {}
    for f in Path(cache_dir).glob(f"{RESOURCE}_{VERSION}_{day}_{day}_p*_limit*.json"):
        m = _PAGE_RE.search(f.name)
        if m:
            out.setdefault(int(m.group(2)), {})[int(m.group(1))] = f
    return out


def _read(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_day(
    day: date, cache_dir: Path | str = CACHE_DIR, *, allow_partial: bool = False
) -> pd.DataFrame:
    """Filas crudas de un día de consulta (`startDate = endDate = day`).

    Usa el `limit` con el juego de páginas completo (0 … totalPages−1); si hay varios,
    el mayor. Con `allow_partial=True` devuelve las páginas que haya del mayor `limit`
    (sirve para leer solo las últimas páginas de un día). Lanza FileNotFoundError si no
    hay nada utilizable.
    """
    by_limit = _page_files(day, Path(cache_dir))
    chosen: dict[int, Path] | None = None
    for limit in sorted(by_limit, reverse=True):
        pages = by_limit[limit]
        tp = _read(pages[min(pages)]).get("totalPages")
        if tp is not None and set(range(int(tp))) <= set(pages):
            chosen = {p: pages[p] for p in range(int(tp))}
            break
    if chosen is None and allow_partial and by_limit:
        chosen = by_limit[max(by_limit)]
    if chosen is None:
        raise FileNotFoundError(f"Sin juego completo de páginas de {RESOURCE} para {day}")
    rows: list[dict] = []
    for p in sorted(chosen):
        rows.extend(_read(chosen[p]).get("data") or [])
    return pd.DataFrame(rows)


def hourly_by_tipo(raw: pd.DataFrame) -> pd.DataFrame:
    """MWh por hora (`fecha_hora`, UTC−4 fija, inicio de hora) y tipo: −Σ kWh / 1000."""
    df = raw[["fecha_hora", "tipo", "medida_kwh"]].copy()
    df["fecha_hora"] = pd.to_datetime(df["fecha_hora"])
    df["mwh"] = -df["medida_kwh"].astype(float) / 1000.0
    return df.pivot_table(
        index="fecha_hora", columns="tipo", values="mwh", aggfunc="sum", fill_value=0.0
    ).sort_index()


def add_time_keys(fecha_hora: pd.Series | pd.Index, convencion: str = "local") -> pd.DataFrame:
    """De `fecha_hora` a `ts_utc`, `fecha_local` y `hora_cen` (1–24, fin de hora)."""
    if convencion not in CONVENCIONES:
        raise ValueError(f"convencion debe ser una de {CONVENCIONES}")
    idx = pd.DatetimeIndex(fecha_hora)
    if convencion == "utc-4":
        ts_utc = idx.tz_localize(FIXED_TZ).tz_convert("UTC")
    else:
        ts_utc = idx.tz_localize(TZ_LOCAL, ambiguous=True, nonexistent="shift_forward").tz_convert(
            "UTC"
        )
    local = ts_utc.tz_convert(TZ_LOCAL)
    return pd.DataFrame(
        {
            "ts_utc": ts_utc,
            "fecha_local": local.tz_localize(None).normalize(),
            "hora_cen": local.hour + 1,
        }
    )


def suma_horaria(
    days: Iterable[date],
    tipos: Sequence[str] | None = TIPOS_DEMANDA,
    cache_dir: Path | str = CACHE_DIR,
    *,
    por_tipo: bool = False,
    convencion: str = "local",
) -> pd.DataFrame:
    """Demanda horaria por día local a partir de los retiros en caché.

    Para cada día local D lee el día de consulta D; con `convencion="utc-4"` lee además,
    si está en caché, el día D−1 (en verano, la hora local 00–01 cae en `D−1 23:00`
    UTC−4; bastan sus últimas páginas). Solo devuelve horas
    cuyo día local está en `days`. `tipos=None` suma todos los tipos.
    Columnas: ts_utc, fecha_local, hora_cen, mwh (y una columna por tipo si `por_tipo`).
    """
    days = sorted(set(days))
    query_days = set(days)
    if convencion == "utc-4":
        query_days |= {d - timedelta(days=1) for d in days}
    query_days = sorted(query_days)
    frames = []
    for q in query_days:
        try:
            raw = load_day(q, cache_dir, allow_partial=q not in days)
        except FileNotFoundError:
            if q in days:
                raise
            continue
        if not raw.empty:
            frames.append(hourly_by_tipo(raw))
    if not frames:
        return pd.DataFrame(columns=["ts_utc", "fecha_local", "hora_cen", "mwh"])
    h = pd.concat(frames).fillna(0.0)
    h = h.groupby(level=0).sum()  # una hora no se reparte entre días de consulta
    cols = list(h.columns) if tipos is None else [t for t in tipos if t in h.columns]
    out = add_time_keys(h.index, convencion)
    out["mwh"] = h[cols].sum(axis=1).to_numpy()
    if por_tipo:
        for c in h.columns:
            out[c] = h[c].to_numpy()
    keep = out["fecha_local"].dt.date.isin(days)
    return out.loc[keep].reset_index(drop=True)


def mape_diario(pron: pd.Series, real: pd.Series) -> float:
    """MAPE (%) entre dos series alineadas por índice; ignora horas faltantes."""
    a, b = pron.align(real, join="inner")
    return float((100 * (a - b).abs() / b).mean())
