"""Tests del exportador de `/baterias/` (src/energia/bess/export; contrato en
web/src/lib/bess-contracts.ts)."""

from __future__ import annotations

import json
import shutil
import subprocess
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from energia.bess import split
from energia.bess.battery import REFERENCE
from energia.bess.export import (
    MAX_SHOWN_DAYS,
    PublicationError,
    check_bundle,
    check_days,
    day_matrix,
    export_cumulative,
    export_days,
    export_index,
    export_prices,
    export_questions,
    make_meta,
    per_year,
    run_period,
    write_bundle,
)
from energia.bess.export.__main__ import SynthBus, SynthPeriod, synthetic_bundle

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "web"
SMALL_AXES = {"duration_h": [2, 4], "rte": [0.85, 0.9], "wear_usd_mwh": [5, 10]}
PERIOD = SynthPeriod("p", "Período de prueba", date(2024, 3, 1), date(2024, 4, 15))
OTHER = SynthPeriod("q", "Otro período", date(2023, 9, 1), date(2023, 9, 20))
BUSES = (SynthBus("a", "Barra A", 3, 1.0), SynthBus("b", "Barra B", 4, 0.8))


@pytest.fixture(autouse=True)
def _closed_final_test(monkeypatch):
    monkeypatch.delenv("BESS_FINAL_TEST", raising=False)


@pytest.fixture(scope="module")
def bundle() -> dict:
    meta = make_meta(synthetic=True, source_commit=None)
    return synthetic_bundle(
        meta,
        buses=BUSES,
        periods=(OTHER, PERIOD),
        axes=SMALL_AXES,
        history_start=date(2022, 6, 1),
        workers=1,
    )


# ---------------------------------------------------------------- forma del contrato

META_KEYS = {"schema_version", "synthetic", "audited", "generated_at", "source_commit"}
DAY_KEYS = {
    "date", "price", "forecast", "charge", "discharge", "soc",
    "bought_usd", "sold_usd", "wear_usd", "margin_usd", "ceiling_usd",
}  # fmt: skip


def _num(x) -> bool:
    return isinstance(x, int | float) and not isinstance(x, bool) and np.isfinite(x)


def _nums(xs, n=None) -> bool:
    return isinstance(xs, list) and all(_num(v) for v in xs) and (n is None or len(xs) == n)


def _check_meta(m):
    assert set(m) == META_KEYS
    assert m["schema_version"] == 1
    assert isinstance(m["synthetic"], bool) and isinstance(m["audited"], bool)
    assert isinstance(m["generated_at"], str) and "T" in m["generated_at"]
    assert m["source_commit"] is None or isinstance(m["source_commit"], str)


def test_bundle_files(bundle):
    expected = {"index.json", "days.json", "cumulative.json", "questions.json", "registry.json"}
    for b in BUSES:
        for p in (OTHER, PERIOD):
            expected |= {f"grid/{b.id}_{p.id}.json", f"prices/{b.id}_{p.id}.json"}
    assert set(bundle) == expected
    for obj in bundle.values():
        _check_meta(obj["meta"])
        assert obj["meta"]["synthetic"] is True and obj["meta"]["audited"] is False
        json.dumps(obj, allow_nan=False)  # JSON estricto: sin NaN ni infinitos


def test_index_shape(bundle):
    ix = bundle["index.json"]
    assert set(ix) == {
        "meta", "buses", "periods", "default_bus", "default_period", "defaults", "headline",
    }  # fmt: skip
    assert all(set(b) == {"id", "name"} for b in ix["buses"])
    assert all(set(p) == {"id", "label", "start", "end"} for p in ix["periods"])
    assert ix["default_bus"] in [b["id"] for b in ix["buses"]]
    assert ix["default_period"] in [p["id"] for p in ix["periods"]]
    assert set(ix["defaults"]) == {
        "power_mw", "duration_h", "rte", "wear_usd_mwh", "capex_usd_kwh", "om_frac_year",
        "life_years",
    }  # fmt: skip
    assert all(_num(v) for v in ix["defaults"].values())
    assert ix["headline"] is None


