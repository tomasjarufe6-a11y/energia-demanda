"""Pruebas de energia.ingest.openmeteo: parsing, compuerta y conversión UTC (sin red)."""

import json
import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import pytest

from energia.ingest import openmeteo as om
from energia.timeutil import gate, local_day_hours_utc, to_local

FIX = Path(__file__).parent / "fixtures"
PTS = ["quinta_normal", "las_condes"]


def _load(name):
    return json.loads((FIX / name).read_text(encoding="utf-8"))


def test_parse_multi_location_fixture():
    df = om.parse_payload(_load("openmeteo_singlerun_20240405T00.json"), PTS)
    assert set(df["punto"]) == set(PTS)
    assert len(df) == 2 * om.SINGLE_FORECAST_HOURS
    assert str(df["ts_utc"].dt.tz) == "UTC"
    assert df["ts_utc"].min() == pd.Timestamp("2024-04-05 00:00", tz="UTC")
    assert {"temperature_2m", "shortwave_radiation"} <= set(df.columns)


def test_parse_single_location_dict():
    df = om.parse_payload(_load("openmeteo_singlerun_20240907T00.json"), ["quinta_normal"])
    assert len(df) == om.SINGLE_FORECAST_HOURS


def test_parse_rejects_non_gmt_and_wrong_count():
    payload = _load("openmeteo_singlerun_20240907T00.json")
    with pytest.raises(ValueError):
        om.parse_payload(payload, PTS)
    payload["utc_offset_seconds"] = -10800
    with pytest.raises(ValueError):
        om.parse_payload(payload, ["quinta_normal"])


@pytest.mark.parametrize(
    "fixture, target_day, n_hours",
    [
        # 2024-04-06: fin del horario de verano en Chile (día de 25 h)
        ("openmeteo_singlerun_20240405T00.json", date(2024, 4, 6), 25),
        # 2024-09-08: inicio del horario de verano (día de 23 h)
        ("openmeteo_singlerun_20240907T00.json", date(2024, 9, 8), 23),
    ],
)
def test_run_covers_local_day_across_dst(fixture, target_day, n_hours):
    payload = _load(fixture)
    ids = PTS[: len(payload) if isinstance(payload, list) else 1]
    df = om.parse_payload(payload, ids)
    run = om.single_run_for(target_day)
    assert df["ts_utc"].min() == run
    hours = local_day_hours_utc(target_day)
    assert len(hours) == n_hours
    got = df.loc[df["punto"] == ids[0], "ts_utc"]
    assert set(hours) <= set(got)
    local_dates = to_local(got[got.isin(hours)]).dt.date
    assert (local_dates == target_day).all()
    assert to_local(got[got.isin(hours)]).dt.hour.nunique() == min(n_hours, 24)


def test_singlerun_available_before_gate_every_day():
    d = om.SINGLE_FIRST_RUN + timedelta(days=1)
    while d <= date(2027, 12, 31):
        run = om.single_run_for(d)
        assert run == pd.Timestamp(d - timedelta(days=1), tz="UTC")
        assert om.single_disponible_desde(run) <= gate(d), d
        d += timedelta(days=1)


@pytest.mark.parametrize("cycle", [6, 12])
def test_previous_day2_estimate_before_gate(cycle):
    ts = pd.Series(pd.date_range("2024-02-01", "2026-12-31 23:00", freq="h", tz="UTC"))
    run = om.prev_run_estimate(ts, cycle)
    assert ((ts - run) >= timedelta(hours=48)).all()
    local_day = to_local(ts).dt.date
    gates = local_day.map({d: gate(d) for d in local_day.unique()})
    assert ((run + om.PREV_LATENCY) <= gates).all()


def test_call_weight():
    assert om.call_weight(1, 8, 2) == 1
    assert om.call_weight(19, 8, 2.2) == 19
    assert om.call_weight(1, 32, 28) == pytest.approx(3.2 * 2)


def test_budget_stops_at_70_percent(tmp_path):
    b = om.Budget(ledger=tmp_path / "ledger.jsonl")
    b.record(6_990, "previo")
    with pytest.raises(om.BudgetExhausted):
        b.acquire(19)
    assert b.used(86400, now=time.time() + 86401) == 0


# ------------------------------------------------------------ datos reales (si existen)

PARQ = om.INTERIM_DIR


@pytest.mark.skipif(not (PARQ / "singleruns_ecmwf_ifs.parquet").exists(), reason="sin data/")
def test_singleruns_parquet():
    df = pd.read_parquet(PARQ / "singleruns_ecmwf_ifs.parquet")
    assert df["cumple_compuerta"].all()
    assert (df["run_utc"].dt.hour == 0).all()
    assert not df.duplicated(["run_utc", "punto", "ts_utc"]).any()
    for d, g in df.groupby("dia_objetivo"):
        assert (g["run_utc"] == pd.Timestamp(d - timedelta(days=1), tz="UTC")).all()
        assert (g["disponible_desde"] <= gate(d)).all()
        hours = set(local_day_hours_utc(d))
        assert hours <= set(g["ts_utc"]), d
        assert g.loc[g["ts_utc"].isin(hours), "temperature_2m"].notna().all(), d


@pytest.mark.skipif(not (PARQ / "prevruns_day2.parquet").exists(), reason="sin data/")
def test_prevruns_parquet():
    df = pd.read_parquet(PARQ / "prevruns_day2.parquet")
    assert df["cumple_compuerta"].all()
    assert not any("previous_day1" in c for c in df.columns)


@pytest.mark.skipif(not (PARQ / "era5.parquet").exists(), reason="sin data/")
def test_era5_parquet():
    df = pd.read_parquet(PARQ / "era5.parquet")
    assert (df["tipo"] == "observado_era5").all()
    assert ((df["disponible_desde"] - df["ts_utc"]) >= timedelta(days=5)).all()
    assert not df.duplicated(["ts_utc", "punto"]).any()
