"""Serie objetivo horaria: `load_target(name) -> DataFrame[ts_utc, y, disponible_desde]`.

Regla de disponibilidad (SINTESIS D10): la demanda de la hora t del día local d se conoce desde
las 08:00 locales del día d+1. Así, en la compuerta de D (08:00 de D−1) está todo D−2 y nada de
D−1. `disponible_desde` se calcula con esa regla, nunca con la fecha de descarga.

Proveedores:
- `gen_bruta` (provisorio): `data/interim/coordinador/demanda_neta.parquet`, columna
  `gen_bruta_mwh`. Puede estar incompleto mientras corre la descarga histórica.
- `synthetic`: serie sintética determinista para tests (ver `energia.data.synthetic`).

Toda carga respeta `split.dev_limit()`: no salen filas de días locales posteriores.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, time, timedelta
from pathlib import Path

import pandas as pd

from energia.split import dev_limit
from energia.timeutil import TZ_LOCAL

ROOT = Path(__file__).resolve().parents[3]
GEN_BRUTA_PATH = ROOT / "data" / "interim" / "coordinador" / "demanda_neta.parquet"
TARGET_COLUMNS = ["ts_utc", "y", "disponible_desde"]
PUBLICATION_LOCAL_TIME = time(8, 0)


class TargetUnavailable(FileNotFoundError):
    """La serie objetivo pedida no existe en disco."""


def local_date(ts_utc: pd.Series) -> pd.Series:
    """Día local (America/Santiago) de cada instante UTC."""
    return ts_utc.dt.tz_convert(TZ_LOCAL).dt.date


def publication_time(d: date) -> pd.Timestamp:
    """Instante (UTC) desde el que se conoce todo el día local `d`: 08:00 local de d+1."""
    local = datetime.combine(d + timedelta(days=1), PUBLICATION_LOCAL_TIME, tzinfo=TZ_LOCAL)
    return pd.Timestamp(local).tz_convert("UTC")


def target_disponible_desde(ts_utc: pd.Series) -> pd.Series:
    """`disponible_desde` (UTC) de cada hora según D10."""
    days = local_date(ts_utc)
    table = {d: publication_time(d) for d in pd.unique(days)}
    return pd.Series(pd.DatetimeIndex(days.map(table)), index=ts_utc.index,
                     name="disponible_desde").dt.as_unit("ns")


def normalize_target(df: pd.DataFrame, y_col: str = "y") -> pd.DataFrame:
    """Deja la tabla en el contrato: ts_utc (UTC, único, ordenado), y, disponible_desde."""
    out = pd.DataFrame({
        "ts_utc": pd.to_datetime(df["ts_utc"], utc=True).dt.as_unit("ns"),
        "y": pd.to_numeric(df[y_col], errors="coerce").astype("float64"),
    })
    out = out.dropna(subset=["y"]).sort_values("ts_utc")
    if out["ts_utc"].duplicated().any():
        dup = out.loc[out["ts_utc"].duplicated(), "ts_utc"].iloc[0]
        raise ValueError(f"ts_utc duplicado en la serie objetivo: {dup}")
    out = out.reset_index(drop=True)
    out["disponible_desde"] = target_disponible_desde(out["ts_utc"])
    limit = dev_limit()
    return out[local_date(out["ts_utc"]) <= limit].reset_index(drop=True)


def _load_gen_bruta(path: Path | str | None = None) -> pd.DataFrame:
    p = Path(path) if path is not None else GEN_BRUTA_PATH
    if not p.exists():
        raise TargetUnavailable(
            f"no existe {p}: corre la carga histórica del Coordinador "
            "(energia.ingest.load_history) antes del backtest")
    df = pd.read_parquet(p, columns=["ts_utc", "gen_bruta_mwh"])
    return normalize_target(df, "gen_bruta_mwh")


def _load_synthetic(start: date = date(2023, 1, 1), end: date = date(2024, 12, 31),
                    seed: int = 0) -> pd.DataFrame:
    from energia.data.synthetic import synthetic_world

    return synthetic_world(start, end, seed=seed).target


PROVIDERS: dict[str, Callable[..., pd.DataFrame]] = {
    "gen_bruta": _load_gen_bruta,
    "synthetic": _load_synthetic,
}


def load_target(name: str, **kwargs) -> pd.DataFrame:
    """Serie objetivo `name` con columnas `ts_utc, y, disponible_desde`."""
    if name not in PROVIDERS:
        raise KeyError(f"serie objetivo desconocida: {name!r} (hay {sorted(PROVIDERS)})")
    df = PROVIDERS[name](**kwargs)
    return df[TARGET_COLUMNS]