def test_days_shape(bundle):
    d = bundle["days.json"]
    assert set(d) == {"meta", "bus", "period", "battery", "strategy", "days", "jumps"}
    assert set(d["battery"]) == {"power_mw", "duration_h", "rte", "wear_usd_mwh"}
    assert 0 < len(d["days"]) <= MAX_SHOWN_DAYS
    dates = [x["date"] for x in d["days"]]
    for day in d["days"]:
        assert set(day) == DAY_KEYS
        for k in ("price", "charge", "discharge", "soc"):
            assert _nums(day[k], 24)
        assert day["forecast"] is None or _nums(day["forecast"], 24)
        assert min(day["charge"] + day["discharge"]) >= 0
        assert 0 <= min(day["soc"]) and max(day["soc"]) <= 1
        acct = day["sold_usd"] - day["bought_usd"] - day["wear_usd"]
        assert day["margin_usd"] == pytest.approx(acct, abs=0.02)
    assert set(d["jumps"]) <= {"typical", "cloudy", "best", "worst"}
    for j in d["jumps"].values():
        assert set(j) == {"date", "why"} and j["date"] in dates
    # los días que más costaron se pueden abrir en el día en la vida
    for c in bundle["cumulative.json"]["costly_days"]:
        assert c["date"] in dates


def test_grid_shape(bundle):
    n = 2 * 2 * 2
    for k, g in bundle.items():
        if not k.startswith("grid/"):
            continue
        assert set(g) == {
            "meta", "bus", "period", "soc_convention", "axes", "margin", "ceiling", "cycles",
        }  # fmt: skip
        assert g["soc_convention"] == "start-empty-end-free"
        assert g["axes"] == {k2: [float(v) for v in vs] for k2, vs in SMALL_AXES.items()}
        for arr in ("margin", "ceiling", "cycles"):
            assert _nums(g[arr], n)
        assert all(c >= m - 0.2 for c, m in zip(g["ceiling"], g["margin"], strict=True))


def test_prices_shape_synthetic(bundle):
    p = bundle[f"prices/a_{PERIOD.id}.json"]
    assert set(p) == {"meta", "bus", "period", "start", "real", "forecast"}
    ndays = (PERIOD.end - PERIOD.start).days + 1
    assert p["start"] == str(PERIOD.start)
    assert _nums(p["real"], 24 * ndays) and _nums(p["forecast"], 24 * ndays)


def test_cumulative_questions_registry_shape(bundle):
    c = bundle["cumulative.json"]
    assert set(c) == {
        "meta", "bus", "period", "dates", "ceiling", "strategy", "rule", "costly_days",
    }  # fmt: skip
    n = len(c["dates"])
    assert all(_nums(c[k], n) for k in ("ceiling", "strategy", "rule"))
    assert len(c["costly_days"]) == 5
    assert all(set(x) == {"date", "cost_usd_mw", "note"} for x in c["costly_days"])
    q = bundle["questions.json"]
    assert set(q) == {"meta", "questions"}
    for x in q["questions"]:
        assert set(x) == {"id", "question", "answer", "chart", "params", "predict"}
        assert x["answer"] is None
        ch = x["chart"]
        assert ch["type"] in ("bar", "line") and isinstance(ch["unit"], str)
        for s in ch["series"]:
            assert len(s["values"]) == len(ch["categories"])
    r = bundle["registry.json"]
    assert set(r) == {"meta", "live_since", "entries"}
    assert r["live_since"] is None and r["entries"] == []


# ---------------------------------------------------------------- regla de `audited`


def test_audited_only_with_existing_report(tmp_path):
    assert make_meta(synthetic=False)["audited"] is False
    assert make_meta(synthetic=True)["audited"] is False
    report = tmp_path / "auditoria.md"
    with pytest.raises(PublicationError):
        make_meta(synthetic=False, audit_report=report)  # no existe
    with pytest.raises(PublicationError):
        make_meta(synthetic=False, audit_report=tmp_path)  # carpeta, no informe
    report.write_text("informe", encoding="utf-8")
    m = make_meta(synthetic=True, audit_report=report)
    assert m["audited"] is True and m["synthetic"] is True  # synthetic se propaga


