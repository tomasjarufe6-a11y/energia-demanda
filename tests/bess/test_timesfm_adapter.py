"""Adaptador de TimesFM (informe bess/10). Las pruebas de lógica usan un modelo falso; la del
modelo real se salta si `timesfm` no está instalado (el repo no depende de él)."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pytest

from energia.bess.contracts import day_index, gate
from energia.bess.forecast.synthetic import synthetic_cmg
from energia.bess.forecast.timesfm_adapter import TimesFMForecaster


class _Fake:
    """Devuelve 0, 1, 2, … en el horizonte y guarda lo que recibió."""

    def __init__(self) -> None:
        self.calls: list[tuple[int, np.ndarray]] = []

    def forecast(self, horizon, inputs):
        self.calls.append((horizon, inputs[0]))
        return np.arange(horizon, dtype=float)[None, :], None


@pytest.fixture(scope="module")
def hist():
    return synthetic_cmg(date(2019, 1, 1), date(2019, 12, 31), seed=3)


@pytest.mark.parametrize("d", [date(2019, 6, 12), date(2019, 4, 7), date(2019, 9, 8)])
def test_context_ends_at_d_minus_2_and_drops_d_minus_1(hist, d):
    fake = _Fake()
    m = TimesFMForecaster(context_hours=500, model=fake)
    m.fit(hist, gate(d))
    s = m.predict(d, hist)
    assert s.index.equals(day_index(d, 2))
    horizon, ctx = fake.calls[-1]
    skip = len(day_index(d - timedelta(days=1)))
    assert horizon == skip + len(day_index(d, 2))
    np.testing.assert_allclose(s.to_numpy(), np.arange(skip, horizon))
    last = day_index(d - timedelta(days=2))
    expected = hist.reindex(last).to_numpy()
    assert len(ctx) == 500
    np.testing.assert_allclose(ctx[-len(last):], expected)


def test_ignores_future_rows_and_checks_gate(hist):
    d = date(2019, 6, 12)
    fake = _Fake()
    m = TimesFMForecaster(context_hours=300, model=fake)
    with pytest.raises(RuntimeError):
        m.predict(d, hist)
    m.fit(hist, gate(d))
    m.predict(d, hist)
    trunc = hist[hist.index < day_index(d - timedelta(days=1))[0]]
    m.predict(d, trunc)
    np.testing.assert_allclose(fake.calls[0][1], fake.calls[1][1])  # el futuro no cambia nada
    m.fit(hist, gate(d + timedelta(days=3)))
    with pytest.raises(ValueError, match="posterior a la compuerta"):
        m.predict(d, hist)


def test_real_timesfm_if_installed(hist):
    pytest.importorskip("timesfm")
    d = date(2019, 11, 20)
    m = TimesFMForecaster(context_hours=1024)
    m.fit(hist, gate(d))
    s = m.predict(d, hist)
    assert s.index.equals(day_index(d, 2))
    assert np.isfinite(s.to_numpy()).all() and (s >= 0).all()
