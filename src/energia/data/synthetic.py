"""Mundo sintético determinista para tests: demanda, corridas Single Runs y ERA5.

La demanda depende de la hora local, del día de la semana, de la estación y de la temperatura
"verdadera" de los tres puntos; el clima pronosticado es esa verdad más un error que crece con
el plazo. Hay dos corridas por día (00z, la asignada, y 12z, publicada después de la
compuerta) para que los tests puedan comprobar que solo se usa la asignada.
"""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

from energia.data.sources import Sources
from energia.data.target import normalize_target
from energia.data.weather import OBSERVED_TYPE, WEATHER_VARS
from energia.timeutil import TZ_LOCAL

SYNTH_POINTS = pd.DataFrame({
    "punto": ["antofagasta", "quinta_normal", "concepcion"],
    "macrozona": ["Norte", "Centro", "Sur"],
    "peso_poblacion": [0.2, 0.5, 0.3],
})
RUN_HOURS = (0, 12)
RUN_LATENCY = pd.Timedelta(8, unit="h")
FORECAST_HOURS = 53
ERA5_LAG = pd.Timedelta(5, unit="D")


def _hours(start: date, end: date) -> pd.DatetimeIndex:
    a = pd.Timestamp(start).tz_localize(TZ_LOCAL).tz_convert("UTC")
    b = pd.Timestamp(end + timedelta(days=1)).tz_localize(TZ_LOCAL).tz_convert("UTC")
    return pd.date_range(a, b, freq="h", inclusive="left").as_unit("ns")


def _truth(ts: pd.DatetimeIndex, rng: np.random.Generator) -> pd.DataFrame:
    """Clima verdadero horario por punto."""
    n = len(ts)
    local = ts.tz_convert(TZ_LOCAL)
    doy = local.dayofyear.to_numpy()
    hour = local.hour.to_numpy()
    season = np.cos(2 * np.pi * (doy - 15) / 365.25)  # +1 en enero (verano austral)
    diurnal = np.sin(2 * np.pi * (hour - 9) / 24)
    frames = []
    for k, p in enumerate(SYNTH_POINTS["punto"]):
        drift = np.cumsum(rng.normal(0, 0.15, n))
        drift -= pd.Series(drift).rolling(24 * 10, min_periods=1).mean().to_numpy()
        temp = 14 + 6 * season - 3 * k + 6 * diurnal + drift
        frames.append(pd.DataFrame({
            "ts_utc": ts,
            "punto": p,
            "temperature_2m": temp,
            "apparent_temperature": temp - 1.5,
            "dew_point_2m": temp - 6 + rng.normal(0, 1, n),
            "relative_humidity_2m": np.clip(60 - 2 * diurnal * 10, 5, 100),
            "cloud_cover": np.clip(40 + rng.normal(0, 20, n), 0, 100),
            "shortwave_radiation": np.clip(800 * diurnal, 0, None),
            "wind_speed_10m": np.abs(8 + rng.normal(0, 3, n)),
            "precipitation": 0.0,
        }))
    return pd.concat(frames, ignore_index=True)


def _demand(ts: pd.DatetimeIndex, truth: pd.DataFrame, rng: np.random.Generator) -> np.ndarray:
    local = ts.tz_convert(TZ_LOCAL)
    hour = local.hour.to_numpy()
    wd = local.weekday.to_numpy()
    doy = local.dayofyear.to_numpy()
    profile = 900 * np.sin(np.pi * np.clip(hour - 6, 0, 17) / 17) + 300 * (hour >= 19)
    week = np.where(wd == 5, -600, np.where(wd == 6, -1000, 0))
    season = 300 * np.cos(2 * np.pi * (doy - 190) / 365.25)
    w = truth.pivot(index="ts_utc", columns="punto", values="temperature_2m")
    t_nat = (w[SYNTH_POINTS["punto"]].to_numpy() * SYNTH_POINTS["peso_poblacion"].to_numpy()
             ).sum(axis=1)
    temp_eff = 25 * np.clip(16 - t_nat, 0, None) + 40 * np.clip(t_nat - 22, 0, None)
    noise = np.zeros(len(ts))
    eps = rng.normal(0, 40, len(ts))
    for i in range(1, len(ts)):
        noise[i] = 0.9 * noise[i - 1] + eps[i]
    trend = 0.05 * np.arange(len(ts)) / 24
    return 8000 + profile + week + season + temp_eff + noise + trend


def _runs(truth: pd.DataFrame, start: date, end: date, rng: np.random.Generator) -> pd.DataFrame:
    """Corridas 00z y 12z de cada día D−1 (D en [start, end])."""
    vars_ = list(WEATHER_VARS) + ["relative_humidity_2m", "precipitation"]
    t = truth.set_index(["ts_utc", "punto"]).sort_index()
    frames = []
    for k in range((end - start).days + 1):
        d = start + timedelta(days=k)
        for h in RUN_HOURS:
            run = (pd.Timestamp(d - timedelta(days=1)).tz_localize("UTC")
                   + pd.Timedelta(int(h), unit="h"))
            steps = pd.date_range(run, periods=FORECAST_HOURS, freq="h").as_unit("ns")
            sub = t.loc[t.index.get_level_values(0).isin(steps)].reset_index()
            lead = ((sub["ts_utc"] - run).dt.total_seconds() / 3600).to_numpy()
            err = rng.normal(0, 1, len(sub)) * (0.5 + lead / 48)
            for v in vars_:
                scale = 1.0 if v in ("temperature_2m", "apparent_temperature", "dew_point_2m") \
                    else 5.0
                sub[v] = sub[v] + err * scale
            for v, (lo, hi) in {"shortwave_radiation": (0, None), "wind_speed_10m": (0, None),
                                "cloud_cover": (0, 100), "relative_humidity_2m": (0, 100)}.items():
                sub[v] = sub[v].clip(lo, hi)
            sub["run_utc"] = run
            sub["plazo_h"] = lead.astype("int16")
            sub["dia_objetivo"] = d
            sub["disponible_desde"] = run + RUN_LATENCY
            frames.append(sub)
    return pd.concat(frames, ignore_index=True)


def synthetic_world(start: date, end: date, seed: int = 0,
                    with_era5: bool = True) -> Sources:
    """Fuentes sintéticas para los días locales [start, end]."""
    rng = np.random.default_rng(seed)
    ts = _hours(start - timedelta(days=1), end + timedelta(days=2))
    truth = _truth(ts, rng)
    y = _demand(ts, truth, rng)
    target = normalize_target(pd.DataFrame({"ts_utc": ts, "y": y}))
    local_day = target["ts_utc"].dt.tz_convert(TZ_LOCAL).dt.date
    target = target[(local_day >= start) & (local_day <= end)].reset_index(drop=True)
    weather = _runs(truth, start, end, rng)
    era5 = None
    if with_era5:
        era5 = truth.copy()
        era5["tipo"] = OBSERVED_TYPE
        era5["disponible_desde"] = era5["ts_utc"] + ERA5_LAG
    return Sources(target=target, weather=weather, weather_train=era5,
                   points=SYNTH_POINTS.copy())