def test_headline_and_answers_need_audited_real():
    synth = make_meta(synthetic=True)
    real = make_meta(synthetic=False)
    kw = dict(
        buses=[{"id": "x", "name": "X"}],
        periods=[{"id": "p", "label": "P", "start": "2024-01-01", "end": "2024-12-31"}],
        default_bus="x",
        default_period="p",
        defaults={
            k: 1.0
            for k in (
                "power_mw",
                "duration_h",
                "rte",
                "wear_usd_mwh",
                "capex_usd_kwh",
                "om_frac_year",
                "life_years",
            )
        },  # fmt: skip
    )
    for meta in (synth, real):
        with pytest.raises(PublicationError):
            export_index(meta, headline={"capture_rate": 0.8}, **kw)
        with pytest.raises(PublicationError):
            export_questions(meta, [{"id": "q", "question": "¿?", "answer": "sí"}])
    assert export_index(real, **kw)["headline"] is None


def test_cli_without_report_is_not_audited(tmp_path, monkeypatch):
    from energia.bess.export import __main__ as cli

    seen = {}

    def fake_bundle(meta, **_):
        seen["meta"] = meta
        return {"registry.json": {"meta": meta, "live_since": None, "entries": []}}

    monkeypatch.setattr(cli, "synthetic_bundle", fake_bundle)
    assert cli.main(["--synthetic", "--out", str(tmp_path), "--workers", "1"]) == 0
    written = json.loads((tmp_path / "registry.json").read_text(encoding="utf-8"))
    assert written["meta"]["audited"] is False and written["meta"]["synthetic"] is True
    with pytest.raises(SystemExit):
        cli.main(["--out", str(tmp_path)])  # sin --synthetic no hay tubería real


# ---------------------------------------------------------------- días protegidos


@pytest.mark.parametrize("d", [date(2025, 1, 1), date(2025, 7, 9), date(2026, 3, 1)])
def test_protected_days_blocked(d):
    with pytest.raises(split.FinalTestLocked):
        check_days([date(2024, 6, 1), d])
    idx = pd.date_range(d, periods=24, freq="h", tz="America/Santiago")
    with pytest.raises(split.FinalTestLocked):
        day_matrix(pd.Series(50.0, index=idx), d, d)
    margins = pd.DataFrame({"S0": [2.0], "S3": [1.0], "S1b": [0.5]}, index=[d])
    with pytest.raises(split.FinalTestLocked):
        export_cumulative(
            make_meta(synthetic=True), bus="x", period="p", margins=margins,
            ceiling="S0", strategy="S3", rule="S1b", power_mw=1.0,
        )  # fmt: skip
    with pytest.raises(split.FinalTestLocked):
        export_prices(
            make_meta(synthetic=True), bus="x", period="p", days=[d],
            real=np.full((1, 24), 50.0), forecast=None,
        )  # fmt: skip


def test_days_json_blocks_protected_jump(bundle):
    s3_hourly = pd.DataFrame(
        {k: [1.0] * 24 for k in ("price_plan", "price_settle", "charge_mw", "discharge_mw")}
        | {"soc_mwh": [0.0] * 24},
        index=pd.date_range("2025-05-05", periods=24, freq="h", tz="America/Santiago"),
    )
    with pytest.raises(split.FinalTestLocked):
        export_days(
            make_meta(synthetic=True), bus="x", period="p", hourly=s3_hourly,
            ceiling_daily=pd.Series({date(2025, 5, 5): 1.0}), battery=REFERENCE,
            strategy="S3", jumps={"typical": {"date": "2025-05-05", "why": "x"}},
        )  # fmt: skip


# ---------------------------------------------------------------- sin series crudas completas


def test_no_full_price_series_with_real_data(bundle, tmp_path):
    real = make_meta(synthetic=False)
    with pytest.raises(PublicationError):
        export_prices(
            real, bus="x", period="p", days=[date(2024, 1, 1)],
            real=np.full((1, 24), 50.0), forecast=None,
        )  # fmt: skip
    # el mismo paquete con meta real: prices/ no puede salir
    relabeled = {k: {**v, "meta": real} for k, v in bundle.items()}
    with pytest.raises(PublicationError):
        write_bundle(tmp_path, relabeled)
    without = {k: v for k, v in relabeled.items() if not k.startswith("prices/")}
    check_bundle(without)
    # ninguna lista de precios horarios cubre más que los días mostrados
    ndays = (PERIOD.end - PERIOD.start).days + 1
    shown = without["days.json"]["days"]
    assert len(shown) < ndays
    longest = max(_longest_list(v) for v in without.values())
    assert longest < 24 * ndays


def _longest_list(x) -> int:
    if isinstance(x, dict):
        return max((_longest_list(v) for v in x.values()), default=0)
    if isinstance(x, list):
        return max([len(x)] + [_longest_list(v) for v in x])
    return 0


