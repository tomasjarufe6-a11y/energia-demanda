"""Tabla de variables del pronóstico de precios: compuerta, cambios de hora y ganchos.

Datos sintéticos (nunca precios reales de 2025 en adelante)."""

from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from energia.bess.contracts import TZ, day_index, gate
from energia.bess.forecast.features import (
    KEY_COLUMNS,
    ExogenousForecast,
    GateViolation,
    build_features,
    daily_matrix,
    feature_matrix_for_training,
    last_available_price_day,
    predict_table,
    price_available_at,
    to_hourly,
)
from energia.bess.forecast.synthetic import synthetic_cmg, synthetic_hook

START, END = date(2019, 1, 1), date(2019, 12, 31)
DAYS = [
    date(2019, 3, 15),
    date(2019, 4, 6),  # sábado de 25 h (fin del horario de verano)
    date(2019, 4, 7),
    date(2019, 5, 21),  # feriado
    date(2019, 9, 8),  # domingo de 23 h
    date(2019, 9, 9),
]


@pytest.fixture(scope="module")
def history():
    return synthetic_cmg(START, END, seed=3)


@pytest.fixture(scope="module")
def hook():
    return synthetic_hook(START, END, seed=3)


@pytest.fixture(scope="module")
def table(history, hook):
    return build_features(DAYS, history, hooks=[hook], wide=True)


def test_dst_days_exist_in_synthetic_data(history):
    n = pd.Series(history.index.date).value_counts()
    assert n[date(2019, 4, 6)] == 25
    assert n[date(2019, 9, 8)] == 23


def test_every_cell_within_its_gate(table):
    assert (pd.DatetimeIndex(table.cutoff) == pd.DatetimeIndex(
        [gate(d) for d in table.X["issue_day"]])).all()
    assert set(table.avail.columns) == set(table.feature_names)
    assert not table.avail.isna().any().any(), "toda columna debe tener disponible_desde"
    for c in table.avail.columns:
        ok = table.avail[c] <= table.cutoff
        assert ok.all(), f"{c}: {int((~ok).sum())} filas después de la compuerta"
    table.assert_gate()


def test_d_minus_2_is_exactly_at_the_gate(table):
    """El CMg de D−2 se conoce completo a las 08:00 de D−1 = compuerta (margen 0)."""
    assert (table.avail["p_last"] == table.cutoff).all()
    assert (table.avail["pl2_h23"] == table.cutoff).all()
    assert (table.avail["wk_mean"] == table.cutoff).all()
    assert price_available_at(date(2019, 3, 13)) == gate(date(2019, 3, 15))
    assert last_available_price_day(gate(date(2019, 3, 15))) == date(2019, 3, 13)


def test_rows_keys_and_lags(table, history):
    X = table.X
    assert len(X) == len(DAYS) * 2 * 24
    assert list(X.columns[: len(KEY_COLUMNS)]) == KEY_COLUMNS
    dm = daily_matrix(history)
    D = date(2019, 3, 15)
    r0 = X[(X.issue_day == D) & (X.lead == 0) & (X.hour == 20)].iloc[0]
    r1 = X[(X.issue_day == D) & (X.lead == 1) & (X.hour == 20)].iloc[0]
    assert r0.target_day == D and r1.target_day == D + timedelta(days=1)
    assert r0.p_last == dm.values[dm.index_of(D - timedelta(days=2)), 20]
    assert r0.p_last2 == dm.values[dm.index_of(D - timedelta(days=3)), 20]
    assert r0.p_week == dm.values[dm.index_of(D - timedelta(days=7)), 20]
    # D+1 sale de la misma compuerta: el rezago semanal es D−6 y el último sigue siendo D−2
    assert r1.p_week == dm.values[dm.index_of(D - timedelta(days=6)), 20]
    assert r1.p_last == r0.p_last
    assert r0.dt_friday == 1.0 and r0.dow == 4  # viernes


def test_holiday_and_day_type(table):
    X = table.X
    r = X[(X.target_day == date(2019, 5, 21))].iloc[0]
    assert r.is_holiday == 1.0 and r.dt_holiday == 1.0


def test_lag_of_d_minus_1_would_be_caught(history):
    """Un rezago de D−1 (publicado 08:00 de D, después de la compuerta) viola la compuerta."""
    t = build_features([date(2019, 3, 15)], history)
    t.avail["p_last"] = pd.DatetimeIndex(
        [price_available_at(d - timedelta(days=1)) for d in t.X["issue_day"]]
    ).tz_convert("UTC")
    assert "p_last" in t.violations().index
    with pytest.raises(GateViolation, match="p_last"):
        t.assert_gate()


