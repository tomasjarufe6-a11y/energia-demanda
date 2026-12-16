"""Corrida confirmatoria de C01: chequeos de apertura, nombres, muestras, motivo y redacción.

Sin precios reales: márgenes sintéticos y, en el ensayo lento, precios sintéticos."""

from __future__ import annotations

import json
from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from energia.bess import confirm as cf
from energia.bess import split
from energia.bess.evaluation import verdict

FILLED = """# ficha

### Anotaciones previas a la apertura (se completan una vez, con commit antes de abrir)
- SHA del código congelado: abc123
- S4 elegido: lear+hooks
- k de S3: 4
- b de Politis-White por contraste y bloque principal: S3-S1b 3.10, S4-S3 9.20; principal 14
- Lista de exclusiones EAF/ENS 2025–2026 (fechas y fuente): 2025-03-04, 2026-07-01
  (CEN, sección de fallas)
- Revisión única de umbrales (C.10), si la hubo, con su razón: ninguna

---
"""
FROZEN = {"s4": "lear+hooks", "k_s3": 4, "main_block": 14}


# ---------------------------------------------------------------- nombres


def test_rename_columns_to_roles_and_fail_if_missing():
    m = pd.DataFrame(np.ones((3, 7)), columns=["S0", "S1b", "S3(k=4)", "S4", "S4g", "S5", "x"])
    names = {"S3(k=4)": "S3"}
    out = cf.rename_columns(m, names)
    assert list(out.columns) == ["S0", "S1b", "S3", "S4", "S4g", "S5"]
    with pytest.raises(KeyError, match="S3"):
        cf.rename_columns(m, {})  # S3(k=4) sin renombrar: falta el rol S3
    with pytest.raises(KeyError, match="S5"):
        cf.rename_columns(m.drop(columns="S5"), names)
    with pytest.raises(KeyError):
        cf.rename_columns(m, {"S3(k=9)": "S3"})


# ---------------------------------------------------------------- anotaciones


def test_real_ficha_annotations_are_filled_and_match_frozen():
    ann = cf.read_annotations(cf.FICHA.read_text(encoding="utf-8"))
    assert len(ann) == 11 and "S4 elegido" in ann
    cf.check_annotations(ann)
    cf.check_lags_annotation(ann, "online")
    exl = cf._find(ann, "Lista de exclusiones")
    cf.check_exclusions_match(cf.parse_exclusions(exl), cf.exclusions_from_csv())
    if cf.FROZEN.exists():
        import json

        frozen = json.loads(cf.FROZEN.read_text(encoding="utf-8"))
        cf.check_annotations_match(ann, frozen)
        cf.check_frozen_annotation(ann, cf.FROZEN, frozen)


def test_filled_annotations_pass_and_match_frozen():
    ann = cf.read_annotations(FILLED)
    cf.check_annotations(ann)
    assert ann["S4 elegido"] == "lear+hooks"
    exl = ann["Lista de exclusiones EAF/ENS 2025–2026 (fechas y fuente)"]
    assert "(CEN, sección de fallas)" in exl
    cf.check_annotations_match(ann, FROZEN)
    for bad in ({**FROZEN, "s4": "lear"}, {**FROZEN, "k_s3": 2}, {**FROZEN, "main_block": 7}):
        with pytest.raises(cf.ConfirmError, match="no coinciden"):
            cf.check_annotations_match(ann, bad)
    assert cf.parse_exclusions(exl) == [date(2025, 3, 4), date(2026, 7, 1)]
    with pytest.raises(cf.ConfirmError):
        cf.read_annotations("# sin sección\n")
    with pytest.raises(cf.ConfirmError, match="vacías"):
        cf.check_annotations(cf.read_annotations(FILLED.replace("k de S3: 4", "k de S3:")))


# ---------------------------------------------------------------- frase y constancia


def test_require_phrase(monkeypatch):
    monkeypatch.delenv("BESS_FINAL_TEST", raising=False)
    with pytest.raises(cf.ConfirmError, match="BESS_FINAL_TEST"):
        cf.require_phrase()
    monkeypatch.setenv("BESS_FINAL_TEST", "otra cosa")
    with pytest.raises(cf.ConfirmError):
        cf.require_phrase()
    monkeypatch.setenv("BESS_FINAL_TEST", split.FINAL_TEST_PHRASE)
    cf.require_phrase()


