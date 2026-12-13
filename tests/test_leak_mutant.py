"""Mutante de fuga con control de poder.

1. Alterar TODO dato con `disponible_desde` > compuerta(D) (demanda de D−1 en adelante, corridas
   publicadas después de la compuerta, ERA5 reciente) no cambia ni un bit del pronóstico de D.
2. Control de poder: alterar un dato anterior a la compuerta que el modelo usa SÍ lo cambia
   (sin esto, el punto 1 podría pasar en vacío). Para el LightGBM mínimo, la última hora de D−2
   (publicada exactamente en la compuerta) y la corrida asignada; para el ingenuo semanal, el
   dato más reciente que usa: la última hora de D−7.
"""

from dataclasses import replace
from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from energia.backtest import run_backtest
from energia.data.synthetic import synthetic_world
from energia.models.baselines import LightGBMMinimal, NaiveWeekly, SameType4w, TaoVanilla
from energia.timeutil import TZ_LOCAL, gate

TARGET_DAYS = [date(2024, 4, 6), date(2024, 4, 17)]  # sábado de 25 h y un miércoles


def _lgbm():
    return LightGBMMinimal(rounds=80)


@pytest.fixture(scope="module")
def world():
    return synthetic_world(date(2024, 1, 1), date(2024, 4, 30), seed=7)


def _forecast(model, sources, D, train_weather="singleruns"):
    res = run_backtest(model, sources, D, D, refit="never", train_weather=train_weather)
    return res.predictions["yhat"].to_numpy()


def _mutate_after_gate(sources, g, seed=0):
    rng = np.random.default_rng(seed)

    def bump(df, cols, scale):
        if df is None:
            return None
        df = df.copy()
        late = df["disponible_desde"] > g
        assert late.any(), "el mutante necesita datos posteriores a la compuerta"
        for c in cols:
            df.loc[late, c] = df.loc[late, c] + scale * (1 + rng.random(late.sum()))
        return df

    wcols = ["temperature_2m", "apparent_temperature", "dew_point_2m", "shortwave_radiation",
             "cloud_cover", "wind_speed_10m"]
    return replace(sources,
                   target=bump(sources.target, ["y"], 5_000.0),
                   weather=bump(sources.weather, wcols, 15.0),
                   weather_train=bump(sources.weather_train, wcols, 15.0),
                   _validated=False)


def _mutate_target_hour(sources, day, local_hour, delta):
    t = sources.target.copy()
    local = t["ts_utc"].dt.tz_convert(TZ_LOCAL)
    sel = (local.dt.date == day) & (local.dt.hour == local_hour)
    assert sel.sum() >= 1
    t.loc[sel, "y"] += delta
    return replace(sources, target=t, _validated=True), t.loc[sel, "disponible_desde"].max()


MODELS = {
    "naive_weekly": (NaiveWeekly, "singleruns"),
    "same_type_4w": (SameType4w, "singleruns"),
    "lgbm_minimal": (_lgbm, "singleruns"),
    "lgbm_minimal_era5": (_lgbm, "era5"),
    "tao_vanilla_recency": (lambda: TaoVanilla(recency=True), "era5"),
}


@pytest.mark.parametrize("D", TARGET_DAYS, ids=str)
@pytest.mark.parametrize("name", list(MODELS))
def test_mutating_after_gate_changes_nothing(world, name, D):
    factory, tw = MODELS[name]
    base = _forecast(factory(), world, D, tw)
    mutant = _mutate_after_gate(world, gate(D), seed=len(name))
    assert mutant.target["y"].sum() != world.target["y"].sum()
    out = _forecast(factory(), mutant, D, tw)
    assert np.isfinite(base).all()
    np.testing.assert_array_equal(base, out)


@pytest.mark.parametrize("D", TARGET_DAYS, ids=str)
def test_power_naive_weekly_last_hour_of_d_minus_7(world, D):
    base = _forecast(NaiveWeekly(), world, D)
    mutated, avail = _mutate_target_hour(world, D - timedelta(days=7), 23, 1_000.0)
    assert avail <= gate(D)
    out = _forecast(NaiveWeekly(), mutated, D)
    changed = base != out
    assert changed.any()
    # solo cambian las filas de las 23 h locales (dos en el día de 25 h)
    n23 = 2 if D == date(2024, 4, 6) else 1
    assert changed.sum() == n23


@pytest.mark.parametrize("D", TARGET_DAYS, ids=str)
def test_power_lgbm_last_hour_of_d_minus_2(world, D):
    """La última hora de D−2 se publica exactamente en la compuerta: debe usarse."""
    base = _forecast(_lgbm(), world, D)
    mutated, avail = _mutate_target_hour(world, D - timedelta(days=2), 23, 3_000.0)
    assert avail == gate(D)
    out = _forecast(_lgbm(), mutated, D)
    assert not np.array_equal(base, out)


def test_power_lgbm_assigned_run(world):
    """Alterar la corrida asignada (00z de D−1, publicada antes de la compuerta) sí cambia."""
    D = TARGET_DAYS[1]
    base = _forecast(_lgbm(), world, D)
    w = world.weather.copy()
    run = pd.Timestamp(D - timedelta(days=1)).tz_localize("UTC")
    sel = w["run_utc"] == run
    assert (w.loc[sel, "disponible_desde"] <= gate(D)).all()
    w.loc[sel, "temperature_2m"] += 12.0
    out = _forecast(_lgbm(), replace(world, weather=w, _validated=False), D)
    assert not np.array_equal(base, out)


def test_power_reaches_one_microsecond_before_gate(world):
    """Si la última hora de D−2 se publicara 1 µs después de la compuerta, ya no se usa."""
    D = TARGET_DAYS[1]
    g = gate(D)
    t = world.target.copy()
    local = t["ts_utc"].dt.tz_convert(TZ_LOCAL)
    sel = (local.dt.date == D - timedelta(days=2)) & (local.dt.hour == 23)
    late = t.copy()
    late.loc[sel, "disponible_desde"] = g + pd.Timedelta(1, unit="us")
    late_y = late.copy()
    late_y.loc[sel, "y"] += 3_000.0
    a = _forecast(_lgbm(), replace(world, target=late, _validated=True), D)
    b = _forecast(_lgbm(), replace(world, target=late_y, _validated=True), D)
    np.testing.assert_array_equal(a, b)
