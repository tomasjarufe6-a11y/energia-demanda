"""Tests de la carga histórica (sin red)."""

from datetime import date

import pandas as pd
import pytest

from energia.ingest import load_history as lh


def _day(d: str, n: int) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "fecha_hora": [f"{d} {h % 24:02d}:00:00" for h in range(n)],
            "hora": list(range(1, n + 1)),
        }
    )


def test_normal_day_winter_is_utc_minus_4():
    df = _day("2024-06-15", 24)
    out = lh.cen_to_utc(df["fecha_hora"], df["hora"])
    assert out["ts_utc"].iloc[0] == pd.Timestamp("2024-06-15 04:00", tz="UTC")
    assert out["ts_utc"].iloc[23] == pd.Timestamp("2024-06-16 03:00", tz="UTC")
    assert not out["dst_ambiguo"].any()
    assert out["ts_utc"].is_monotonic_increasing and out["ts_utc"].is_unique


def test_summer_day_is_utc_minus_3():
    df = _day("2024-01-15", 24)
    out = lh.cen_to_utc(df["fecha_hora"], df["hora"])
    assert out["ts_utc"].iloc[0] == pd.Timestamp("2024-01-15 03:00", tz="UTC")


def test_dst_end_april_2024_25h_day():
    # 2024-04-06 tiene 25 horas locales: 00:00 -03 ... y la 23:00 se repite en -04.
    d24 = _day("2024-04-06", 24)
    out = lh.cen_to_utc(d24["fecha_hora"], d24["hora"])
    assert out["dst_ambiguo"].all()
    assert out["ts_utc"].is_unique and out["ts_utc"].notna().all()
    assert out["ts_utc"].iloc[0] == pd.Timestamp("2024-04-06 03:00", tz="UTC")
    # Si el CEN publica una hora 25, existe y es la última hora UTC del día local.
    d25 = _day("2024-04-06", 25)
    out25 = lh.cen_to_utc(d25["fecha_hora"], d25["hora"])
    assert out25["ts_utc"].notna().all() and out25["ts_utc"].is_unique
    assert out25["ts_utc"].iloc[24] == pd.Timestamp("2024-04-07 03:00", tz="UTC")


def test_dst_start_september_2024_23h_day():
    # 2024-09-08 tiene 23 horas: no se inventa la hora 24.
    d = _day("2024-09-08", 24)
    out = lh.cen_to_utc(d["fecha_hora"], d["hora"])
    assert out["dst_ambiguo"].all()
    assert out["ts_utc"].notna().sum() == 23
    # la hora 1 (00:00 local) no existe: el CEN la publica con 0.0 y queda como fantasma
    assert out["hora_fantasma"].tolist() == [True] + [False] * 23
    assert pd.isna(out["ts_utc"].iloc[0])
    assert out["ts_utc"].iloc[1] == pd.Timestamp("2024-09-08 04:00", tz="UTC")  # 01:00 -03
    assert out["ts_utc"].iloc[23] == pd.Timestamp("2024-09-09 02:00", tz="UTC")


def test_aggregate_system_sums_barras_and_counts():
    d = _day("2024-06-15", 2)
    rows = []
    for barra, e in [("A", 1.0), ("B", 2.0), ("C", 3.0)]:
        t = lh.cen_to_utc(d["fecha_hora"], d["hora"]).drop(columns="hora_fantasma")
        t["barra"], t["energia_mwh"] = barra, e
        t["descargado_el"] = pd.Timestamp("2026-12-13", tz="UTC")
        rows.append(t)
    sis = lh.aggregate_system(pd.concat(rows, ignore_index=True))
    assert len(sis) == 2
    assert (sis["energia_mwh"] == 6.0).all() and (sis["n_barras"] == 3).all()


def test_dedup_keeps_latest_download(tmp_path, monkeypatch):
    import json

    cache = tmp_path / "raw" / "demanda-neta"
    cache.mkdir(parents=True)
    versions = [(1.0, "2026-12-01T00:00:00+00:00"), (2.0, "2026-12-10T00:00:00+00:00")]
    for i, (v, ts) in enumerate(versions):
        row = {"fecha_hora": "2024-06-15 00:00:00", "hora": 1, "demanda_neta_mwh": v,
               "gen_bruta_mwh": 0.0}
        f = cache / f"x{i}.json"
        f.write_text(json.dumps({"data": [row], "totalPages": 1}))
        (cache / f"x{i}.json.meta.json").write_text(json.dumps({"descargado_el": ts}))
    monkeypatch.setattr(lh, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(lh, "INTERIM_DIR", tmp_path / "interim")
    p = lh.normalize_demanda_neta()
    df = pd.read_parquet(p)
    assert len(df) == 1 and df["demanda_neta_mwh"].iloc[0] == 2.0


def test_month_ranges_and_blocks():
    m = lh.month_ranges(date(2018, 1, 1), date(2018, 3, 10))
    assert m[0] == (date(2018, 1, 1), date(2018, 1, 31))
    assert m[-1] == (date(2018, 3, 1), date(2018, 3, 10))
    b = lh.pron_blocks(date(2024, 1, 1), date(2024, 1, 5))
    assert b == [(date(2024, 1, 1), date(2024, 1, 2)), (date(2024, 1, 3), date(2024, 1, 4)),
                 (date(2024, 1, 5), date(2024, 1, 5))]


def test_priority_order_first():
    blocks = lh.pron_blocks(date(2024, 6, 15), date(2026, 12, 14))
    ordered = lh.order_blocks(blocks)
    assert sorted(ordered) == sorted(blocks)
    assert date(2024, 11, 30) <= ordered[0][0] <= date(2024, 12, 31)


@pytest.mark.skipif(not lh.INTERIM_DIR.exists(), reason="sin data/")
def test_interim_unique_keys():
    p = lh.INTERIM_DIR / "demanda_neta.parquet"
    if not p.exists():
        pytest.skip("sin demanda_neta.parquet")
    df = pd.read_parquet(p)
    assert not df.duplicated(["fecha_local", "hora_cen"]).any()
