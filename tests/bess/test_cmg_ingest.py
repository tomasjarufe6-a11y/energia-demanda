"""Ingesta de CMg (Proyecto C, fase C1) con fixtures escritos a mano, sin red."""

from __future__ import annotations

import json
import logging
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from energia.bess import data_report
from energia.ingest import cmg, http

FIX = Path(__file__).parents[1] / "fixtures" / "bess"
KEY = "CLAVE-SECRETA-cmg-0123456789"


def _rows() -> list[dict]:
    return json.loads((FIX / "v4_pagina.json").read_text(encoding="utf-8"))["data"]


# ---------------------------------------------------------------- filtrado y agregación


def test_barras_son_las_8_canonicas():
    assert len(cmg.BARRAS) == 8
    assert cmg.REFERENCIA in cmg.BARRAS
    assert all(b.endswith("220") and len(b) == 17 for b in cmg.BARRAS)


def test_filtra_solo_las_8_barras():
    q = cmg.parse_v4_rows(_rows(), "2026-12-15T00:00:00+00:00")
    assert set(q["barra"]) == {"QUILLOTA______220", "CRUCERO_______220"}
    assert len(q) == 8
    assert list(q.columns) == cmg.QUARTER_COLS
    assert (q["cmg_usd_mwh"] < 99).all()  # N.CARDONES, CARDONES 110 y CHARRUA.AUX fuera


def test_filtra_por_id_si_falta_el_nombre():
    rows = [{k: v for k, v in r.items() if k != "barra_transf"} for r in _rows()]
    assert set(cmg.filter_rows(rows)["barra"]) == {"QUILLOTA______220", "CRUCERO_______220"}


def test_agregado_horario_es_media_de_4_cuartos():
    q = cmg.parse_v4_rows(_rows())
    h = cmg.to_hourly(q, "v4_online").set_index("barra")
    assert h.loc["QUILLOTA______220", "cmg_usd_mwh"] == pytest.approx(25.0)
    assert h.loc["CRUCERO_______220", "cmg_usd_mwh"] == pytest.approx(2.0)
    assert (h["n_cuartos"] == 4).all()
    # 2026-12-14 00:00 local (verano, UTC−3) = 03:00 UTC
    assert h["ts_utc"].iloc[0] == pd.Timestamp("2026-12-14 03:00", tz="UTC")
    assert list(cmg.to_hourly(q, "x").columns) == cmg.HOURLY_COLS


# ---------------------------------------------------------------- hora local ↔ UTC


def _v4_utc(fecha, hra, minuto, occ=None):
    s = lambda v: pd.Series(v)  # noqa: E731
    return cmg.v4_local_to_utc(s(fecha), s(hra), s(minuto), None if occ is None else s(occ))


def test_v4_hora_normal_invierno_y_verano():
    ts = _v4_utc(["2026-07-01", "2026-12-14"], [10, 10], [15, 45])
    assert ts.iloc[0] == pd.Timestamp("2026-07-01 14:15", tz="UTC")  # UTC−4
    assert ts.iloc[1] == pd.Timestamp("2026-12-14 13:45", tz="UTC")  # UTC−3


def test_v4_dia_de_25h_hora_repetida():
    # Sábado 2026-04-04: 23:00–23:59 local ocurre dos veces.
    ts = _v4_utc(["2026-04-04"] * 2, [23, 23], [0, 0], [0, 1])
    assert ts.iloc[0] == pd.Timestamp("2026-04-05 02:00", tz="UTC")  # verano (1.ª)
    assert ts.iloc[1] == pd.Timestamp("2026-04-05 03:00", tz="UTC")  # invierno (2.ª)


def test_v4_dia_de_23h_hora_fantasma_se_descarta():
    # Domingo 2026-09-06: 00:00–00:59 local no existe.
    ts = _v4_utc(["2026-09-06"] * 2, [0, 1], [30, 0])
    assert pd.isna(ts.iloc[0])
    assert ts.iloc[1] == pd.Timestamp("2026-09-06 04:00", tz="UTC")
    rows = [dict(_rows()[0], fecha="2026-09-06", hra=0, min=m) for m in (0, 15)]
    assert cmg.parse_v4_rows(rows).empty


