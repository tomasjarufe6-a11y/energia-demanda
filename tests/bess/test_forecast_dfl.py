"""S4g y S5 (gemelas DFL): LP por lotes, SPO+, gradientes y ventaja de S5 cuando importa el orden.

Datos sintéticos."""

from dataclasses import replace
from datetime import date, timedelta

import numpy as np
import pytest

from energia.bess.battery import REFERENCE, Battery
from energia.bess.contracts import day_index, gate
from energia.bess.forecast.dfl import (
    BatchLP,
    DFLConfig,
    DFLForecaster,
    _Params,
    _Samples,
    loss_and_grad,
    make_twins,
    profit,
    regret,
    select_twin,
    spo_plus,
    twin_search_configs,
)
from energia.bess.forecast.features import daily_matrix
from energia.bess.forecast.synthetic import order_world
from energia.bess.optimizer import solve_numpy, synthetic_prices

SMALL = Battery(power_mw=1.0, duration_h=2.0, rte=0.81, wear_usd_per_mwh=1.0)


# ---------------------------------------------------------------- LP por lotes


def test_batch_lp_matches_solve_numpy():
    P = synthetic_prices(12, seed=4).reshape(12, 24)
    lp = BatchLP(REFERENCE)
    c, d, prof = lp.solve(P)
    for i in range(12):
        ref = solve_numpy(P[i], REFERENCE, soc0=0.0, terminal="free")
        assert prof[i] == pytest.approx(ref.objective, rel=1e-7, abs=1e-6)
        assert profit(P[i], c[i], d[i], REFERENCE) == pytest.approx(prof[i])
    # el modelo en caché (arranque en caliente) da lo mismo con otros precios
    c2, d2, prof2 = lp.solve(P[::-1])
    np.testing.assert_allclose(prof2, prof[::-1], rtol=1e-7, atol=1e-6)


def test_spo_plus_is_zero_at_truth_and_nonnegative():
    rng = np.random.default_rng(0)
    lp = BatchLP(REFERENCE)
    P = synthetic_prices(20, seed=1).reshape(20, 24)
    loss0, _ = spo_plus(P, P, lp)
    np.testing.assert_allclose(loss0, 0.0, atol=1e-6)
    P_hat = P + rng.normal(0, 30, P.shape)
    loss, _ = spo_plus(P_hat, P, lp)
    reg = regret(P_hat, P, lp)
    assert (loss >= -1e-6).all() and (reg >= -1e-6).all()
    # SPO+ es una cota superior convexa del regret (Elmachtoub y Grigas, Prop. 3)
    assert (loss >= reg - 1e-6).all()


def test_spo_plus_gradient_matches_finite_differences():
    """Caso chico (4 h, batería de 1 MW / 2 MWh): el subgradiente 2·[(d̃−c̃) − (d*−c*)]
    coincide con diferencias centrales (la pérdida es lineal por tramos)."""
    rng = np.random.default_rng(11)
    lp = BatchLP(SMALL, horizon=4, soc0=0.0)
    for _ in range(5):
        p = rng.uniform(20, 80, (1, 4))
        p_hat = rng.uniform(20, 80, (1, 4))
        _, g = spo_plus(p_hat, p, lp)
        eps = 1e-3
        fd = np.zeros(4)
        for j in range(4):
            e = np.zeros((1, 4))
            e[0, j] = eps
            lp_, _ = spo_plus(p_hat + e, p, lp)
            lm_, _ = spo_plus(p_hat - e, p, lp)
            fd[j] = (lp_[0] - lm_[0]) / (2 * eps)
        np.testing.assert_allclose(g[0], fd, atol=1e-4)
        assert np.abs(g).sum() > 0  # el caso no es trivial


def test_total_loss_gradient_matches_finite_differences():
    """MSE + λ·SPO+ + L2 respecto de los pesos del modelo lineal por hora."""
    rng = np.random.default_rng(5)
    n, f = 4, 2
    S = _Samples(
        X=rng.normal(size=(n, 24, f)),
        k=np.array([0, 1, 0, 1]),
        Y=synthetic_prices(n, seed=2).reshape(n, 24),
        target=np.arange(n),
    )
    lp = BatchLP(REFERENCE)
    S.true_sol = lp.solve(S.Y)
    params = _Params(rng.normal(0, 0.3, (2, 24, f)), rng.normal(0, 0.3, (2, 24)))
    mu, s, lam, l2 = 70.0, 25.0, 2.0, 0.01
    _, g, parts = loss_and_grad(params, S, mu, s, lam, l2, lp)
    assert parts["spo"] > 0
    eps = 1e-4
    checks = [("W", (0, 3, 0)), ("W", (1, 19, 1)), ("W", (0, 21, 1)), ("b", (1, 12)),
              ("b", (0, 20))]
    for name, ix in checks:
        def f_at(delta, name=name, ix=ix):
            q = _Params(params.W.copy(), params.b.copy())
            getattr(q, name)[ix] += delta
            return loss_and_grad(q, S, mu, s, lam, l2, lp)[0]

        fd = (f_at(eps) - f_at(-eps)) / (2 * eps)
        assert getattr(g, name)[ix] == pytest.approx(fd, rel=1e-3, abs=1e-6), (name, ix)