def _constancia(tmp_path, **kw):
    c = {"tests_green": True, "highs_yalps_ok": True, "highs_yalps_max_rel_diff": 2e-5,
         "git_sha": "abc"} | kw
    p = tmp_path / "constancia.json"
    p.write_text(json.dumps(c), encoding="utf-8")
    return p


def test_preconditions(tmp_path):
    with pytest.raises(cf.ConfirmError, match="falta la constancia"):
        cf.check_preconditions(tmp_path / "no.json")
    assert cf.check_preconditions(_constancia(tmp_path), git_sha="abc")["tests_green"]
    for kw, msg in (({"tests_green": False}, "verde"), ({"highs_yalps_ok": "sí"}, "verde"),
                    ({"highs_yalps_max_rel_diff": 1e-3}, "difieren"),
                    ({"highs_yalps_max_rel_diff": None}, "difieren")):
        with pytest.raises(cf.ConfirmError, match=msg):
            cf.check_preconditions(_constancia(tmp_path, **kw))
    with pytest.raises(cf.ConfirmError, match="SHA"):
        cf.check_preconditions(_constancia(tmp_path), git_sha="otro")


def test_open_and_run_refuses_without_phrase_or_twice(monkeypatch, tmp_path):
    monkeypatch.delenv("BESS_FINAL_TEST", raising=False)
    with pytest.raises(cf.ConfirmError, match="BESS_FINAL_TEST"):
        cf.open_and_run(pd.Series(dtype=float), (), out=tmp_path / "r.json")
    monkeypatch.setenv("BESS_FINAL_TEST", split.FINAL_TEST_PHRASE)
    done = tmp_path / "r.json"
    done.write_text("{}")
    with pytest.raises(cf.ConfirmError, match="una mirada"):
        cf.open_and_run(pd.Series(dtype=float), (), out=done)
    monkeypatch.delenv("BESS_FINAL_TEST")
    with pytest.raises(cf.ConfirmError, match="nunca escribe el resultado real"):
        cf.open_and_run(pd.Series(dtype=float), (), synthetic=True)
    # con la ficha real ya anotada, lo siguiente que exige es la serie en línea
    with pytest.raises(cf.ConfirmError, match="online-prices"):
        cf.open_and_run(pd.Series(dtype=float), (), synthetic=True, out=tmp_path / "s.json",
                        constancia=_constancia(tmp_path))


# ---------------------------------------------------------------- períodos y rezagos


def test_synthetic_periods_are_open_and_shifted():
    p = cf.synthetic_periods()
    assert p.decide == (date(2016, 3, 15), date(2016, 12, 31))
    assert p.test == (date(2017, 1, 1), date(2017, 12, 31))
    assert p.replica == (date(2018, 1, 1), date(2018, 11, 30))
    assert (p.decide[1] - p.decide[0]).days + 1 == 292
    for a, b in (p.stop, p.decide, p.test, p.replica):
        split.check_scored_day(a)
        split.check_scored_day(b)
    with pytest.raises(ValueError):
        cf.synthetic_periods(3)
    assert cf.REAL_PERIODS.stop == (date(2023, 1, 1), date(2024, 3, 14))


def test_lags_rule_and_revision_noise():
    assert cf.choose_lags_version(0.85, 0.839) == "noise"
    assert cf.choose_lags_version(0.85, 0.841) == "clean"
    from energia.bess.forecast.synthetic import synthetic_cmg

    p = synthetic_cmg(date(2017, 1, 1), date(2017, 1, 10))
    a = cf.revision_noise(p, 0.1, date(2017, 1, 5))
    b = cf.revision_noise(p, 0.1, date(2017, 1, 5))
    pd.testing.assert_series_equal(a, b)  # semilla 20261215
    before = np.asarray(p.index.date < date(2017, 1, 5))
    assert (a[before] == p[before]).all() and not (a[~before] == p[~before]).all()
    assert (a >= 0).all()


# ---------------------------------------------------------------- confirm() con márgenes


