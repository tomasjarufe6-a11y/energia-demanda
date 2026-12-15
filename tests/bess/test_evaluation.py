"""Tests de la estadística de C.10 (captura, bootstrap pareado, DM y veredicto)."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from energia.bess.evaluation import (
    DEFAULT_SEED,
    REASONS,
    LevelResult,
    _level,
    apply_exclusions,
    bootstrap,
    capture,
    capture_diff,
    capture_table,
    dm_test,
    low_ceiling_days,
    mde_test,
    pool_runs,
    pooled_summary,
    regret,
    regret_ratio,
    replica_code,
    resolve_reason,
    sample_for_level,
    split_halves,
    top_days_share,
    verdict,
)
from energia.evaluation.stats import diebold_mariano


def _days(n: int, start: date = date(2024, 1, 1)) -> list[date]:
    return [start + timedelta(days=i) for i in range(n)]


def test_capture_is_ratio_of_sums_robust_to_flat_days():
    m = pd.DataFrame({"S0": [100.0, 1e-9, 50.0, 0.0], "A": [80.0, -5.0, 45.0, 0.0]}, index=_days(4))
    assert capture(m, "A") == pytest.approx(120.0 / 150.0)
    assert np.isfinite(capture(m, "A"))
    with np.errstate(divide="ignore", invalid="ignore"):
        daily = (m["A"] / m["S0"]).mean()
    assert not np.isfinite(daily) or abs(daily) > 1e6  # el promedio de razones explota


def test_point_definitions():
    m = pd.DataFrame(
        {"S0": [10.0, 20.0, 30.0], "a": [8.0, 15.0, 27.0], "b": [5.0, 10.0, 15.0]}, index=_days(3)
    )
    assert capture_diff(m, "a", "b") == pytest.approx((50 - 30) / 60)
    assert regret(m, "a") == pytest.approx(10.0)
    assert regret_ratio(m, "a", "b") == pytest.approx(10.0 / 30.0)
    assert low_ceiling_days(m, power_mw=9.0, threshold=2.0) == 1  # 10/9 < 2
    assert top_days_share(m, n=1) == pytest.approx(0.5)


def test_exclusions_parameter():
    m = pd.DataFrame({"S0": [1.0, 2.0, 3.0]}, index=_days(3, date(2025, 2, 24)))
    out = apply_exclusions(m)  # lista D12 por omisión: 25 y 26-02-2025
    assert list(out.index) == [date(2025, 2, 24)]
    assert len(apply_exclusions(m, exclude=[])) == 3


def test_bootstrap_single_full_block_is_degenerate():
    """Con un solo bloque de largo n, toda réplica es una rotación: IC = estimación."""
    rng = np.random.default_rng(0)
    m = pd.DataFrame({"S0": rng.uniform(50, 150, 30), "a": rng.uniform(0, 100, 30)})
    ci = bootstrap(m, "capture", "a", block=30, B=500, seed=1)
    assert ci.lo == pytest.approx(ci.estimate) and ci.hi == pytest.approx(ci.estimate)


def test_bootstrap_reproduces_known_iid_ci():
    """Bloque 1, techo constante 1: la diferencia de captura es una media; IC ≈ x̄ ± 1,96·s/√n."""
    rng = np.random.default_rng(42)
    n = 800
    diff = rng.normal(0.1, 1.0, n)
    m = pd.DataFrame({"S0": np.ones(n), "a": diff, "b": np.zeros(n)})
    ci = bootstrap(m, "diff", "a", "b", block=1, B=20_000, seed=3)
    se = diff.std(ddof=1) / np.sqrt(n)
    assert ci.estimate == pytest.approx(diff.mean())
    assert ci.se == pytest.approx(se, rel=0.05)
    assert ci.lo == pytest.approx(diff.mean() - 1.96 * se, abs=0.1 * se)
    assert ci.hi == pytest.approx(diff.mean() + 1.96 * se, abs=0.1 * se)


def test_bootstrap_is_paired_and_seeded():
    rng = np.random.default_rng(1)
    m = pd.DataFrame({"S0": rng.uniform(50, 150, 100)})
    m["a"] = 0.9 * m["S0"]  # razón exacta 0,9 en cada día: el pareo la deja sin varianza
    ci = bootstrap(m, "capture", "a", block=7, B=300, seed=5)
    assert ci.lo == pytest.approx(0.9) and ci.hi == pytest.approx(0.9)
    again = bootstrap(m, "capture", "a", block=7, B=300, seed=5)
    np.testing.assert_array_equal(ci.replicates, again.replicates)


def test_dm_is_on_margin_difference():
    rng = np.random.default_rng(2)
    m = pd.DataFrame({"a": rng.normal(1, 1, 200), "b": rng.normal(0, 1, 200)})
    r = dm_test(m, "a", "b")
    ref = diebold_mariano(m["a"] - m["b"], lag=7, horizon=2)
    assert r.stat == pytest.approx(ref.stat) and r.lag == 7
    assert r.mean > 0 and r.p_two_sided < 0.05


def test_capture_table_columns():
    rng = np.random.default_rng(3)
    m = pd.DataFrame({"S0": rng.uniform(50, 150, 60)})
    m["S1b"], m["S3"] = 0.8 * m["S0"], 0.85 * m["S0"]
    tab = capture_table(m, ["S0", "S1b", "S3"], baseline="S1b", power_mw=9.0, B=200)
    assert tab.loc["S3", "diff"] == pytest.approx(0.05)
    assert tab.loc["S0", "capture"] == pytest.approx(1.0)


# ---------------------------------------------------------------- veredicto


def _margins(s3=0.88, s4=0.93, s4g=0.92, s5=0.95, n=365, sd=1.0, seed=0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    m0 = 100 + rng.normal(0, 20, n)
    cols = {"S0": m0, "S1b": 0.85 * m0 + rng.normal(0, sd, n)}
    for k, v in {"S3": s3, "S4": s4, "S4g": s4g, "S5": s5}.items():
        cols[k] = v * m0 + rng.normal(0, sd, n)
    return pd.DataFrame(cols, index=_days(n))


def test_verdict_oro():
    v = verdict(_margins(), tests_green=True, highs_yalps_ok=True, B=1000)
    assert v.level == "Oro" and v.wording == "Oro"
    assert all(lv.passed for lv in v.levels)


def test_default_seed_is_the_ficha_seed():
    assert DEFAULT_SEED == 20261215
    import inspect

    from energia.bess import evaluation as ev

    for fn in (ev.bootstrap, ev.capture_table, ev.verdict):
        assert inspect.signature(fn).parameters["seed"].default == 20261215


def test_verdict_chain_stops_at_bronce_without_tests():
    v = verdict(_margins(), tests_green=False, highs_yalps_ok=True, B=500)
    assert v.level == "Sin Bronce"
    assert v.levels[0].reason == "tests_red"
    # lo posterior se calcula, pero es descriptivo (sin medalla)
    assert v.levels[1].descriptive and v.levels[2].descriptive
    assert not v.levels[1].passed and v.levels[1].conditions_met


def test_verdict_stops_at_plata_when_s4_below_80():
    v = verdict(_margins(s3=0.88, s4=0.79), tests_green=True, highs_yalps_ok=True, B=500)
    assert v.level == "Bronce"
    assert v.wording == "Bronce; Sin Plata"
    assert v.levels[1].reason == "pct80"
    assert v.levels[2].descriptive


def test_verdict_plata_needs_two_points():
    v = verdict(_margins(s4=0.895), tests_green=True, highs_yalps_ok=True, B=500)
    assert v.levels[1].evidence["diff_S4_S3"].lo > 0  # IC excluye el cero, pero 1,5 < 2 pts
    assert v.level == "Bronce" and v.levels[1].reason == "below_2pts"


def test_verdict_oro_fails_on_ratio():
    v = verdict(_margins(s5=0.925), tests_green=True, highs_yalps_ok=True, B=500)
    assert v.level == "Plata"  # cociente 7,5/8 = 0,94 > 0,90
    assert v.levels[2].reason == "ratio_between_090_1"


def test_verdict_strict_raises_on_missing_column():
    m = _margins().drop(columns=["S5", "S4g"])
    with pytest.raises(KeyError, match="estricto"):
        verdict(m, tests_green=True, highs_yalps_ok=True, B=200)
    with pytest.raises(KeyError):
        verdict(_margins().drop(columns=["S4"]), tests_green=True, highs_yalps_ok=True, B=200)


def test_verdict_without_s5_leaves_oro_unevaluated_when_not_strict():
    m = _margins().drop(columns=["S5", "S4g"])
    v = verdict(m, tests_green=True, highs_yalps_ok=True, B=500, strict=False)
    assert v.level == "Plata" and v.levels[2].wording == "Oro: no evaluado"


@pytest.mark.parametrize(
    ("kw", "level", "code"),
    [
        ({"s3": 0.85}, "Bronce", "ci_includes_zero"),
        ({"s3": 0.80}, "Bronce", "ci_negative"),
        ({"s4": 0.86}, "Plata", "ci_negative"),
        ({"s4": 0.878}, "Plata", "ci_includes_zero"),
        ({"s4": 0.90, "s4g": 0.93, "s5": 0.91}, "Oro", "ratio_ci_above_1"),
        ({"s4": 0.92, "s4g": 0.92, "s5": 0.925, "sd": 8.0}, "Oro", "ratio_ci_includes_1"),
        ({"s5": 0.945, "s4g": 0.93, "s4": 0.96}, "Oro", "s5_below_s4_1pt"),
    ],
)
def test_reason_codes(kw, level, code):
    v = verdict(_margins(**kw), tests_green=True, highs_yalps_ok=True, B=1000)
    lv = {x.name: x for x in v.levels}[level]
    assert lv.reason == code, lv
    assert code in REASONS


def test_reason_priority_nonstat_over_limit_over_reserve():
    assert resolve_reason("pct80", True, "ci_includes_zero", False) == "pct80"
    assert resolve_reason(None, True, None, True) == "limit"
    assert resolve_reason(None, True, "ci_includes_zero", False) == "limit"
    assert resolve_reason(None, False, "below_2pts", True) == "below_2pts"
    assert resolve_reason(None, False, None, True) == "ok_with_reserve"
    assert resolve_reason(None, False, None, False) == "ok"


def test_level_wordings():
    ok = {"block_14": True, "block_28": True, "dm": True}
    kw = dict(ci_ok=True, borderline=False)
    assert _level("Plata", "ok", ok, {}, **kw).wording == "Plata"
    res = _level("Plata", "ok_with_reserve", {**ok, "dm": False}, {}, **kw)
    assert res.wording == "Plata con reserva" and res.passed and res.reserva
    lim = _level("Plata", "limit", ok, {}, ci_ok=True, borderline=True)
    assert lim.wording == "Plata: no se distingue (límite)" and not lim.passed
    assert isinstance(lim, LevelResult)
    # el principal no pasa y una robustez sí: no se alcanza y se informa la discrepancia
    dis = _level("Plata", "ci_includes_zero", {**ok, "block_14": False}, {}, ci_ok=False,
                 borderline=False)
    assert not dis.passed and dis.discrepancy and dis.wording == "Sin Plata"


def _year_margins(year, n, seed, s4):
    m = _margins(s4=s4, n=n, seed=seed)
    m.index = _days(n, date(year, 1, 1))
    return m


def test_verdict_per_level_samples_and_pooled_halves():
    m25 = _year_margins(2025, 365, 0, 0.93)
    m26 = _year_margins(2026, 334, 1, 0.86)  # 2026 va al revés en S4 − S3
    pooled = pool_runs(m25, m26)
    assert len(pooled) == 699
    v = verdict(
        {"Bronce": m25, "Plata": pooled, "Oro": pooled},
        samples={"Bronce": "2025", "Plata": "pooled", "Oro": "pooled"},
        tests_green=True, highs_yalps_ok=True, B=500,
    )
    pl = v.levels[1]
    assert pl.sample == "pooled" and pl.evidence["halves_opposite"]
    assert set(pl.evidence["halves"]) == {2025, 2026}
    assert pl.evidence["diff_S4_S3"].estimate == pytest.approx(
        capture_diff(pooled, "S4", "S3")
    )
    if pl.conditions_met:
        assert pl.reason == "ok_with_reserve"
    with pytest.raises(ValueError, match="Bronce"):
        verdict({"Bronce": pooled, "Plata": pooled, "Oro": pooled},
                samples={"Bronce": "pooled"}, tests_green=True, highs_yalps_ok=True, B=50)
    with pytest.raises(KeyError):
        verdict({"Bronce": m25}, tests_green=True, highs_yalps_ok=True, B=50)


def test_pool_runs_is_ratio_of_sums_over_total():
    a = pd.DataFrame({"S0": [10.0, 10.0], "S4": [9.0, 9.0]}, index=_days(2, date(2025, 1, 1)))
    b = pd.DataFrame({"S0": [100.0], "S4": [50.0]}, index=_days(1, date(2026, 1, 1)))
    p = pool_runs(a, b)
    assert capture(p, "S4") == pytest.approx(68.0 / 120.0)  # no el promedio de 0,9 y 0,5
    assert list(split_halves(p)) == [2025, 2026]
    with pytest.raises(ValueError):
        pool_runs(b, a)
    with pytest.raises(ValueError):
        pool_runs(a, b.rename(columns={"S4": "X"}))
    assert len(pool_runs(a, b, exclude=[date(2025, 1, 2)])) == 2
    full = _margins(n=10)
    s = pooled_summary([full.iloc[:5], full.iloc[5:]])
    assert s["n_days"] == 10 and s["diff_S4_S3"] == pytest.approx(capture_diff(full, "S4", "S3"))


def test_mde_and_sample_choice():
    assert mde_test(0.01) == pytest.approx(2.8 * 0.01 * np.sqrt(292 / 365))
    assert sample_for_level(0.02, 0.02) == "2025"
    assert sample_for_level(0.0200001, 0.02) == "pooled"


def test_replica_code():
    assert replica_code(0.03, 0.02, 0.005, 0.04) == "sustained"
    assert replica_code(0.03, 0.02, -0.01, 0.04) == "same_sign_ns"
    assert replica_code(0.03, -0.02, -0.04, 0.01) == "opposite"