def test_hora_1_24_a_utc_con_cambio_de_hora():
    f = pd.Series(["2026-04-04", "2026-04-04", "2026-04-04", "2026-09-06", "2026-09-06"])
    h = pd.Series([1, 24, 25, 1, 23])
    ts = cmg.hour_ending_to_utc(f, h)
    assert ts.iloc[0] == pd.Timestamp("2026-04-04 03:00", tz="UTC")
    assert ts.iloc[1] == pd.Timestamp("2026-04-05 02:00", tz="UTC")  # 23:00 verano
    assert ts.iloc[2] == pd.Timestamp("2026-04-05 03:00", tz="UTC")  # 23:00 invierno
    assert ts.iloc[3] == pd.Timestamp("2026-09-06 04:00", tz="UTC")  # parte a la 01:00
    assert ts.iloc[4] == pd.Timestamp("2026-09-07 02:00", tz="UTC")  # 23:00 del domingo
    assert ts.is_unique


# ---------------------------------------------------------------- exportaciones web


@pytest.mark.parametrize("name,expected", [
    ("Quillota 220", "QUILLOTA______220"),
    ("QUILLOTA______220", "QUILLOTA______220"),
    ("BA S/E PUERTO MONTT 220KV BP2", "P.MONTT_______220"),
    ("Pan de Azúcar 220", "P.AZUCAR______220"),
    ("Charrúa 220", "CHARRUA_______220"),
    ("Nueva Cardones 220", None),
    ("N.P.AZUCAR____220", None),
    ("CHARRUA.AUX___220", None),
    ("Cardones 110", None),
    ("Polpaico 220", None),
])
def test_match_barra(name, expected):
    assert cmg.match_barra(name) == expected


def test_parser_web_formato_largo():
    df = cmg.parse_web_export(FIX / "web_largo.csv")
    assert list(df.columns) == cmg.HOURLY_COLS
    assert set(df["barra"]) == {"QUILLOTA______220", "P.MONTT_______220"}
    q = df[df["barra"] == "QUILLOTA______220"].set_index("ts_utc")["cmg_usd_mwh"]
    assert q[pd.Timestamp("2026-04-04 03:00", tz="UTC")] == pytest.approx(12.5)  # coma decimal
    assert q[pd.Timestamp("2026-04-05 03:00", tz="UTC")] == pytest.approx(31.0)  # hora 25
    assert (df["fuente"] == "web").all()
    assert df["cmg_usd_mwh"].max() < 99  # toma USD, no CLP; descarta otras barras


def test_parser_web_formato_ancho():
    df = cmg.parse_web_export(FIX / "web_ancho.tsv")
    assert set(df["barra"]) == {"CRUCERO_______220", "CHARRUA_______220"}
    assert len(df) == 4
    assert df["ts_utc"].min() == pd.Timestamp("2024-01-02 03:00", tz="UTC")


def test_parser_web_xlsx(tmp_path):
    p = tmp_path / "cmg_2019.xls"  # Qlik llama .xls a un xlsx
    pd.DataFrame({"Barra": ["Crucero 220"] * 2, "Fecha": ["2019-03-01"] * 2,
                  "Hora": [1, 2], "Costo USD/MWh": [40.0, 41.0]}).to_excel(p, index=False)
    df = cmg.parse_web_export(p)
    assert df["cmg_usd_mwh"].tolist() == [40.0, 41.0]


# ---------------------------------------------------------------- descarga, caché y clave


class FakeResp:
    def __init__(self, status, payload=None):
        self.status_code = status
        self._payload = payload
        self.text = "" if payload is None else json.dumps(payload)

    def json(self):
        return self._payload