def _period_margins(start, end, seed, s3=0.88, s4=0.93, s4g=0.92, s5=0.95):
    days = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    rng = np.random.default_rng(seed)
    n = len(days)
    m0 = 100 + rng.normal(0, 20, n)
    cols = {"S0": m0, "S1b": 0.85 * m0 + rng.normal(0, 1, n)}
    for k, v in {"S3(k=4)": s3, "S4": s4, "S4g": s4g, "S5": s5}.items():
        cols[k] = v * m0 + rng.normal(0, 1, n)
    return pd.DataFrame(cols, index=days)


def _frozen(samples):
    return {"k_s3": 4, "s4": "lear", "s4g": {}, "s5": {}, "main_block": 7,
            "blocks": [7, 14, 28], "mde": {"S3-S1b": 0.01, "S4-S3": 0.03, "S5/S4g": 0.2},
            "se_val": {"S3-S1b": 0.004, "S4-S3": 0.01, "S5/S4g": 0.07}, "n_val": 292,
            "samples": samples}


@pytest.fixture
def stub_runs(monkeypatch):
    calls = []

    def fake(prices, hooks, frozen, start, end, st, history_prices=None, only=None):
        calls.append((start, end))
        m = _period_margins(start, end, seed=start.year, **fake.kw)
        return m, m["S0"] * 0.97

    fake.kw = {}
    monkeypatch.setattr(cf, "run_period", fake)
    monkeypatch.setattr(cf, "online_history", lambda p, o, a, b: (None, {"version": "online"}))
    return fake


@pytest.mark.parametrize("plata", ["2025", "pooled"])
def test_confirm_end_to_end_with_stub_margins(stub_runs, plata):
    samples = {"Bronce": "2025", "Plata": plata, "Oro": plata}
    st = cf.Settings(B=500)
    res = cf.confirm(pd.Series(dtype=float), (), _frozen(samples), [date(2025, 2, 25)],
                     tests_green=True, highs_yalps_ok=True, settings=st)
    assert res["level"] == "Oro" and res["reasons"] == {"Bronce": "ok", "Plata": "ok",
                                                        "Oro": "ok"}
    assert res["wording"].startswith("Decidir con un pronóstico captura el")
    assert ("en 2025–2026" in res["wording"]) == (plata == "pooled")
    assert "redujo el regret en" in res["wording"]
    assert res["live_strategy"] == "S5" and res["seed"] == 20261215
    assert res["n_days"] == {"2025": 365, "2026": 334}
    assert res["n_excluded_days"] == 1
    if plata == "2025":
        assert set(res["replica"]) == {"Bronce", "Plata", "Oro"}
    else:
        assert set(res["replica"]) == {"Bronce"}  # el agrupado ya contiene 2026
    json.dumps(res)


def test_confirm_wording_follows_reason_code(stub_runs):
    stub_runs.kw = {"s4": 0.895}  # IC > 0 pero < 2 puntos
    res = cf.confirm(pd.Series(dtype=float), (), _frozen(
        {"Bronce": "2025", "Plata": "2025", "Oro": "2025"}), [], tests_green=True,
        highs_yalps_ok=True, settings=cf.Settings(B=500))
    assert res["level"] == "Bronce" and res["reasons"]["Plata"] == "below_2pts"
    assert "menos de los 2 puntos que me puse como meta; no alcanza Plata" in res["wording"]
    assert "descriptivos" in res["wording"] and res["live_strategy"] == "S3"
    assert res["levels"][2]["descriptive"]


def test_confirm_strict_fails_if_a_strategy_is_missing(monkeypatch):
    def fake(prices, hooks, frozen, start, end, st, history_prices=None, only=None):
        m = _period_margins(start, end, 1).drop(columns="S4g")
        return m, m["S0"]

    monkeypatch.setattr(cf, "run_period", fake)
    monkeypatch.setattr(cf, "online_history", lambda p, o, a, b: (None, {"version": "online"}))
    with pytest.raises(KeyError, match="S4g"):
        cf.confirm(pd.Series(dtype=float), (), _frozen(
            {"Bronce": "2025", "Plata": "2025", "Oro": "2025"}), [], tests_green=True,
            highs_yalps_ok=True, settings=cf.Settings(B=100))


