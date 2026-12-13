"""Compuerta: toda celda de la matriz de variables usa solo información con
`disponible_desde` ≤ compuerta(D) (08:00 de D−1). Datos sintéticos; lo real se salta si falta."""

from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from energia.data.synthetic import synthetic_world
from energia.data.target import GEN_BRUTA_PATH, load_target, publication_time
from energia.features.build import (
    ALWAYS,
    KEY_COLUMNS,
    GateViolation,
    build_features,
)
from energia.features.calendar import COLUMN_AVAILABILITY
from energia.timeutil import TZ_LOCAL, gate

DAYS = [
    date(2024, 3, 15),   # primer día de validación
    date(2024, 4, 6),    # sábado de 25 h
    date(2024, 4, 7),
    date(2024, 5, 1),    # feriado
    date(2024, 5, 21),   # feriado
    date(2024, 6, 3),
]


@pytest.fixture(scope="module")
def world():
    return synthetic_world(date(2023, 10, 1), date(2024, 6, 10), seed=1)


@pytest.fixture(scope="module")
def fm(world):
    return build_features(DAYS, world)


def test_every_cell_within_its_gate(fm):
    expected_cut = fm.X["date_local"].map(gate)
    assert (pd.DatetimeIndex(fm.cutoff) == pd.DatetimeIndex(expected_cut)).all()
    assert set(fm.avail.columns) == set(fm.X.columns) - set(KEY_COLUMNS)
    assert not fm.avail.isna().any().any(), "toda columna debe tener disponible_desde"
    for c in fm.avail.columns:
        ok = fm.avail[c] <= fm.cutoff
        assert ok.all(), f"{c}: {int((~ok).sum())} filas después de la compuerta"


def test_rows_per_day_follow_local_calendar(fm):
    n = fm.X.groupby("date_local").size()
    assert n[date(2024, 4, 6)] == 25
    assert (n.drop(date(2024, 4, 6)) == 24).all()
    assert fm.X["ts_utc"].is_unique


def test_lag2_is_exactly_at_the_gate(fm):
    """D10: el día D−2 se publica a las 08:00 de D−1 = compuerta (margen 0, inclusive)."""
    assert (fm.avail["y_lag2d"] == fm.cutoff).all()
    assert (fm.avail["y_level7d"] == fm.cutoff).all()
    assert fm.X["y_lag2d"].notna().all()


def test_lag_24h_is_caught(world):
    with pytest.raises(GateViolation, match="y_lag1d"):
        build_features(DAYS, world, lag_days=(1, 2, 7, 14))
    loose = build_features(DAYS, world, lag_days=(1, 2, 7, 14), strict=False)
    assert "y_lag1d" in loose.violations().index
    # cada fila del rezago de 24 h viola: la demanda de D−1 se conoce a las 08:00 de D
    assert loose.violations()["y_lag1d"] == len(loose.X)


def test_weather_cells_come_from_run_before_gate(fm):
    run = pd.DatetimeIndex(fm.meta["weather_run_utc"])
    assert (fm.meta["weather_source"] == "singlerun").all()
    assert (run < pd.DatetimeIndex(fm.cutoff)).all()
    assigned = pd.DatetimeIndex(
        [pd.Timestamp(d - timedelta(days=1)) for d in fm.X["date_local"]]).tz_localize("UTC")
    assert (run == assigned).all()


def test_calendar_columns_are_documented(fm):
    cal_cols = [c for c in fm.avail.columns if c in COLUMN_AVAILABILITY]
    assert len(cal_cols) > 20
    for c in cal_cols:
        if c.startswith("peak"):
            assert (fm.avail[c] == fm.cutoff).all()
        else:
            assert (fm.avail[c] == ALWAYS).all()


def test_scalar_as_of_bounds_history(world):
    D = date(2024, 5, 10)
    g = gate(D)
    days = [date(2024, 1, 1) + timedelta(days=k) for k in range((D - date(2024, 1, 1)).days - 1)]
    h = build_features(days, world, as_of=g, allow_observed_weather=True)
    assert (h.avail.le(g)).all().all()
    assert h.X["date_local"].max() == D - timedelta(days=2)


def test_cut_drops_everything_after_gate(world):
    g = gate(date(2024, 4, 20))
    cut = world.cut(g)
    assert cut.max_available() <= g
    assert len(cut.target) < len(world.target)
    late_runs = world.weather[world.weather["disponible_desde"] > g]
    assert len(late_runs) and not cut.weather["run_utc"].isin(late_runs["run_utc"]).any()


def test_target_availability_rule_d10(world):
    t = world.target
    local = t["ts_utc"].dt.tz_convert(TZ_LOCAL)
    d = local.dt.date
    expected = pd.DatetimeIndex([publication_time(x) for x in d])
    assert (pd.DatetimeIndex(t["disponible_desde"]) == expected).all()
    # la segunda 23:00 del sábado de 25 h (03:00 UTC del domingo) sigue siendo del sábado
    row = t[t["ts_utc"] == pd.Timestamp("2024-04-07 03:00", tz="UTC")]
    assert row["disponible_desde"].iloc[0] == pd.Timestamp("2024-04-07 08:00", tz=TZ_LOCAL)
    # en la compuerta de D está todo D−2 y nada de D−1
    D = date(2024, 4, 20)
    known = d[t["disponible_desde"] <= gate(D)]
    assert known.max() == D - timedelta(days=2)


@pytest.mark.skipif(not GEN_BRUTA_PATH.exists(), reason="sin data/interim de demanda")
def test_real_target_contract():
    t = load_target("gen_bruta")
    assert list(t.columns) == ["ts_utc", "y", "disponible_desde"]
    assert t["ts_utc"].is_unique and t["ts_utc"].is_monotonic_increasing
    assert str(t["ts_utc"].dt.tz) == "UTC"
    d = t["ts_utc"].dt.tz_convert(TZ_LOCAL).dt.date
    sample = t.index[:: max(1, len(t) // 500)]
    for i in sample:
        assert t.at[i, "disponible_desde"] == publication_time(d[i])
    assert np.isfinite(t["y"]).all()
