"""Tests del backtest walk-forward del Proyecto C (PLAN.md, C.5), con datos sintéticos."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from energia.bess import split
from energia.bess.backtest import ceiling_global, plan_day, run, synthetic_series
from energia.bess.battery import REFERENCE
from energia.bess.contracts import day_index
from energia.bess.strategies import LastAvailableDay, Oracle, SeasonalNaive, SimpleRule

B = REFERENCE


@pytest.fixture(scope="module")
def prices() -> pd.Series:
    return synthetic_series(date(2023, 1, 1), date(2024, 12, 31), seed=7)


# ---------------------------------------------------------------- mutante de fuga


FACTORIES = {
    "S2": LastAvailableDay,
    "S3": lambda: SeasonalNaive(k=4),
    "S1b": SimpleRule.monthly,
    "S1a": lambda: SimpleRule.frozen(date(2023, 1, 1), date(2023, 12, 31)),
}


@pytest.mark.parametrize("name", list(FACTORIES))
@pytest.mark.parametrize("offset", [-1, 0, 1, 5])
def test_leak_mutant_future_prices_do_not_change_plan(prices, name, offset):
    """Alterar cualquier precio de D−1 o posterior no cambia el plan de D."""
    d = date(2024, 5, 15)
    base = plan_day(FACTORIES[name](), prices, d, B, soc0=10.0)
    mutated = prices.copy()
    mutated.loc[day_index(d + timedelta(days=offset))] *= 7.0
    alt = plan_day(FACTORIES[name](), mutated, d, B, soc0=10.0)
    np.testing.assert_array_equal(base["charge"], alt["charge"])
    np.testing.assert_array_equal(base["discharge"], alt["discharge"])
    if base["forecast"] is not None:
        pd.testing.assert_series_equal(base["forecast"], alt["forecast"])


@pytest.mark.parametrize(("name", "n_days"), [("S2", 1), ("S3", 28)])
def test_leak_mutant_power_control_d_minus_2(prices, name, n_days):
    """Control de poder: alterar D−2 (en S3, su ventana entera hasta D−2) sí cambia el plan."""
    d = date(2024, 5, 15)
    base = plan_day(FACTORIES[name](), prices, d, B, soc0=0.0)
    mutated = prices.copy()
    for i in range(2, 2 + n_days):
        mutated.loc[day_index(d - timedelta(days=i))[2:5]] = 5_000.0  # madrugada carísima
    alt = plan_day(FACTORIES[name](), mutated, d, B, soc0=0.0)
    assert not base["forecast"].equals(alt["forecast"])
    assert not np.array_equal(base["discharge"], alt["discharge"])


def test_run_level_mutant(prices):
    """En la corrida completa, alterar el día m no cambia lo ejecutado hasta m + 1."""
    start, end, m = date(2024, 6, 1), date(2024, 6, 20), date(2024, 6, 10)
    a = run(LastAvailableDay(), prices, B, start, end)
    mutated = prices.copy()
    mutated.loc[day_index(m)] += 300.0
    b = run(LastAvailableDay(), mutated, B, start, end)
    upto = a.hourly.index < day_index(m + timedelta(days=2))[0]
    for col in ("charge_mw", "discharge_mw", "soc_mwh"):
        np.testing.assert_array_equal(a.hourly.loc[upto, col], b.hourly.loc[upto, col])
    after = a.hourly.index >= day_index(m + timedelta(days=2))[0]
    assert not np.array_equal(
        a.hourly.loc[after, "discharge_mw"], b.hourly.loc[after, "discharge_mw"]
    )


def test_forecaster_receives_truncated_history(prices):
    seen = {}

    class Spy(LastAvailableDay):
        def predict(self, d, history):
            seen[d] = history.index.max()
            return super().predict(d, history)

    run(Spy(name="spy"), prices, B, date(2024, 2, 1), date(2024, 2, 5))
    for d, last in seen.items():
        assert last == day_index(d - timedelta(days=2))[-1]


# ---------------------------------------------------------------- techo y física


@pytest.fixture(scope="module")
def results(prices):
    start, end = date(2024, 3, 1), date(2024, 4, 30)  # incluye el cambio de hora de abril
    out = {"S0": ceiling_global(prices, B, start, end)}
    for s in [Oracle(prices), *(f() for f in FACTORIES.values())]:
        out[s.name] = run(s, prices, B, start, end)
    return out


def test_ceiling_is_above_every_strategy(results):
    top = results["S0"].daily["margin_usd"].sum()
    for name, r in results.items():
        assert r.daily["margin_usd"].sum() <= top + 1e-6, name
    assert results["S0r"].daily["margin_usd"].sum() >= results["S2"].daily["margin_usd"].sum()


def test_soc_chains_with_execution_and_stays_in_bounds(results):
    for name, r in results.items():
        d = r.daily
        np.testing.assert_allclose(d["soc_start_mwh"].iloc[1:], d["soc_end_mwh"].iloc[:-1])
        assert d["soc_start_mwh"].iloc[0] == 0.0, name
        h = r.hourly
        assert h["soc_mwh"].between(-1e-9, B.soc_max_mwh + 1e-9).all(), name
        assert (h["charge_mw"] * h["discharge_mw"] < 1e-9).all(), name
        np.testing.assert_allclose(
            h.groupby(h.index.date)["margin_usd"].sum().to_numpy(),
            d["margin_usd"].to_numpy(),
            atol=1e-6,
        )


def test_daily_rows_follow_local_days(results):
    h = results["S2"].hourly
    sizes = h.groupby(h.index.date).size()
    assert sizes.loc[date(2024, 4, 6)] == 25  # fin del horario de verano 2024 en Chile


def test_metadata_for_audit(results):
    meta = results["S3(k=4)"].meta
    for key in ("strategy", "params", "battery", "start", "end", "modules_sha256", "git_sha"):
        assert key in meta
    assert "k=4" in meta["params"]
    assert len(meta["modules_sha256"]) == 64


def test_periodic_prices_s3_matches_rolling_ceiling():
    """Con precios perfectamente periódicos, S3 iguala al techo rodante 48/24."""
    idx = day_index(date(2024, 1, 1), 200)
    h = idx.hour.to_numpy()
    p = 70 + 35 * np.cos(2 * np.pi * (h - 21) / 24) - 55 * np.exp(-((h - 13) ** 2) / 8)
    s = pd.Series(p, index=idx)
    start, end = date(2024, 3, 20), date(2024, 4, 20)  # incluye el día de 25 h
    a = run(SeasonalNaive(k=2), s, B, start, end)
    b = run(Oracle(s), s, B, start, end)
    np.testing.assert_allclose(a.daily["margin_usd"], b.daily["margin_usd"], atol=1e-6)
    assert a.daily["margin_usd"].sum() > 0


# ---------------------------------------------------------------- guardas de split


def test_check_scored_day_blocks_2025_without_phrase(monkeypatch):
    monkeypatch.delenv("BESS_FINAL_TEST", raising=False)
    s = synthetic_series(date(2024, 12, 1), date(2025, 1, 31), seed=1)
    with pytest.raises(split.FinalTestLocked):
        run(LastAvailableDay(), s, B, date(2024, 12, 20), date(2025, 1, 5))
    with pytest.raises(split.FinalTestLocked):
        ceiling_global(s, B, date(2025, 1, 1), date(2025, 1, 10))
    run(LastAvailableDay(), s, B, date(2024, 12, 20), date(2024, 12, 31))  # 2024: permitido


def test_check_scored_day_called_for_each_settled_day(monkeypatch, prices):
    calls = []
    monkeypatch.setattr(split, "check_scored_day", lambda d: calls.append(d))
    run(LastAvailableDay(), prices, B, date(2024, 2, 1), date(2024, 2, 3))
    assert {date(2024, 2, 1), date(2024, 2, 2), date(2024, 2, 3)} <= set(calls)