def test_hook_uses_last_run_before_gate(table, hook):
    """D usa la corrida 00z de D−1; D+1 usa la de D−1 también (la 00z de D es posterior)."""
    X = table.X
    f = hook.frame
    ts = pd.DatetimeIndex(f.ts_local_inicio)
    D = date(2019, 3, 15)
    for lead, lag in ((0, 1), (1, 2)):
        T = D + timedelta(days=lead)
        sel = (ts.date == T) & (ts.hour == 13)
        run = f[sel & (f.disponible_desde == pd.Timestamp(T - timedelta(days=lag), tz="UTC"))]
        r = X[(X.issue_day == D) & (X.lead == lead) & (X.hour == 13)].iloc[0]
        assert r.solar_fc == pytest.approx(run.value.iloc[0])
    assert (table.avail["solar_fc"] < table.cutoff).all()


def test_missing_hook_is_omitted_and_logged(history, hook):
    empty = ExogenousForecast("demand_b", hook.frame.iloc[:0].copy(), "pronóstico de B")
    t = build_features(DAYS[:2], history, hooks=[empty])
    assert "demand_b" not in t.X.columns
    assert any("demand_b" in s and "omite" in s for s in t.log)
    # cobertura parcial: tampoco se rellena (ni con observados ni con nada)
    late_only = ExogenousForecast(
        "solar_fc", hook.frame[hook.frame.disponible_desde > pd.Timestamp("2019-04-01", tz="UTC")]
    )
    t2 = build_features(DAYS[:2], history, hooks=[late_only])
    assert "solar_fc" not in t2.X.columns
    assert any("solar_fc" in s and "no se rellena" in s for s in t2.log)


def test_no_hooks_is_logged(history):
    t = build_features(DAYS[:1], history)
    assert any("sin ganchos" in s for s in t.log)


def test_hook_requires_disponible_desde(hook):
    with pytest.raises(ValueError, match="disponible_desde"):
        ExogenousForecast("x", hook.frame.drop(columns="disponible_desde"))


def test_features_ignore_everything_after_d_minus_2(history, hook):
    D = date(2019, 6, 12)
    base = build_features([D], history, hooks=[hook], wide=True)
    h = history.copy()
    late = h.index >= pd.Timestamp(D - timedelta(days=1), tz=TZ)
    h[late] = h[late] * 3 + 500
    f = hook.frame.copy()
    f.loc[f.disponible_desde > gate(D), "value"] += 99
    mut = build_features([D], h, hooks=[ExogenousForecast("solar_fc", f)], wide=True)
    pd.testing.assert_frame_equal(base.X, mut.X)


def test_training_table_respects_until(history):
    until = gate(date(2019, 6, 1))
    t = feature_matrix_for_training(history, until)
    assert (t.y_avail <= pd.Timestamp(until)).all()
    assert t.y.notna().all()
    assert t.X.target_day.max() == date(2019, 5, 30)
    assert (pd.DatetimeIndex(t.avail.max(axis=1)) <= pd.Timestamp(until)).all()
    h2 = history.copy()
    h2[h2.index >= pd.Timestamp(date(2019, 5, 31), tz=TZ)] = 1e6
    t2 = feature_matrix_for_training(h2, until)
    pd.testing.assert_frame_equal(t.X, t2.X)
    np.testing.assert_array_equal(t.y, t2.y)


def test_predict_table_and_to_hourly_handle_dst(history):
    for D in (date(2019, 4, 5), date(2019, 4, 6), date(2019, 9, 7)):
        t = predict_table(D, history)
        assert len(t.X) == 48
        pred = np.arange(48, dtype=float).reshape(2, 24)
        s = to_hourly(D, pred)
        assert s.index.equals(day_index(D, 2))
        assert s.notna().all()


def test_insufficient_history_raises(history):
    with pytest.raises(ValueError, match="historia insuficiente"):
        build_features([START + timedelta(days=5)], history)


def test_missing_recent_prices_fail_at_predict(history):
    """Si falta el CMg de D−2 no se rellena: el pronóstico falla con un mensaje claro."""
    D = date(2019, 7, 10)
    h = history[history.index < pd.Timestamp(D - timedelta(days=3), tz=TZ)]
    with pytest.raises(ValueError, match="faltan datos"):
        predict_table(D, h)
