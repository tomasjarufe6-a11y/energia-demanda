"""Tests del optimizador del Proyecto C (PLAN.md, C.5.6)."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from energia.bess.battery import REFERENCE, Battery
from energia.bess.optimizer import (
    margin,
    rolling,
    solve_horizon,
    solve_numpy,
    synthetic_prices,
)

SOLVERS = [solve_horizon, solve_numpy]
TOL = 1e-6


def ideal(power=1.0, duration=1.0) -> Battery:
    return Battery(power_mw=power, duration_h=duration, rte=1.0, wear_usd_per_mwh=0.0)


# ---------------------------------------------------------------- Battery


def test_battery_properties():
    b = REFERENCE
    assert b.energy_mwh == 36.0
    assert b.eta_charge == pytest.approx(math.sqrt(0.85))
    assert b.eta_charge * b.eta_discharge == pytest.approx(0.85)
    assert (b.soc_min_mwh, b.soc_max_mwh) == (0.0, 36.0)
    assert b.scaled(2).energy_mwh == 72.0


@pytest.mark.parametrize(
    "kwargs",
    [
        {"power_mw": 0},
        {"duration_h": -1},
        {"rte": 0},
        {"rte": 1.01},
        {"wear_usd_per_mwh": -1},
        {"soc_min_frac": 0.5, "soc_max_frac": 0.5},
        {"soc_max_frac": 1.2},
        {"power_mw": float("nan")},
    ],
)
def test_battery_validation(kwargs):
    base = {"power_mw": 1, "duration_h": 4, "rte": 0.85, "wear_usd_per_mwh": 10}
    with pytest.raises(ValueError):
        Battery(**(base | kwargs))


# ---------------------------------------------------------------- casos básicos


@pytest.mark.parametrize("solve", SOLVERS)
@pytest.mark.parametrize("terminal", ["free", "equal_initial", 55.0])
def test_constant_price_does_not_operate(solve, terminal):
    soc0 = 0.0 if terminal == "free" else 18.0
    sched = solve(np.full(48, 55.0), REFERENCE, soc0=soc0, terminal=terminal)
    assert np.allclose(sched.charge, 0, atol=TOL)
    assert np.allclose(sched.discharge, 0, atol=TOL)
    assert sched.margin == pytest.approx(0, abs=TOL)


@pytest.mark.parametrize("solve", SOLVERS)
def test_analytic_two_prices(solve):
    # η = 1, κ = 0, 2 MW·h de energía y 1 MW: cargar a 10 las dos primeras horas y descargar
    # a 50 las dos últimas. Margen = 2·50 − 2·10 = 80; la solución es única.
    sched = solve([10, 10, 50, 50], ideal(power=1, duration=2), soc0=0)
    assert sched.objective == pytest.approx(80, rel=1e-9)
    assert np.allclose(sched.charge, [1, 1, 0, 0], atol=TOL)
    assert np.allclose(sched.discharge, [0, 0, 1, 1], atol=TOL)
    assert np.allclose(sched.soc, [1, 2, 1, 0], atol=TOL)


@pytest.mark.parametrize("solve", SOLVERS)
def test_analytic_order_matters(solve):
    # 1 MWh: lo mejor es cargar a 10 (hora 1) y descargar a 50 (hora 2) = 40. Cargar a 30
    # para vender a 50 daría solo 20, y no cabe una segunda carga antes de la hora 2.
    sched = solve([30, 10, 50, 20], ideal(), soc0=0)
    assert sched.objective == pytest.approx(40, rel=1e-9)
    assert np.allclose(sched.charge, [0, 1, 0, 0], atol=TOL)
    assert np.allclose(sched.discharge, [0, 0, 1, 0], atol=TOL)


@pytest.mark.parametrize("solve", SOLVERS)
def test_analytic_with_losses_and_wear(solve):
    # η_c = η_d = 0,9 y κ = 5, E = 1 MWh, P = 1/0,9 MW: cargar 1/0,9 MWh a 10 llena la
    # batería (0,9·1/0,9 = 1); descargarla entrega 0,9 MWh, vendidos a 100 − 5.
    b = Battery(power_mw=1 / 0.9, duration_h=0.9, rte=0.81, wear_usd_per_mwh=5)
    sched = solve([10, 100], b, soc0=0)
    assert sched.objective == pytest.approx(0.9 * 95 - 10 / 0.9, rel=1e-9)
    assert np.allclose(sched.charge, [1 / 0.9, 0], atol=TOL)
    assert np.allclose(sched.discharge, [0, 0.9], atol=TOL)


def test_terminal_options_ordering():
    p = synthetic_prices(1, seed=5)
    free = solve_numpy(p, REFERENCE, soc0=18.0, terminal="free")
    eq = solve_numpy(p, REFERENCE, soc0=18.0, terminal="equal_initial")
    assert eq.soc[-1] == pytest.approx(18.0, abs=TOL)
    assert free.objective >= eq.objective - TOL
    # Valorar la energía final muy alto obliga a terminar llena; a 0 es igual que "free".
    full = solve_numpy(p, REFERENCE, soc0=18.0, terminal=1e4)
    assert full.soc[-1] == pytest.approx(REFERENCE.soc_max_mwh, abs=TOL)
    assert solve_numpy(p, REFERENCE, soc0=18.0, terminal=0.0).objective == pytest.approx(
        free.objective, rel=1e-9
    )


def test_input_validation():
    with pytest.raises(ValueError):
        solve_numpy([1.0, np.nan], REFERENCE)
    with pytest.raises(ValueError):
        solve_numpy([1.0, 2.0], REFERENCE, soc0=40.0)
    with pytest.raises(ValueError):
        solve_numpy([1.0, 2.0], REFERENCE, terminal="end")


# ---------------------------------------------------------------- propiedades


def _random_cases(n, seed):
    rng = np.random.default_rng(seed)
    for _ in range(n):
        T = int(rng.integers(4, 49))
        b = Battery(
            power_mw=float(rng.uniform(0.5, 50)),
            duration_h=float(rng.uniform(1, 8)),
            rte=float(rng.uniform(0.7, 0.95)),
            wear_usd_per_mwh=float(rng.uniform(0.1, 50)),
            soc_min_frac=float(rng.uniform(0, 0.2)),
            soc_max_frac=float(rng.uniform(0.8, 1.0)),
        )
        p = rng.gamma(2.0, 40.0, T) * rng.integers(0, 2, T).clip(0.2)  # ≥ 0, con horas en ~0
        soc0 = float(rng.uniform(b.soc_min_mwh, b.soc_max_mwh))
        terminal = ["free", "equal_initial", float(rng.uniform(0, 100))][int(rng.integers(3))]
        yield p, b, soc0, terminal


@pytest.mark.parametrize("solve", SOLVERS)
def test_soc_within_bounds_and_physics(solve):
    for p, b, soc0, terminal in _random_cases(200, seed=20261215):
        s = solve(p, b, soc0=soc0, terminal=terminal)
        assert s.soc.min() >= b.soc_min_mwh - TOL
        assert s.soc.max() <= b.soc_max_mwh + TOL
        assert s.charge.max() <= b.power_mw + TOL and s.discharge.max() <= b.power_mw + TOL
        prev = np.concatenate([[soc0], s.soc[:-1]])
        balance = prev + b.eta_charge * s.charge - s.discharge / b.eta_discharge
        assert np.allclose(s.soc, balance, atol=1e-6)


@pytest.mark.parametrize("solve", SOLVERS)
def test_never_charges_and_discharges_at_once(solve):
    for p, b, soc0, terminal in _random_cases(200, seed=7):
        s = solve(p, b, soc0=soc0, terminal=terminal)
        assert np.minimum(s.charge, s.discharge).max() < 1e-6


def test_pyomo_and_linprog_agree():
    rng = np.random.default_rng(30)
    for _ in range(30):
        p = synthetic_prices(2, seed=int(rng.integers(1_000_000)))
        for terminal in ["free", "equal_initial", 40.0]:
            a = solve_horizon(p, REFERENCE, soc0=9.0, terminal=terminal)
            b = solve_numpy(p, REFERENCE, soc0=9.0, terminal=terminal)
            assert abs(a.objective - b.objective) <= 1e-6 * max(1.0, abs(b.objective))
            assert a.margin == pytest.approx(b.margin, rel=1e-6, abs=1e-6)


@pytest.mark.parametrize("solve", SOLVERS)
def test_margin_scales_linearly_with_power(solve):
    p = synthetic_prices(2, seed=11)
    unit = Battery(power_mw=1, duration_h=4, rte=0.85, wear_usd_per_mwh=10)
    base = solve(p, unit, soc0=1.0, terminal="free")
    for k in (9, 37.5, 200):
        big = solve(p, unit.scaled(k), soc0=1.0 * k, terminal="free")
        assert big.objective == pytest.approx(k * base.objective, rel=1e-8)
        assert big.margin == pytest.approx(k * base.margin, rel=1e-8)


def test_rolling_margin_scales_linearly_with_power():
    s = _series(synthetic_prices(10, seed=2))
    unit = REFERENCE.scaled(1 / 9)
    _, d1 = rolling(s, s, unit, soc0=0.0, solver="linprog")
    _, d9 = rolling(s, s, REFERENCE, soc0=0.0, solver="linprog")
    assert d9.margin_usd.sum() == pytest.approx(9 * d1.margin_usd.sum(), rel=1e-8)


# ---------------------------------------------------------------- horizonte rodante


def _series(p, start="2024-03-01"):
    idx = pd.date_range(start, periods=len(p), freq="h", tz="America/Santiago")
    return pd.Series(p, index=idx)


def test_rolling_chains_executed_soc():
    s = _series(synthetic_prices(7, seed=4))
    hourly, daily = rolling(s, s, REFERENCE, horizon_h=48, execute_h=24, soc0=5.0)
    assert len(daily) == 7 and daily.soc_start_mwh.iloc[0] == 5.0
    # El día k+1 parte del SoC ejecutado al cierre del día k ...
    assert np.allclose(daily.soc_start_mwh.iloc[1:], daily.soc_end_mwh.iloc[:-1])
    # ... que es el SoC horario de la última hora del día k.
    last = hourly.groupby(hourly.index.date)["soc_mwh"].last().to_numpy()
    assert np.allclose(daily.soc_end_mwh, last)
    # Y cada día coincide con resolver a mano su ventana de 48 h desde ese SoC.
    for k in range(7):
        manual = solve_numpy(
            s.to_numpy()[24 * k : 24 * k + 48], REFERENCE, soc0=daily.soc_start_mwh.iloc[k]
        )
        assert daily.plan_objective_usd.iloc[k] == pytest.approx(manual.objective, rel=1e-6)
    assert daily.horizon_h.tolist() == [48] * 6 + [24]
    # Física horaria encadenada sin saltos entre días.
    prev = np.concatenate([[5.0], hourly.soc_mwh.to_numpy()[:-1]])
    b = REFERENCE
    bal = prev + b.eta_charge * hourly.charge_mw - hourly.discharge_mw / b.eta_discharge
    assert np.allclose(hourly.soc_mwh, bal, atol=1e-6)
    assert daily.margin_usd.sum() == pytest.approx(hourly.margin_usd.sum())


def test_rolling_plan_uses_only_plan_prices():
    plan = _series(synthetic_prices(5, seed=8))
    settle_a = plan * 1.0
    settle_b = (plan + np.random.default_rng(1).normal(0, 30, len(plan))).clip(lower=0)
    ha, da = rolling(plan, settle_a, REFERENCE, soc0=0.0)
    hb, db = rolling(plan, settle_b, REFERENCE, soc0=0.0)
    cols = ["price_plan", "charge_mw", "discharge_mw", "soc_mwh", "margin_plan_usd"]
    pd.testing.assert_frame_equal(ha[cols], hb[cols])
    assert not np.allclose(da.margin_usd, db.margin_usd)
    expected = margin(settle_b, hb.charge_mw, hb.discharge_mw, REFERENCE)
    assert db.margin_usd.sum() == pytest.approx(expected)


def test_rolling_never_beats_full_horizon_optimum():
    # Lo ejecutado es factible en el LP de todo el período (SoC final libre), así que ninguna
    # estrategia rodante, con o sin información perfecta, puede superar su óptimo.
    real = _series(synthetic_prices(10, seed=12))
    noisy = (real + np.random.default_rng(3).normal(0, 25, len(real))).clip(lower=0)
    bound = solve_numpy(real.to_numpy(), REFERENCE, soc0=0.0).objective
    for plan in (real, noisy):
        _, daily = rolling(plan, real, REFERENCE, soc0=0.0, solver="linprog")
        assert daily.margin_usd.sum() <= bound + 1e-6
    _, ceiling = rolling(real, real, REFERENCE, soc0=0.0, solver="linprog")
    assert ceiling.margin_usd.sum() >= 0.95 * bound


def test_rolling_with_per_day_plan_frame():
    s = _series(synthetic_prices(4, seed=9))
    v = s.to_numpy()
    rows = [np.concatenate([v[24 * k : 24 * k + 48], np.full(48, np.nan)])[:48] for k in range(4)]
    frame = pd.DataFrame(rows, index=sorted(set(s.index.date)))
    h1, d1 = rolling(s, s, REFERENCE, soc0=0.0, solver="linprog")
    h2, d2 = rolling(frame, s, REFERENCE, soc0=0.0, solver="linprog")
    assert np.allclose(d1.margin_usd, d2.margin_usd, atol=1e-6)


def test_rolling_handles_dst_days():
    # El 2024-04-06 (fin del horario de verano en Chile) tiene 25 horas locales.
    idx = pd.date_range(
        "2024-04-06", "2024-04-09", freq="h", tz="America/Santiago", inclusive="left"
    )
    s = pd.Series(np.resize(synthetic_prices(1, seed=1), len(idx)), index=idx)
    hourly, daily = rolling(s, s, REFERENCE, soc0=0.0, solver="linprog")
    assert len(hourly) == len(s) == 73
    assert [d.isoformat() for d in daily.index] == ["2024-04-06", "2024-04-07", "2024-04-08"]
    assert hourly.groupby(hourly.index.date).size().tolist() == [25, 24, 24]
    assert daily.horizon_h.tolist() == [49, 48, 24]


@pytest.mark.slow
def test_rolling_full_year_both_solvers():
    s = _series(synthetic_prices(365, seed=13), start="2023-01-01")
    _, dp = rolling(s, s, REFERENCE, soc0=0.0, solver="pyomo")
    _, dl = rolling(s, s, REFERENCE, soc0=0.0, solver="linprog")
    assert dp.margin_usd.sum() == pytest.approx(dl.margin_usd.sum(), rel=1e-6)
