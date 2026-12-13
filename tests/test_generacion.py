"""Agregación de generación-real (sin red): subtipos con codificación rota y BESS."""

import pandas as pd

from energia.ingest.generacion import (
    add_demanda,
    aggregate_day,
    aggregate_detail,
    classify,
    norm,
    qc_vs_demanda_neta,
)

BROKEN = "�"


def _rows() -> pd.DataFrame:
    # hora 1 (00:00 local) y hora 2; textos con codificación rota como los entrega el API
    def r(h, mw, tipo, sub=None):
        return {"fecha_hora": f"2026-06-10 {h - 1:02d}:00:00", "hora": h, "gen_real_mw": mw,
                "tipo_tecnologia": tipo, "subtipo_tecnologia": sub}

    return pd.DataFrame([
        r(1, 100.0, f"T{BROKEN}rmica", f"Carb{BROKEN}n"),
        r(1, 50.0, f"E{BROKEN}lica"),
        r(1, 30.0, f"Hidr{BROKEN}ulica", "Pasada"),
        r(1, 5.0, "Solar"),
        r(1, 10.0, "BESS", "Retiro"),
        r(1, 4.0, "BESS", f"Inyecci{BROKEN}n"),
        r(1, 2.0, f"Geot{BROKEN}rmica"),
        r(2, 120.0, "Térmica", "Carbón"),
        r(2, 8.0, "BESS", "Retiro"),
        r(2, 8.0, "BESS", "Retiro"),
        r(2, 1.0, "Eólica"),
    ])


def test_classify_broken_and_clean_encodings():
    assert classify(f"E{BROKEN}lica", None) == "eolica"
    assert classify("Eólica", None) == "eolica"
    assert classify(f"T{BROKEN}rmica", "Gas Natural") == "termica"
    assert classify(f"Hidr{BROKEN}ulica", "Embalse") == "hidro"
    assert classify("BESS", "Retiro") == "bess_retiro"
    assert classify("BESS", f"Inyecci{BROKEN}n") == "bess_inyeccion"
    assert classify("BESS", "Inyección") == "bess_inyeccion"
    assert classify(f"Geot{BROKEN}rmica", None) == "otros"
    assert norm(None) == ""


def test_aggregate_by_hour_and_bess_split():
    a = aggregate_day(_rows())
    assert len(a) == 2
    h1, h2 = a.iloc[0], a.iloc[1]
    assert h1.gen_total == 201.0 and h1.n_filas == 7
    assert (h1.carga_bess, h1.descarga_bess) == (10.0, 4.0)
    assert (h1.gen_termica, h1.gen_eolica, h1.gen_hidro, h1.gen_solar) == (100, 50, 30, 5)
    assert h2.carga_bess == 16.0 and h2.descarga_bess == 0.0  # filas idénticas NO se deduplican
    assert h1.ts_utc == pd.Timestamp("2026-06-10 04:00", tz="UTC")  # invierno: UTC-4
    assert not h1.dst_ambiguo


def test_demanda_identities():
    h = add_demanda(aggregate_day(_rows()))
    assert (h.demanda_con_sae - h.demanda_sin_sae).sub(h.carga_bess).abs().max() < 1e-12
    assert h.demanda_con_sae.iloc[0] == 201.0 - 10.0
    # con_sae = suma de todo salvo Retiro
    sin_retiro = _rows()
    sin_retiro = sin_retiro[sin_retiro.subtipo_tecnologia != "Retiro"]
    assert abs(h.demanda_con_sae.sum() - sin_retiro.gen_real_mw.sum()) < 1e-9


def test_qc_matches_gen_bruta_on_fixture():
    a = aggregate_day(_rows())
    dn = pd.DataFrame({"fecha_local": pd.to_datetime(["2026-06-10"] * 2),
                       "gen_bruta_mwh": [201.0, 137.0]})
    q = qc_vs_demanda_neta(a, dn)
    assert q.ok.all() and abs(q.dif_rel.iloc[0]) < 1e-12
    dn["gen_bruta_mwh"] *= 1.02
    assert not qc_vs_demanda_neta(a, dn).ok.any()


def test_empty_day():
    assert aggregate_day(pd.DataFrame()).empty


def test_detail_by_type_and_negatives():
    rows = _rows().assign(central="C1", coordinado="K1")
    rows.loc[0, "gen_real_mw"] = -3.0
    tec, neg = aggregate_detail(rows)
    assert abs(tec.gen_mw.sum() - rows.gen_real_mw.sum()) < 1e-9
    assert set(tec.subtipo) >= {"retiro", "inyeccin", "carbn"}
    assert len(neg) == 1 and neg.gen_real_mw.iloc[0] == -3.0