def _figs(v):
    lv = {x.name: x for x in v.levels}
    return {
        "diff_S3_S1b": cf._ci(lv["Bronce"].evidence["diff_S3_S1b"]),
        "diff_S4_S3": cf._ci(lv["Plata"].evidence["diff_S4_S3"]),
        "capture_S4": lv["Plata"].evidence["capture_S4"],
        "regret_ratio": cf._ci(lv["Oro"].evidence["regret_ratio"]),
        "gap_S5_S4": lv["Oro"].evidence["gap_S5_S4"],
        "mde": {"S3-S1b": 0.01, "S4-S3": 0.03, "S5/S4g": 0.2},
    }


@pytest.mark.parametrize(
    ("kw", "phrase"),
    [
        ({"s3": 0.80}, "la regla fija recalibrada le ganó al pronóstico ingenuo por"),
        ({"s3": 0.85}, "la forma solar del precio es tan repetitiva"),
        ({"s4": 0.79}, "queda bajo el 80 % que me puse como meta"),
        ({"s4": 0.86}, "el ingenuo estacional fue mejor que mi pronóstico"),
        ({"s4": 0.878}, "con un año de prueba no se distingue mi pronóstico"),
        ({"s5": 0.925}, "menos del 10 % que me puse como meta"),
        ({"s4": 0.90, "s4g": 0.93, "s5": 0.91}, "aumentó el regret"),
    ],
)
def test_render_wording_by_reason(kw, phrase):
    m = _period_margins(date(2025, 1, 1), date(2025, 12, 31), 0, **kw).rename(
        columns={"S3(k=4)": "S3"})
    v = verdict(m, tests_green=True, highs_yalps_ok=True, B=1000)
    assert phrase.lower() in cf.render_wording(v, _figs(v)).lower(), v.reasons


def test_replica_phrases():
    assert cf.replica_phrase("sustained", "S4 − S3", "2", "[1, 3]", "3").endswith(
        "se sostuvo en 2026")
    assert "sin distinguirse de cero" in cf.replica_phrase("same_sign_ns", "x", "1", "[-1, 2]",
                                                           "2")
    assert "no se sostuvo en 2026" in cf.replica_phrase("opposite", "x", "-1", "[-2, 0]", "2")


# ---------------------------------------------------------------- ensayo sintético


@pytest.mark.slow
def test_synthetic_run_end_to_end(tmp_path):
    out = tmp_path / "C01_resultado_sintetico.json"
    res = cf.synthetic_run(out=out, log=lambda *a: None)
    saved = json.loads(out.read_text(encoding="utf-8"))
    assert saved["synthetic"] is True and saved["level"] == res["level"]
    assert set(saved["reasons"]) == {"Bronce", "Plata", "Oro"}
    assert saved["wording"]
    assert saved["blocks"][0] == saved["prepare"]["main_block"]
    assert saved["lags"]["version"].startswith("noise_")


def test_s4_grid_without_hooks_drops_hook_configs():
    from energia.bess.confirm import Settings, s4_grid
    from energia.bess.s4 import S4_GRID

    g = s4_grid(Settings(), ())
    assert {c.label for c in g} == {"lear", "lgbm", "mean"}
    assert s4_grid(Settings(), ("x",)) == S4_GRID


def test_check_mirada(tmp_path):
    import json as _json

    import pytest

    from energia.bess.confirm import ConfirmError, check_mirada

    p = tmp_path / "miradas.json"
    with pytest.raises(ConfirmError):
        check_mirada(p, check_git=False)
    p.write_text(_json.dumps({"miradas": [{"id": "R1", "tramos": ["test"]}]}), encoding="utf-8")
    with pytest.raises(ConfirmError):
        check_mirada(p, check_git=False)
    p.write_text(_json.dumps({"miradas": [{"id": "C1", "tramos": ["bess-prueba"]}]}),
                 encoding="utf-8")
    assert check_mirada(p, check_git=False)["id"] == "C1"


