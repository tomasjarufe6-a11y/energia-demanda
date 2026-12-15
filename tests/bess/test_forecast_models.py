"""LEAR y LightGBM: contrato `PriceForecaster`, cambios de hora, determinismo y robustez.

Datos sintéticos."""

from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from energia.bess.contracts import PriceForecaster, day_index, gate
from energia.bess.forecast.features import ExogenousForecast, daily_matrix
from energia.bess.forecast.gbm import LGBMForecaster
from energia.bess.forecast.lear import AsinhScaler, LEARForecaster
from energia.bess.forecast.synthetic import synthetic_cmg, synthetic_hook

START, END = date(2019, 1, 1), date(2020, 3, 31)
FIT_AT = date(2020, 1, 1)


@pytest.fixture(scope="module")
def world():
    return synthetic_cmg(START, END, seed=2), synthetic_hook(START, END, seed=2)


@pytest.fixture(scope="module")
def lear(world):
    hist, hook = world
    m = LEARForecaster(windows=(56, 84, 364), hooks=(hook,))
    m.fit(hist, gate(FIT_AT))
    return m


@pytest.fixture(scope="module")
def lgbm(world):
    hist, hook = world
    m = LGBMForecaster(window_days=364, rounds=200, hooks=(hook,))
    m.fit(hist, gate(FIT_AT))
    return m


def _mae_vs_naive(model, hist, days):
    dm = daily_matrix(hist)
    err, naive = [], []
    for d in days:
        P = model.predict_matrix(d, hist)[0]
        y = dm.values[dm.index_of(d)]
        err.append(np.abs(P - y).mean())
        naive.append(np.abs(dm.values[dm.index_of(d - timedelta(days=7))] - y).mean())
    return float(np.mean(err)), float(np.mean(naive))


@pytest.mark.parametrize("name", ["lear", "lgbm"])
def test_contract_and_dst(world, request, name):
    hist, _ = world
    model = request.getfixturevalue(name)
    # `PriceForecaster` no es runtime_checkable: se comprueba su forma a mano
    assert {"fit", "predict"} <= set(PriceForecaster.__dict__)
    assert callable(model.fit) and callable(model.predict) and isinstance(model.name, str)
    for d in (FIT_AT, date(2020, 1, 4), date(2020, 3, 14)):
        s = model.predict(d, hist)
        assert s.index.equals(day_index(d, 2))
        assert np.isfinite(s.to_numpy()).all()


@pytest.mark.parametrize(("name", "ratio"), [("lear", 0.9), ("lgbm", 1.0)])
def test_beats_weekly_naive_on_synthetic(world, request, name, ratio):
    hist, _ = world
    days = [FIT_AT + timedelta(days=i) for i in range(0, 60, 2)]
    mae, naive = _mae_vs_naive(request.getfixturevalue(name), hist, days)
    assert mae < ratio * naive, (mae, naive)


@pytest.mark.parametrize("cls", [LEARForecaster, LGBMForecaster])
def test_predict_refuses_fit_after_gate_and_unfitted(world, cls):
    hist, _ = world
    m = cls()
    with pytest.raises(RuntimeError, match="no está ajustado"):
        m.predict(FIT_AT, hist)


def test_predict_refuses_model_fitted_after_gate(world, lgbm):
    hist, _ = world
    with pytest.raises(ValueError, match="posterior a la compuerta"):
        lgbm.predict(FIT_AT - timedelta(days=1), hist)


def test_lgbm_is_deterministic(world, lgbm):
    hist, hook = world
    again = LGBMForecaster(window_days=364, rounds=200, hooks=(hook,))
    again.fit(hist, gate(FIT_AT))
    np.testing.assert_array_equal(
        again.predict_matrix(FIT_AT, hist), lgbm.predict_matrix(FIT_AT, hist)
    )


def test_lear_windows_and_log(world, lear):
    assert [w.window for w in lear.models_] == [56, 84, 364]
    assert all(len(w.hour_models) == 48 for w in lear.models_)
    short = LEARForecaster(windows=(56, 2000))
    hist, _ = world
    short.fit(hist, gate(date(2019, 4, 1)))
    assert any("recortada" in s for s in short.log_)


def test_lear_is_finite_with_out_of_range_inputs(world, lear):
    """sinh amplifica de forma exponencial: z se recorta al rango de la ventana."""
    hist, hook = world
    f = hook.frame.copy()
    f["value"] = f["value"] + 50.0
    m = LEARForecaster(windows=(56, 84), hooks=(hook,))
    m.fit(hist, gate(FIT_AT))
    m.hooks = (ExogenousForecast(hook.name, f),)
    out = m.predict(FIT_AT, hist)
    assert np.isfinite(out.to_numpy()).all()
    assert out.abs().max() < 10 * hist.abs().max()


def test_asinh_scaler_roundtrip():
    p = np.r_[np.zeros(30), np.linspace(1, 200, 70)]
    sc = AsinhScaler.fit(p)
    np.testing.assert_allclose(sc.inverse(sc.transform(p)), p, atol=1e-9)
    const = AsinhScaler.fit(np.full(10, 5.0))
    assert np.isfinite(const.scale) and const.scale > 0


def test_models_drop_hooks_consistently(world):
    """Si el gancho existe al ajustar y falta al pronosticar, se falla (no se rellena)."""
    hist, hook = world
    m = LGBMForecaster(window_days=120, rounds=20, hooks=(hook,))
    m.fit(hist, gate(FIT_AT))
    m.hooks = (ExogenousForecast(hook.name, hook.frame.iloc[:0]),)
    with pytest.raises(ValueError, match="faltan columnas"):
        m.predict(FIT_AT, hist)
    lr = LEARForecaster(windows=(56,), hooks=(hook,))
    lr.fit(hist, gate(FIT_AT))
    lr.hooks = m.hooks
    with pytest.raises(ValueError, match="faltan columnas"):
        lr.predict(FIT_AT, hist)
    assert isinstance(hist, pd.Series)