def test_days_json_refuses_too_many_days(bundle):
    from energia.bess.export import files

    jumps = {"typical": {"date": "2024-03-01", "why": "x"}}
    extra = pd.date_range("2024-03-01", periods=MAX_SHOWN_DAYS + 1).date
    with pytest.raises(PublicationError):
        files.export_days(
            make_meta(synthetic=True), bus="x", period="p", hourly=pd.DataFrame(),
            ceiling_daily=pd.Series(dtype=float), battery=REFERENCE, strategy="S3",
            jumps=jumps, extra_dates=extra,
        )  # fmt: skip


def test_write_bundle_cleans_previous_files(bundle, tmp_path):
    (tmp_path / "prices").mkdir()
    (tmp_path / "prices" / "viejo.json").write_text("{}", encoding="utf-8")
    keep = tmp_path / "otro.txt"
    keep.write_text("no es mío", encoding="utf-8")
    write_bundle(tmp_path, bundle)
    assert not (tmp_path / "prices" / "viejo.json").exists()
    assert keep.exists()
    assert (tmp_path / "grid" / f"a_{PERIOD.id}.json").exists()


# ---------------------------------------------------------------- misma cuenta que bess-lp.ts

COMBOS = [(1, 0.7, 0), (2, 0.85, 10), (4, 0.85, 5), (6, 0.95, 20), (8, 0.75, 30)]

NODE_SCRIPT = """
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
const [lp, data] = process.argv.slice(2);
const { runPeriod, perYear } = await import(pathToFileURL(lp).href);
const { real, forecast, combos } = JSON.parse(readFileSync(data, 'utf8'));
const out = combos.map(([duration_h, rte, wear_usd_mwh]) => {
  const r = runPeriod(real, forecast, { duration_h, rte, wear_usd_mwh });
  return { margin: perYear(r.margin, r.days), ceiling: perYear(r.ceiling, r.days),
           cycles: perYear(r.cycles, r.days) };
});
console.log(JSON.stringify(out));
"""


def _node_reference(real: np.ndarray, fc: np.ndarray, tmp_path: Path) -> list[dict]:
    node = shutil.which("node")
    if node is None or not (WEB / "node_modules" / "yalps").is_dir():
        pytest.skip("sin node o sin web/node_modules (npm ci en web/)")
    data = tmp_path / "data.json"
    data.write_text(
        json.dumps({"real": real.ravel().tolist(), "forecast": fc.ravel().tolist(),
                    "combos": COMBOS}),
        encoding="utf-8",
    )  # fmt: skip
    script = tmp_path / "ref.mjs"
    script.write_text(NODE_SCRIPT, encoding="utf-8")
    lp = WEB / "src" / "lib" / "bess-lp.ts"
    res = subprocess.run(
        [node, str(script), str(lp), str(data)],
        capture_output=True, text=True, timeout=120, cwd=WEB,
    )  # fmt: skip
    if res.returncode != 0:
        pytest.fail(f"node falló: {res.stderr[-2000:]}")
    return json.loads(res.stdout)


def test_grid_matches_browser_lp(tmp_path):
    """5 combinaciones: margen, techo y ciclos de Python = `runPeriod` de bess-lp.ts (YALPS)."""
    from energia.bess.optimizer import synthetic_prices

    rng = np.random.default_rng(5)

    real = np.round(synthetic_prices(10, seed=3).reshape(10, 24), 2)
    # Pronóstico sin empates dentro del día: con empates (p. ej. varias horas en 0) el LP tiene
    # varios planes óptimos y YALPS y HiGHS pueden elegir distinto (ver el README).
    fc = np.round(np.abs(real + rng.normal(0, 8, real.shape)) + 1.0, 2)
    assert all(len(set(row)) == 24 for row in fc)
    ref = _node_reference(real, fc, tmp_path)
    for (dur, rte, wear), js in zip(COMBOS, ref, strict=True):
        r = run_period(real, fc, dur, rte, wear)
        py = {
            "margin": per_year(r.margin, r.days),
            "ceiling": per_year(r.ceiling, r.days),
            "cycles": per_year(r.cycles, r.days),
        }
        for k in py:
            assert py[k] == pytest.approx(js[k], rel=1e-6, abs=1e-4), (dur, rte, wear, k)
