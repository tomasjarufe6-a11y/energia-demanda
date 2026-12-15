"""S4 (configuración elegida) y las selecciones por backtest de la validación que decide."""

from __future__ import annotations

from datetime import date

import numpy as np
import pytest

from energia.bess.battery import REFERENCE
from energia.bess.contracts import day_index, gate
from energia.bess.forecast.synthetic import synthetic_cmg, synthetic_hook
from energia.bess.s4 import (
    S4,
    S4_GRID,
    S4Config,
    check_decide_window,
    select_by_backtest,
    select_s3_k,
    select_s4,
    twin_backtest_regret,
)
from energia.bess.strategies import SeasonalNaive

START, END = date(2019, 1, 1), date(2020, 3, 31)
WIN = (date(2020, 1, 1), date(2020, 2, 29))  # "validación que decide" del ensayo
FAST = dict(lear_kwargs={"windows": (56,)}, lgbm_kwargs={"window_days": 120, "rounds": 20})


@pytest.fixture(scope="module")
def world():
    return synthetic_cmg(START, END, seed=4), synthetic_hook(START, END, seed=4)


def test_grid_is_three_models_by_hooks():
    assert len(S4_GRID) == 6
    assert {c.model for c in S4_GRID} == {"lear", "lgbm", "mean"}
    assert {c.hooks for c in S4_GRID} == {True, False}
    with pytest.raises(ValueError):
        S4Config("gam", False)
    with pytest.raises(ValueError, match="ganchos"):
        S4(S4Config("lear", True))


def test_s4_mean_is_average_of_components(world):
    hist, hook = world
    m = S4(S4Config("mean", True), (hook,), **FAST)
    assert m.name == "S4" and len(m.components) == 2
    m.fit(hist, gate(date(2020, 1, 10)))
    d = date(2020, 1, 12)
    P = m.predict_matrix(d, hist)
    comp = [c.predict_matrix(d, hist) for c in m.components]
    np.testing.assert_allclose(P, np.mean(comp, axis=0))
    assert m.predict(d, hist).index.equals(day_index(d, 2))
    assert all(c.hooks == (hook,) for c in m.components)
    no = S4(S4Config("lgbm", False), (hook,), **FAST)
    assert no.hooks == () and no.components[0].hooks == ()
    with pytest.raises(ValueError, match="posterior a la compuerta"):
        m.predict(date(2020, 1, 5), hist)


@pytest.mark.parametrize(
    ("start", "end"),
    [(date(2024, 3, 14), date(2024, 6, 1)), (date(2024, 3, 15), date(2025, 1, 1)),
     (date(2023, 6, 1), date(2023, 7, 1)), (date(2024, 5, 1), date(2024, 4, 1))],
)
def test_selection_rejects_days_outside_decide_window(world, start, end):
    hist, hook = world
    with pytest.raises(ValueError, match="validación que decide"):
        check_decide_window(start, end)
    with pytest.raises(ValueError, match="validación que decide"):
        select_s4(hist, REFERENCE, start, end, (hook,))
    with pytest.raises(ValueError, match="validación que decide"):
        select_s3_k(hist, REFERENCE, start, end)
    with pytest.raises(ValueError, match="validación que decide"):
        twin_backtest_regret(hist, REFERENCE, start, end)
    check_decide_window(date(2024, 3, 15), date(2024, 12, 31))  # el rango exacto pasa


def test_select_by_backtest_capture_and_regret_agree(world):
    hist, _ = world
    facs = {str(k): (lambda k=k: SeasonalNaive(k=k)) for k in (1, 4)}
    best, tab, margins = select_by_backtest(facs, hist, REFERENCE, *WIN, window=WIN)
    best_r, tab_r, _ = select_by_backtest(facs, hist, REFERENCE, *WIN, window=WIN,
                                          criterion="regret")
    assert best == best_r == tab["capture"].idxmax()
    s0 = margins["S0"]
    for k in facs:
        assert tab.loc[k, "capture"] == pytest.approx(margins[k].sum() / s0.sum())
        assert tab.loc[k, "regret_usd"] == pytest.approx((s0 - margins[k]).sum())
        assert tab.loc[k, "fits"] == 2  # inicio + 2020-02-01 (recalibración mensual)


def test_select_s4_picks_best_capture(world):
    hist, hook = world
    grid = (S4Config("lear", False), S4Config("lgbm", True))
    cfg, tab, margins = select_s4(hist, REFERENCE, *WIN, (hook,), grid=grid, window=WIN, **FAST)
    assert cfg.label == tab["capture"].idxmax()
    assert list(tab.index) == ["lear", "lgbm+hooks"]
    assert set(margins) == {"lear", "lgbm+hooks", "S0"}


def test_select_s3_k(world):
    hist, _ = world
    k, tab, _ = select_s3_k(hist, REFERENCE, *WIN, ks=(1, 4), window=WIN)
    assert str(k) == tab["capture"].idxmax()
