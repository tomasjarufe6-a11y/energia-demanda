"""Backtest walk-forward: guardas de la prueba final, clima archivado, días de 23/25 h,
calendario de reentreno, `update` en línea, SHA reproducible y CLI sin datos."""

from dataclasses import replace
from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from energia import backtest as bt
from energia.backtest import (
    DataNotReady,
    History,
    Model,
    check_data,
    predictions_sha256,
    run_backtest,
)
from energia.data import target as target_mod
from energia.data.sources import Sources
from energia.data.synthetic import synthetic_world
from energia.data.target import load_target
from energia.data.weather import ObservedWeatherForbidden
from energia.features.build import build_features
from energia.models.baselines import REGISTRY, LightGBMMinimal, NaiveWeekly, TaoVanilla
from energia.split import FINAL_TEST_PHRASE, REHEARSAL_PHRASE, FinalTestLocked
from energia.timeutil import TZ_LOCAL, gate


@pytest.fixture(autouse=True)
def closed_gates(monkeypatch):
    monkeypatch.delenv("ENERGIA_FINAL_TEST", raising=False)
    monkeypatch.delenv("ENERGIA_REHEARSAL", raising=False)


@pytest.fixture(scope="module")
def world():
    return synthetic_world(date(2024, 1, 1), date(2024, 4, 30), seed=3)


class Spy(Model):
    name = "spy"
    requires_fit = True

    def __init__(self):
        self.fits: list[tuple[date, pd.Timestamp, pd.Timestamp]] = []
        self.updates: list[tuple[date, pd.DataFrame]] = []
        self.predicted: list[date] = []

    def fit(self, history: History) -> None:
        self.fits.append((history.target_day, history.as_of, history.sources.max_available()))

    def update(self, day, observed):
        self.updates.append((day, observed))

    def predict(self, day, features):
        self.predicted.append(day)
        return features.X["y_lag7d"].to_numpy(dtype=float)


# --------------------------------------------------------------------------- guardas
@pytest.mark.parametrize("day", [date(2025, 12, 5), date(2026, 6, 1), date(2025, 10, 15),
                                 date(2025, 5, 1)], ids=str)
def test_guard_blocks_protected_days_before_any_work(world, day):
    spy = Spy()
    with pytest.raises(FinalTestLocked):
        run_backtest(spy, world, date(2025, 3, 30), day)
    assert spy.fits == [] and spy.predicted == []


def test_guard_opens_rehearsal_only_with_phrase(monkeypatch):
    monkeypatch.setenv("ENERGIA_REHEARSAL", "otra frase")
    with pytest.raises(FinalTestLocked):
        run_backtest(NaiveWeekly(), synthetic_world(date(2025, 3, 1), date(2025, 3, 31)),
                     date(2025, 4, 2), date(2025, 4, 2))
    monkeypatch.setenv("ENERGIA_REHEARSAL", REHEARSAL_PHRASE)
    w = synthetic_world(date(2025, 3, 1), date(2025, 4, 10))
    res = run_backtest(NaiveWeekly(), w, date(2025, 4, 2), date(2025, 4, 3))
    assert len(res.predictions) == 48
    with pytest.raises(FinalTestLocked):  # el embargo nunca se puntúa
        run_backtest(NaiveWeekly(), w, date(2025, 10, 2), date(2025, 10, 2))


def test_load_target_respects_dev_limit(monkeypatch):
    t = load_target("synthetic", start=date(2025, 3, 1), end=date(2025, 4, 15))
    assert t["ts_utc"].dt.tz_convert(TZ_LOCAL).dt.date.max() == date(2025, 3, 31)
    monkeypatch.setenv("ENERGIA_FINAL_TEST", FINAL_TEST_PHRASE)
    t = load_target("synthetic", start=date(2025, 3, 1), end=date(2025, 4, 15))
    assert t["ts_utc"].dt.tz_convert(TZ_LOCAL).dt.date.max() == date(2025, 4, 15)


# --------------------------------------------------------------------------- clima
def test_backtest_uses_only_assigned_run_never_era5(world):
    res = run_backtest(LightGBMMinimal(rounds=30), world, date(2024, 4, 1), date(2024, 4, 9),
                       refit="never", train_weather="era5")
    p = res.predictions
    assert (p["weather_source"] == "singlerun").all()
    run = pd.DatetimeIndex(p["weather_run_utc"])
    gates = pd.DatetimeIndex(p["gate_utc"])
    assert (run < gates).all()
    expected = pd.DatetimeIndex([pd.Timestamp(d - timedelta(days=1)) for d in p["date_local"]]
                                ).tz_localize("UTC")
    assert (run == expected).all()
    assert (pd.DatetimeIndex(p["max_avail_utc"]) <= gates).all()


def test_forecast_day_never_falls_back_to_era5(world):
    """Sin corrida asignada, el clima del día objetivo queda vacío: no se rellena con ERA5."""
    D = date(2024, 4, 17)
    run = pd.Timestamp(D - timedelta(days=1)).tz_localize("UTC")
    w = world.weather[world.weather["run_utc"] != run]
    s = replace(world, weather=w, _validated=False)
    fm = build_features([D], s)
    assert (fm.meta["weather_source"] == "none").all()
    assert fm.X["temp_nat"].isna().all()
    assert len(s.weather_train) and fm.X["y_lag2d"].notna().all()


def test_era5_cannot_be_forecast_weather(world):
    with pytest.raises(ObservedWeatherForbidden):
        Sources(target=world.target, weather=world.weather_train)