def test_load_prices_shape(tmp_path):
    import pandas as pd
    import pytest

    from energia.bess.confirm import _load_prices

    idx = pd.date_range("2024-12-30", periods=48, freq="h", tz="America/Santiago")
    df = pd.DataFrame({"cmg": range(48)}, index=idx[::-1])
    df.index.name = "ts_local_inicio"
    p = tmp_path / "p.parquet"
    df.to_parquet(p)
    s = _load_prices(str(p), "cmg")
    assert s.index.is_monotonic_increasing and s.dtype == float and len(s) == 48
    df.index = df.index.tz_localize(None)
    df.to_parquet(p)
    with pytest.raises(ValueError):
        _load_prices(str(p), "cmg")


def test_online_history_splices_and_requires_coverage():
    idx = pd.date_range("2024-11-01", "2025-01-31 23:00", freq="h", tz="America/Santiago")
    real = pd.Series(1.0, index=idx)
    with pytest.raises(cf.ConfirmError, match="necesita"):
        cf.online_history(real, None, date(2024, 12, 1), date(2025, 1, 31))
    online = pd.Series(2.0, index=idx[idx >= pd.Timestamp("2024-12-01", tz="America/Santiago")])
    hist, meta = cf.online_history(real, online, date(2024, 12, 1), date(2025, 1, 31))
    assert (hist[hist.index < online.index.min()] == 1.0).all()
    assert (hist[online.index] == 2.0).all() and meta["coverage"] == 1.0
    with pytest.raises(cf.ConfirmError, match="cubre"):
        cf.online_history(real, online.iloc[: len(online) // 2], date(2024, 12, 1),
                          date(2025, 1, 31))


def test_vs_naive_never_claims_an_improvement_it_did_not_show():
    assert cf._vs_naive({"estimate": 0.03, "lo": 0.01, "hi": 0.05}, "3", "[1, 5]").startswith(
        "mejora")
    assert "menos de los 2 puntos" in cf._vs_naive({"estimate": 0.01, "lo": 0.002, "hi": 0.02},
                                                   "1", "[0,2, 2]")
    assert cf._vs_naive({"estimate": 0.01, "lo": -0.01, "hi": 0.03}, "1", "[-1, 3]").startswith(
        "no se distingue")
    assert cf._vs_naive({"estimate": -0.03, "lo": -0.05, "hi": -0.01}, "-3", "[-5, -1]"
                        ).startswith("el ingenuo fue mejor")


def test_mde_for_samples_uses_sample_size():
    fr = {"se_val": {"S3-S1b": 0.01, "S4-S3": 0.01, "S5/S4g": 0.05}, "n_val": 292}
    frames = {"Bronce": pd.DataFrame(index=range(365)), "Plata": pd.DataFrame(index=range(658)),
              "Oro": pd.DataFrame(index=range(658))}
    m = cf.mde_for_samples(fr, frames)
    assert m["S4-S3"] < m["S3-S1b"]  # más días, MDE menor


def test_exclusions_csv_expands_ranges_and_must_match(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text("eaf,inicio,fin\na,2025-01-11,2025-01-13\nb,2025-02-25,2025-02-26\n",
                 encoding="utf-8")
    days = cf.exclusions_from_csv(p)
    assert len(days) == 5 and days[0] == date(2025, 1, 11)
    cf.check_exclusions_match(cf.parse_exclusions(" ".join(map(str, days))), days)
    with pytest.raises(cf.ConfirmError):  # un rango anotado como extremos no basta
        cf.check_exclusions_match(cf.parse_exclusions("2025-01-11 → 2025-01-13"), days)


def test_check_complete_hours_detects_missing_dst_hour():
    from energia.bess.contracts import day_index

    idx = day_index(date(2024, 4, 6), 2)  # incluye el día de 25 h
    s = pd.Series(1.0, index=idx)
    cf.check_complete_hours(s, date(2024, 4, 6), date(2024, 4, 7))
    with pytest.raises(cf.ConfirmError, match="faltan 1 horas"):
        cf.check_complete_hours(s.drop(s.index[24]), date(2024, 4, 6), date(2024, 4, 7))


def test_lags_annotation_must_match_cli():
    cf.check_lags_annotation({"Versión de los rezagos (x)": "en línea (CMg en línea)"}, "online")
    with pytest.raises(cf.ConfirmError):
        cf.check_lags_annotation({"Versión de los rezagos (x)": "en línea"}, "noise")
