"""Tests de las estrategias del Proyecto C (PLAN.md, C.4), con datos sintéticos."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from energia.bess.backtest import synthetic_series
from energia.bess.battery import REFERENCE, Battery
from energia.bess.contracts import day_index, gate
from energia.bess.strategies import (
    LastAvailableDay,
    Oracle,
    RuleBlocks,
    SeasonalNaive,
    SimpleRule,
    available_at_gate,
    day_class,
    execute_rule,
    fit_rule_blocks,
    rule_block_lengths,
)


@pytest.fixture(scope="module")
def prices() -> pd.Series:
    return synthetic_series(date(2023, 1, 1), date(2024, 6, 30), seed=3)


def test_available_at_gate_cuts_at_end_of_d_minus_2(prices):
    d = date(2024, 3, 13)
    h = available_at_gate(prices, d)
    assert h.index.max() == day_index(d - timedelta(days=2))[-1]
    assert h.index.max() < pd.Timestamp(gate(d))


def test_s2_repeats_d_minus_2_for_both_days(prices):
    d = date(2024, 3, 13)  # miércoles
    fc = LastAvailableDay().predict(d, prices)
    assert fc.index.equals(day_index(d, 2))
    src = prices.reindex(day_index(d - timedelta(days=2))).to_numpy()
    np.testing.assert_allclose(fc.to_numpy()[:24], src)
    np.testing.assert_allclose(fc.to_numpy()[24:], src)


def test_s2_monday_copies_saturday(prices):
    monday = date(2024, 3, 11)
    assert monday.weekday() == 0
    fc = LastAvailableDay().predict(monday, prices)
    saturday = prices.reindex(day_index(date(2024, 3, 9))).to_numpy()
    np.testing.assert_allclose(fc.to_numpy()[:24], saturday)


@pytest.mark.parametrize("strategy", [LastAvailableDay(), SeasonalNaive(k=4)])
def test_forecasters_ignore_data_after_gate(prices, strategy):
    d = date(2024, 5, 20)
    full = strategy.predict(d, prices)
    cut = strategy.predict(d, available_at_gate(prices, d))
    pd.testing.assert_series_equal(full, cut)


def test_day_class():
    assert day_class(date(2024, 3, 13)) == "workday"
    assert day_class(date(2024, 3, 16)) == "saturday"
    assert day_class(date(2024, 3, 17)) == "sunday_holiday"
    assert day_class(date(2024, 5, 1)) == "sunday_holiday"  # Día del Trabajo (miércoles)


def test_s3_median_of_same_day_type():
    idx = day_index(date(2024, 1, 1), 120)
    h = idx.hour.to_numpy()
    cls = np.array([day_class(x) for x in idx.date])
    level = {"workday": 100.0, "saturday": 60.0, "sunday_holiday": 30.0}
    base = np.array([level[c] for c in cls]) + h
    rng = np.random.default_rng(0)
    noise = rng.normal(0, 1, len(idx))
    s = pd.Series(base + noise, index=idx)
    d = date(2024, 3, 16)  # sábado; D+1 domingo
    fc = SeasonalNaive(k=4).predict(d, s)
    # mediana exacta de los sábados de la ventana, hora a hora
    win = [date(2024, 3, 14) - timedelta(days=i) for i in range(28)]
    sats = [x for x in win if day_class(x) == "saturday"]
    exp = np.median(np.vstack([s.reindex(day_index(x)).to_numpy() for x in sats]), axis=0)
    np.testing.assert_allclose(fc.to_numpy()[:24], exp)
    assert abs(fc.to_numpy()[24:].mean() - (30 + 11.5)) < 1.0  # perfil de domingo


def test_oracle_returns_real_prices(prices):
    d = date(2024, 2, 10)
    fc = Oracle(prices).predict(d, prices.iloc[:0])
    pd.testing.assert_series_equal(fc, prices.reindex(day_index(d, 2)), check_names=False)


# ---------------------------------------------------------------- regla simple


def test_rule_block_lengths_reference():
    n_c, n_d = rule_block_lengths(REFERENCE)  # ⌈4/√0,85⌉ = ⌈4,34⌉ = 5
    assert (n_c, n_d) == (5, 4)


def test_fit_rule_blocks_known_profile():
    p = np.full(24, 50.0)
    p[10:15] = 5.0  # 5 h baratas
    p[19:23] = 120.0  # 4 h caras
    blk = fit_rule_blocks(p, REFERENCE)
    assert blk == RuleBlocks(10, 5, 19, 4)


def test_fit_rule_blocks_resolves_overlap():
    p = np.full(24, 50.0)
    p[8:12] = [0.0, 200.0, 200.0, 0.0]  # el mínimo y el máximo independientes se traslapan
    blk = fit_rule_blocks(p, REFERENCE)
    assert not (blk.charge_hours() & blk.discharge_hours())


def test_execute_rule_respects_soc_and_never_both():
    b = REFERENCE
    blk = RuleBlocks(10, 5, 19, 4)
    c, d = execute_rule(blk, np.arange(24), 0.0, b)
    soc = np.cumsum(b.eta_charge * c - d / b.eta_discharge)
    assert soc.min() >= -1e-9 and soc.max() <= b.soc_max_mwh + 1e-9
    assert np.all(c * d == 0)
    assert soc[14] == pytest.approx(b.soc_max_mwh)  # 5 h a 9 MW·0,922 > 36: se llena
    assert soc[-1] == pytest.approx(0.0)  # 4 h a 9 MW sacan 39 MWh > 36: se vacía
    assert c.max() <= b.power_mw and d.max() <= b.power_mw


def test_execute_rule_from_full_does_not_charge():
    b = Battery(power_mw=1, duration_h=2, rte=0.81, wear_usd_per_mwh=0)
    c, _ = execute_rule(RuleBlocks(0, 3, 10, 2), np.arange(24), b.soc_max_mwh, b)
    assert c.sum() == 0


def test_s1b_recalibrates_only_on_first_of_month(prices):
    rule = SimpleRule.monthly()
    b = REFERENCE
    blocks = {
        d: rule.blocks_for(d, available_at_gate(prices, d), b)
        for d in (date(2024, 3, 1), date(2024, 3, 17), date(2024, 3, 31))
    }
    assert len(set(blocks.values())) == 1
    # los datos posteriores al día 1 − 2 no cambian los bloques del mes
    mutated = prices.copy()
    last_ok = day_index(date(2024, 2, 28))  # D−2 del día 1: último día de la ventana
    late = day_index(date(2024, 3, 5))
    mutated.loc[late] = 10_000.0
    fresh = SimpleRule.monthly()
    assert (
        fresh.blocks_for(date(2024, 3, 20), available_at_gate(mutated, date(2024, 3, 20)), b)
        == blocks[date(2024, 3, 1)]
    )
    # control de poder: alterar el último día disponible (02-28) sí puede moverlos
    m2 = prices.copy()
    m2.loc[last_ok[:5]] = 1e6  # madrugada carísima en un día de la ventana
    fresh2 = SimpleRule.monthly()
    assert fresh2.blocks_for(date(2024, 3, 20), m2, b) != blocks[date(2024, 3, 1)]


def test_s1a_rejects_fit_after_gate(prices):
    rule = SimpleRule.frozen(date(2023, 1, 1), date(2024, 1, 31))
    with pytest.raises(ValueError, match="compuerta"):
        rule.fit(prices, gate(date(2024, 2, 1)))
    rule.fit(prices, gate(date(2024, 2, 2)))  # 01-31 = D−2: válido


def test_oracle_does_not_read_protected_next_day(monkeypatch):
    """Planear el 2024-12-31 con el Oracle no lee precios del 2025-01-01 (prueba final)."""
    from datetime import date as _date

    from energia.bess.contracts import day_index as _di
    from energia.bess.strategies import Oracle as _Oracle

    monkeypatch.delenv("BESS_FINAL_TEST", raising=False)
    idx = _di(_date(2024, 12, 31), 2)
    prices = pd.Series(np.arange(len(idx), dtype=float), index=idx)
    out = _Oracle(prices).predict(_date(2024, 12, 31), prices.iloc[:0])
    assert len(out) == len(_di(_date(2024, 12, 31)))
    assert max(out.index.date) == _date(2024, 12, 31)
