"""Clima normalizado para el backtest (lectura de `data/interim/clima/`).

Reglas (SINTESIS D9):
- La única fuente que decide para el día objetivo D es la corrida Single Runs ECMWF IFS
  00z de D−1 (`run_utc == single_run_for(D)`), con `disponible_desde ≤ compuerta(D)`.
- ERA5 es observación: solo puede entrar como clima de las filas de *historia* (entrenamiento)
  y solo si su `disponible_desde` ≤ el instante de ajuste. Nunca para el día pronosticado.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from energia.ingest.openmeteo import INTERIM_DIR, single_run_for  # noqa: F401 (reexport)

SINGLERUNS_PATH = INTERIM_DIR / "singleruns_ecmwf_ifs.parquet"
ERA5_PATH = INTERIM_DIR / "era5.parquet"
OBSERVED_TYPE = "observado_era5"

# variable de Open-Meteo -> nombre corto en las features
WEATHER_VARS = {
    "temperature_2m": "temp",
    "apparent_temperature": "tapp",
    "dew_point_2m": "dew",
    "shortwave_radiation": "rad",
    "cloud_cover": "cloud",
    "wind_speed_10m": "wind",
}


class ObservedWeatherForbidden(ValueError):
    """Se pasó clima observado (ERA5) donde solo vale un pronóstico archivado."""


def _utc_ns(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s, utc=True).dt.as_unit("ns")


def validate_forecast_weather(df: pd.DataFrame) -> pd.DataFrame:
    """Comprueba que `df` sea un pronóstico archivado (Single Runs) y normaliza tipos."""
    if "tipo" in df.columns and (df["tipo"] == OBSERVED_TYPE).any():
        raise ObservedWeatherForbidden("ERA5 (observado) no puede ser el clima del pronóstico")
    missing = {"ts_utc", "punto", "run_utc", "disponible_desde"} - set(df.columns)
    if missing:
        raise ObservedWeatherForbidden(
            f"el clima del pronóstico necesita {sorted(missing)} (¿es una observación?)")
    out = df.copy()
    for c in ("ts_utc", "run_utc", "disponible_desde"):
        out[c] = _utc_ns(out[c])
    bad = out["disponible_desde"] < out["run_utc"]
    if bad.any():
        raise ValueError("corridas con disponible_desde anterior a run_utc")
    return out


def validate_observed_weather(df: pd.DataFrame) -> pd.DataFrame:
    missing = {"ts_utc", "punto", "disponible_desde"} - set(df.columns)
    if missing:
        raise ValueError(f"al clima observado le faltan {sorted(missing)}")
    out = df.copy()
    for c in ("ts_utc", "disponible_desde"):
        out[c] = _utc_ns(out[c])
    return out


def load_singleruns(path: Path | str | None = None) -> pd.DataFrame | None:
    p = Path(path) if path is not None else SINGLERUNS_PATH
    if not p.exists():
        return None
    return validate_forecast_weather(pd.read_parquet(p))


def load_era5(path: Path | str | None = None) -> pd.DataFrame | None:
    p = Path(path) if path is not None else ERA5_PATH
    if not p.exists():
        return None
    return validate_observed_weather(pd.read_parquet(p))
