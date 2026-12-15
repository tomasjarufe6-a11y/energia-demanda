"""Mutante de fuga con control de poder para LEAR, LightGBM y la gemela DFL (C.5.1).

1. Alterar TODO dato posterior a la compuerta de D (CMg de D−1 en adelante y corridas del
   gancho publicadas después de las 08:00 de D−1) no cambia ni un bit del pronóstico de D y
   D+1, aunque la historia alterada se pase también a `fit`.
2. Control de poder: alterar el CMg de D−2 (publicado exactamente en la compuerta) o la corrida
   asignada del gancho SÍ cambia el pronóstico (sin esto, el punto 1 podría pasar en vacío).
"""

from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from energia.bess.contracts import TZ, gate
from energia.bess.forecast.dfl import DFLConfig, DFLForecaster
from energia.bess.forecast.features import ExogenousForecast, price_available_at
from energia.bess.forecast.gbm import LGBMForecaster
from energia.bess.forecast.lear import LEARForecaster
from energia.bess.forecast.synthetic import synthetic_cmg, synthetic_hook

START, END = date(2019, 1, 1), date(2019, 9, 30)
TARGET_DAYS = [date(2019, 9, 7), date(2019, 9, 18)]  # sábado antes del día de 23 h y miércoles


@pytest.fixture(scope="module")
def world():
    return synthetic_cmg(START, END, seed=9), synthetic_hook(START, END, seed=9)


MODELS = {
    "lear": lambda hk: LEARForecaster(windows=(56, 84), hooks=hk),
    "lgbm": lambda hk: LGBMForecaster(window_days=180, rounds=60, hooks=hk),
    "s4g": lambda hk: DFLForecaster(
        0.0, DFLConfig(epochs=10, eval_every=5, stop_days=28, seeds=(0, 1)), hooks=hk
    ),
    "s5": lambda hk: DFLForecaster(
        2.0, DFLConfig(epochs=6, eval_every=3, stop_days=28, seeds=(0,), window_days=120),
        hooks=hk,
    ),
}


def _forecast(name, history, hook, D):
    m = MODELS[name]((hook,))
    m.fit(history, gate(D))
    out = m.predict(D, history)
    assert np.isfinite(out.to_numpy()).all()
    return out.to_numpy()


def _mutate_after_gate(history, hook, D, seed=0):
    rng = np.random.default_rng(seed)
    h = history.copy()
    late = h.index >= pd.Timestamp(D - timedelta(days=1), tz=TZ)  # CMg de D−1 en adelante
    assert late.any()
    assert price_available_at(D - timedelta(days=1)) > gate(D)
    h[late] = h[late] * (1 + rng.random(late.sum())) + 400
    f = hook.frame.copy()
    lf = f["disponible_desde"] > gate(D)
    assert lf.any()
    f.loc[lf, "value"] = f.loc[lf, "value"] + 5 * (1 + rng.random(lf.sum()))
    return h, ExogenousForecast(hook.name, f, hook.description)


@pytest.fixture(scope="module")
def base(world):
    hist, hook = world
    return {(n, D): _forecast(n, hist, hook, D) for n in MODELS for D in TARGET_DAYS}


@pytest.mark.parametrize("D", TARGET_DAYS, ids=str)
@pytest.mark.parametrize("name", list(MODELS))
def test_mutating_after_gate_changes_nothing(world, base, name, D):
    hist, hook = world
    h2, hk2 = _mutate_after_gate(hist, hook, D, seed=len(name))
    assert not np.allclose(h2.to_numpy(), hist.to_numpy())
    out = _forecast(name, h2, hk2, D)
    np.testing.assert_array_equal(base[(name, D)], out)


@pytest.mark.parametrize("D", TARGET_DAYS, ids=str)
@pytest.mark.parametrize("name", list(MODELS))
def test_power_d_minus_2_changes_forecast(world, base, name, D):
    """El CMg de D−2 se publica exactamente en la compuerta: debe usarse."""
    hist, hook = world
    d2 = D - timedelta(days=2)
    assert price_available_at(d2) == gate(D)
    h = hist.copy()
    sel = h.index.date == d2
    h[sel] = h[sel] * 1.8 + 150
    out = _forecast(name, h, hook, D)
    assert not np.array_equal(base[(name, D)], out)


@pytest.mark.parametrize("name", list(MODELS))
def test_power_assigned_run_changes_forecast(world, base, name):
    """La corrida 00z de D−1 (antes de la compuerta) alimenta D y D+1: alterarla cambia algo."""
    hist, hook = world
    D = TARGET_DAYS[1]
    f = hook.frame.copy()
    run = f["disponible_desde"] == pd.Timestamp(D - timedelta(days=1), tz="UTC")
    assert run.any() and (f.loc[run, "disponible_desde"] <= gate(D)).all()
    f.loc[run, "value"] = f.loc[run, "value"] * 1.5 + 0.2
    out = _forecast(name, hist, ExogenousForecast(hook.name, f), D)
    assert not np.array_equal(base[(name, D)], out)