# ---------------------------------------------------------------- S5 contra S4g


@pytest.fixture(scope="module")
def world():
    return order_world(date(2019, 1, 1), date(2020, 5, 31), seed=0)


def _true_matrix(history, days):
    dm = daily_matrix(history)
    return np.stack([dm.values[dm.index_of(d)] for d in days])


@pytest.fixture(scope="module")
def twins_fitted(world):
    hist, hook = world
    cfg = DFLConfig(columns=("zfc",), epochs=60, lr=0.05, l2=1e-4, stop_days=60, seeds=(0,))
    s4g, s5 = make_twins(5.0, cfg, hooks=(hook,))
    until = gate(date(2020, 1, 1))
    s4g.fit(hist, until)
    s5.fit(hist, until)
    return s4g, s5


def test_s5_beats_s4g_when_order_matters(world, twins_fitted):
    hist, _ = world
    s4g, s5 = twins_fitted
    days = [date(2020, 1, 1) + timedelta(days=i) for i in range(120)]
    Y = _true_matrix(hist, days)
    lp = BatchLP(REFERENCE)
    P4 = np.stack([s4g.predict_matrix(d, hist)[0] for d in days])
    P5 = np.stack([s5.predict_matrix(d, hist)[0] for d in days])
    r4, r5 = regret(P4, Y, lp).mean(), regret(P5, Y, lp).mean()
    mae4, mae5 = np.abs(P4 - Y).mean(), np.abs(P5 - Y).mean()
    # HC6 exige regret(S5)/regret(S4g) ≤ 0,90; aquí la ventaja es grande y sale a costa del MAE
    assert r5 / r4 <= 0.6, (r4, r5)
    assert mae5 > mae4
    assert s4g.lam == 0 and s5.lam == 5.0
    assert (s4g.config, s4g.columns_) == (s5.config, s5.columns_)


def test_twins_are_deterministic(world, twins_fitted):
    hist, hook = world
    _, s5 = twins_fitted
    again = DFLForecaster(5.0, s5.config, hooks=(hook,))
    again.fit(hist, gate(date(2020, 1, 1)))
    d = date(2020, 2, 3)
    np.testing.assert_array_equal(again.predict_matrix(d, hist), s5.predict_matrix(d, hist))


def test_five_seeds_are_averaged_and_dispersion_is_published(world):
    hist, hook = world
    cfg = DFLConfig(columns=("zfc",), epochs=8, lr=0.05, stop_days=30, eval_every=2)
    m = DFLForecaster(0.0, cfg, hooks=(hook,))
    assert m.config.seeds == (0, 1, 2, 3, 4)
    m.fit(hist, gate(date(2019, 9, 1)))
    d = date(2019, 9, 10)
    mem = m.predict_members(d, hist)
    assert mem.shape == (5, 2, 24)
    assert mem.std(axis=0).max() > 0  # las semillas difieren
    np.testing.assert_allclose(m.predict_matrix(d, hist), mem.mean(axis=0))
    s = m.predict(d, hist)
    assert s.index.equals(day_index(d, 2))
    assert len(m.logs_) == 5 and all(lg.history for lg in m.logs_)


def test_twin_search_has_equal_budget_and_shared_draws():
    g, s = twin_search_configs(DFLConfig(), budget=6, seed=3)
    assert len(g) == len(s) == 6
    assert all(lam == 0 for lam, _ in g) and all(lam > 0 for lam, _ in s)
    assert [c for _, c in g] == [c for _, c in s]
    with pytest.raises(ValueError):
        make_twins(0.0)


def test_select_twin_uses_regret_on_stop_period(world):
    hist, hook = world
    base = DFLConfig(
        columns=("zfc",), epochs=6, eval_every=2, seeds=(0,),
        stop_period=(date(2019, 8, 1), date(2019, 9, 15)),
    )
    _, cands = twin_search_configs(base, budget=2, seed=0)
    best, tab = select_twin(cands, hist, gate(date(2019, 9, 17)), hooks=(hook,))
    assert len(tab) == 2 and tab["regret"].notna().all()
    assert best.stop_regret_ == pytest.approx(tab["regret"].min())
    assert best.n_stop_ > 0


def test_predict_refuses_model_fitted_after_gate(world):
    hist, hook = world
    m = DFLForecaster(0.0, replace(DFLConfig(columns=("zfc",), epochs=2), seeds=(0,)), (hook,))
    m.fit(hist, gate(date(2019, 9, 1)))
    with pytest.raises(ValueError, match="posterior a la compuerta"):
        m.predict(date(2019, 8, 20), hist)
