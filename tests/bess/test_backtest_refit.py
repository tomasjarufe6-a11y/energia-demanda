"""Recalibración mensual del backtest (ficha C01, adenda): el día 1 de cada mes, con lo
disponible en la compuerta de ese día."""

from __future__ import annotations

from datetime import date, datetime, timedelta

import pandas as pd
import pytest

from energia.bess.backtest import run, synthetic_series
from energia.bess.battery import REFERENCE
from energia.bess.contracts import day_index, gate
from energia.bess.strategies import SeasonalNaive


class _SpyForecaster(SeasonalNaive):
    """S3 que anota, en cada ajuste, el `until` y la última hora de la historia recibida."""

    def __init__(self) -> None:
        super().__init__(k=2, name="spy")
        self.fits: list[tuple[datetime, pd.Timestamp]] = []

    def fit(self, history: pd.Series, until: datetime) -> None:
        self.fits.append((until, history.index.max()))


@pytest.fixture(scope="module")
def prices() -> pd.Series:
    return synthetic_series(date(2023, 1, 1), date(2024, 6, 30), seed=3)


def test_monthly_refit_sees_only_data_up_to_day1_minus_2(prices):
    spy = _SpyForecaster()
    start, end = date(2024, 1, 17), date(2024, 5, 10)
    res = run(spy, prices, REFERENCE, start, end, refit="monthly")
    fit_days = [start, date(2024, 2, 1), date(2024, 3, 1), date(2024, 4, 1), date(2024, 5, 1)]
    assert res.meta["fits"] == [d.isoformat() for d in fit_days]
    assert res.meta["refit"] == "monthly"
    assert len(spy.fits) == len(fit_days)
    for d, (until, last_ts) in zip(fit_days, spy.fits, strict=True):
        assert until == gate(d)
        # la última hora vista es del día d − 2 (nada de d − 1)
        assert last_ts < day_index(d - timedelta(days=1))[0]
        assert last_ts >= day_index(d - timedelta(days=2))[-1]


def test_refit_once_is_the_default(prices):
    spy = _SpyForecaster()
    res = run(spy, prices, REFERENCE, date(2024, 1, 17), date(2024, 3, 2))
    assert len(spy.fits) == 1 and res.meta["refit"] == "once"


def test_monthly_refit_leak_mutant_changes_nothing(prices):
    """Mutante: alterar precios desde el día 1 − 1 en adelante no cambia el ajuste de ese mes."""
    spy_a, spy_b = _SpyForecaster(), _SpyForecaster()
    run(spy_a, prices, REFERENCE, date(2024, 2, 20), date(2024, 3, 5), refit="monthly")
    bad = prices.copy()
    cut = day_index(date(2024, 2, 29))[0]
    bad[bad.index >= cut] += 1000.0
    run(spy_b, bad, REFERENCE, date(2024, 2, 20), date(2024, 3, 1), refit="monthly")
    assert spy_a.fits[1] == spy_b.fits[1]  # ajuste del 2024-03-01


def test_unknown_refit_mode_fails(prices):
    with pytest.raises(ValueError):
        run(_SpyForecaster(), prices, REFERENCE, date(2024, 2, 1), date(2024, 2, 2), refit="weekly")


def test_history_prices_feed_the_strategy_but_not_the_settlement(prices):
    noisy = prices * 1.5
    a = run(SeasonalNaive(k=2), prices, REFERENCE, date(2024, 3, 1), date(2024, 3, 10))
    b = run(SeasonalNaive(k=2), prices, REFERENCE, date(2024, 3, 1), date(2024, 3, 10),
            history_prices=noisy)
    pd.testing.assert_series_equal(a.hourly["price_settle"], b.hourly["price_settle"])
    assert (b.hourly["price_plan"] - 1.5 * a.hourly["price_plan"]).abs().max() < 1e-9
    assert b.meta["history_version"] == "provided"