def test_features_match_the_00z_run_values(world):
    D = date(2024, 4, 17)
    fm = build_features([D], world)
    run = pd.Timestamp(D - timedelta(days=1)).tz_localize("UTC")
    w = world.weather
    qn = w[(w["run_utc"] == run) & (w["punto"] == "quinta_normal")].set_index("ts_utc")
    np.testing.assert_allclose(fm.X["temp_pt"].to_numpy(),
                               qn.loc[fm.X["ts_utc"], "temperature_2m"].to_numpy())


# --------------------------------------------------------------------------- 23/25 h
def test_dst_days_have_23_and_25_rows():
    w = synthetic_world(date(2024, 7, 15), date(2024, 9, 12), seed=5)
    res = run_backtest(NaiveWeekly(), w, date(2024, 9, 7), date(2024, 9, 9))
    n = res.predictions.groupby("date_local").size()
    assert n.to_dict() == {date(2024, 9, 7): 24, date(2024, 9, 8): 23, date(2024, 9, 9): 24}
    p = res.predictions[res.predictions["date_local"] == date(2024, 9, 8)]
    assert 0 not in set(p["hour_local"])  # el domingo de 23 h no tiene 00:00 local
    assert np.isfinite(p["yhat"]).all()


def test_25h_day_repeats_2300(world):
    res = run_backtest(NaiveWeekly(), world, date(2024, 4, 5), date(2024, 4, 8))
    p = res.predictions
    n = p.groupby("date_local").size().to_dict()
    assert n[date(2024, 4, 6)] == 25 and n[date(2024, 4, 5)] == 24
    sat = p[p["date_local"] == date(2024, 4, 6)]
    assert (sat["hour_local"] == 23).sum() == 2
    assert p["ts_utc"].is_unique


# --------------------------------------------------------------------------- bucle
def test_refit_schedule_and_cut(world):
    spy = Spy()
    run_backtest(spy, world, date(2024, 3, 25), date(2024, 4, 5), refit="monthly")
    assert [f[0] for f in spy.fits] == [date(2024, 3, 25), date(2024, 4, 1)]
    for day, as_of, max_av in spy.fits:
        assert as_of == gate(day) and max_av <= as_of
    spy = Spy()
    run_backtest(spy, world, date(2024, 3, 25), date(2024, 4, 5), refit="weekly")
    assert [f[0] for f in spy.fits] == [date(2024, 3, 25), date(2024, 4, 1)]
    spy = Spy()
    run_backtest(spy, world, date(2024, 3, 25), date(2024, 3, 28), refit="daily")
    assert len(spy.fits) == 4


def test_update_receives_d_minus_2_only(world):
    spy = Spy()
    run_backtest(spy, world, date(2024, 3, 25), date(2024, 3, 30))
    assert [d for d, _ in spy.updates] == [date(2024, 3, 24) + timedelta(days=k)
                                           for k in range(5)]
    for d, obs in spy.updates:
        local = obs["ts_utc"].dt.tz_convert(TZ_LOCAL).dt.date
        assert len(obs) == 24 and (local == d).all()
        assert (obs["disponible_desde"] <= gate(d + timedelta(days=2))).all()


def test_tao_vanilla_needs_history_weather(world):
    with pytest.raises(Exception, match="--train-weather era5|horas"):
        run_backtest(TaoVanilla(), replace(world, weather_train=None, _validated=True),
                     date(2024, 1, 20), date(2024, 1, 20))


def test_all_registered_models_run(world):
    for name, factory in REGISTRY.items():
        m = factory()
        if isinstance(m, LightGBMMinimal):
            m = LightGBMMinimal(rounds=30)
        res = run_backtest(m, world, date(2024, 4, 15), date(2024, 4, 16),
                           train_weather="era5")
        assert len(res.predictions) == 48, name
        assert np.isfinite(res.predictions["yhat"]).all(), name


# --------------------------------------------------------------------------- SHA
def test_sha_is_reproducible(world, tmp_path):
    a = run_backtest(LightGBMMinimal(rounds=40), world, date(2024, 4, 10), date(2024, 4, 14),
                     out_path=tmp_path / "a.parquet")
    b = run_backtest(LightGBMMinimal(rounds=40), world, date(2024, 4, 10), date(2024, 4, 14),
                     out_path=tmp_path / "b.parquet")
    assert a.sha256 == b.sha256
    back = pd.read_parquet(tmp_path / "a.parquet")
    assert predictions_sha256(back) == a.sha256
    meta = (tmp_path / "a.json").read_text(encoding="utf-8")
    assert a.sha256 in meta
    mod = a.predictions.copy()
    mod.loc[3, "yhat"] += 1e-3
    assert predictions_sha256(mod) != a.sha256


# --------------------------------------------------------------------------- CLI
def test_check_data_reports_short_history(world):
    with pytest.raises(DataNotReady, match="hace falta desde"):
        check_data(world, NaiveWeekly(), date(2024, 1, 10), date(2024, 3, 1))
    s = replace(world, weather=None, _validated=True)
    with pytest.raises(DataNotReady, match="Single Runs"):
        check_data(s, LightGBMMinimal(), date(2024, 3, 1), date(2024, 3, 10))
    check_data(world, NaiveWeekly(), date(2024, 3, 1), date(2024, 3, 10))


def test_cli_fails_clearly_without_target(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(target_mod, "GEN_BRUTA_PATH", tmp_path / "no_existe.parquet")
    code = bt.main(["--model", "naive_weekly", "--start", "2024-03-15", "--end", "2025-03-31"])
    assert code == 2
    assert "no existe" in capsys.readouterr().err


def test_cli_refuses_final_test(capsys):
    code = bt.main(["--model", "naive_weekly", "--start", "2025-12-01", "--end", "2025-12-31"])
    assert code == 2
    assert "vía cerrada" in capsys.readouterr().err