def test_descarga_paginada_y_la_clave_no_se_filtra(tmp_path, monkeypatch, caplog):
    monkeypatch.setenv(http.KEY_ENV, KEY)
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    monkeypatch.setattr(cmg.time, "sleep", lambda s: None)
    rows = _rows()
    pages = [rows[:6], rows[6:]]
    calls = []

    def fake_get(url, params=None, timeout=None):
        calls.append(dict(params))
        assert params["user_key"] == KEY
        if len(calls) == 2:  # un 404 transitorio en la página 1
            return FakeResp(404)
        p = params["page"]
        return FakeResp(200, {"totalPages": 2, "page": p, "limit": params["limit"],
                              "data": pages[p]})

    monkeypatch.setattr(http.requests, "get", fake_get)
    caplog.set_level(logging.DEBUG)
    raw, interim = tmp_path / "raw", tmp_path / "interim"
    q = cmg.build_day("online", date(2026, 12, 14), raw_dir=raw, interim_dir=interim)
    assert [c["page"] for c in calls] == [0, 1, 1]
    assert calls[0]["limit"] == cmg.LIMITS[0]
    assert len(q) == 8
    assert (raw / "costo-marginal-online" / "2026-12-14" / "p1.json").exists()
    assert (interim / "cmg_online" / "2026-12-14.parquet").exists()
    assert (interim / "cmg_online" / "hourly" / "2026-12-14.parquet").exists()
    for f in tmp_path.rglob("*"):
        if f.is_file():
            assert KEY.encode() not in f.read_bytes(), f
    assert KEY not in caplog.text
    # segunda vez: todo sale de la caché
    calls.clear()
    cmg.build_day("online", date(2026, 12, 14), raw_dir=raw, interim_dir=interim)
    assert calls == []


def test_build_history_prioriza_web_sobre_v4(tmp_path):
    interim, web = tmp_path / "interim", tmp_path / "web"
    (interim / "cmg_online" / "hourly").mkdir(parents=True)
    web.mkdir()
    q = cmg.parse_v4_rows(_rows())
    cmg.to_hourly(q, "v4_online").to_parquet(interim / "cmg_online" / "hourly" / "d.parquet")
    pd.DataFrame({"Barra": ["Quillota 220"], "Fecha": ["2026-12-14"], "Hora": [1],
                  "USD/MWh": [7.0]}).to_csv(web / "x.csv", index=False)
    hist = cmg.build_history(web, interim)
    assert not hist.duplicated(["barra", "ts_utc"]).any()
    qq = hist[hist["barra"] == "QUILLOTA______220"].iloc[0]
    assert qq["fuente"] == "web" and qq["cmg_usd_mwh"] == 7.0
    assert (interim / "cmg_hourly.parquet").exists()


# ---------------------------------------------------------------- reporte


def _hist(start, hours, barras=("QUILLOTA______220", "CRUCERO_______220")):
    ts = pd.date_range(start, periods=hours, freq="h", tz="UTC")
    parts = [pd.DataFrame({"barra": b, "ts_utc": ts, "cmg_usd_mwh": [0.5, 30.0] * (hours // 2),
                           "n_cuartos": 4, "fuente": "web", "version": "R"}) for b in barras]
    return pd.concat(parts, ignore_index=True)


def test_reporte_desarrollo_tiene_estadisticas():
    md = data_report.build_report(_hist("2023-03-01 03:00", 48))
    assert "% de horas con CMg ≤ 1" in md
    assert "Desacople" in md
    assert "solo integridad" not in md


def test_reporte_2025_en_adelante_solo_integridad():
    df = _hist("2025-03-01 03:00", 48)
    md = data_report.build_report(df)
    assert "solo integridad" in md
    assert "% de horas con CMg ≤ 1" not in md and "|CMg barra" not in md
    # integridad sí se calcula: hueco y negativo
    df = df.drop(index=[5]).copy()
    df.loc[0, "cmg_usd_mwh"] = -1.0
    md = data_report.build_report(df)
    assert "horas faltantes" in md and "CMg < 0" in md


def test_reporte_sin_datos():
    assert "Sin datos" in data_report.build_report(pd.DataFrame())


# ---------------------------------------------------------------- datos reales (opcional)


REAL_DAY = Path("data/interim/bess/cmg_online/2026-12-14.parquet")


@pytest.mark.skipif(not REAL_DAY.exists(), reason="sin el día real descargado")
def test_dia_real_completo():
    q = pd.read_parquet(REAL_DAY)
    cnt = cmg.check_complete(q, date(2026, 12, 14))
    assert cnt == {b: 96 for b in cmg.BARRAS}
    assert q["cmg_usd_mwh"].min() >= 0
