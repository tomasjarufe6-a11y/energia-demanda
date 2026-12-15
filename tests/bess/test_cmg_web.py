"""Parser del formato ancho real del widget web y unión de fuentes (web > v2 > CNE)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from energia.ingest import cmg

FIX = Path(__file__).parents[1] / "fixtures" / "bess"


def test_parser_ancho_real():
    df = cmg.parse_web_export(FIX / "web_ancho_real.tsv")
    assert list(df.columns) == cmg.HOURLY_COLS
    assert set(df["barra"]) == set(cmg.BARRAS)
    assert (df["fuente"] == "web").all() and (df["version"] == "Real Definitivo").all()
    # 2 días × 24 filas × 8 barras, menos la hora fantasma del 2024-09-08 (8 filas)
    assert len(df) == 2 * 24 * 8 - 8
    assert not df.duplicated(["barra", "ts_utc"]).any()
    q = df[df["barra"] == "QUILLOTA______220"].set_index("ts_local_inicio")["cmg_usd_mwh"]
    # 2024-09-07 es invierno (UTC−4): hora 0 = 04:00 UTC
    first = df[df["barra"] == "QUILLOTA______220"].iloc[0]
    assert first["ts_utc"] == pd.Timestamp("2024-09-07 04:00", tz="UTC")
    # el 2024-09-08 parte a las 01:00 local (UTC−3) y no queda ningún cero falso
    d8 = q[q.index.date == pd.Timestamp("2024-09-08").date()]
    assert len(d8) == 23 and d8.index[0].hour == 1 and (d8 > 0).all()
    # la serie UTC es continua: 47 horas seguidas
    ts = df[df["barra"] == "QUILLOTA______220"]["ts_utc"]
    assert (ts.diff().dropna() == pd.Timedelta(hours=1)).all()


def test_hora_inicio_dia_de_25_horas_toma_la_primera():
    fecha = pd.Series(["2024-04-06"] * 24)
    ts = cmg.hour_start_to_utc(fecha, pd.Series(range(24)))
    assert ts.notna().all() and ts.is_unique
    # 23:00 del sábado de abril → 1.ª aparición, horario de verano (UTC−3) = 02:00 UTC
    assert ts.iloc[23] == pd.Timestamp("2024-04-07 02:00", tz="UTC")


def _h(fuente: str, horas: int, valor: float, start: str = "2024-07-14 04:00") -> pd.DataFrame:
    ts = pd.date_range(start, periods=horas, freq="h", tz="UTC")
    return pd.DataFrame({"barra": "QUILLOTA______220", "ts_utc": ts,
                         "ts_local_inicio": ts.tz_convert(cmg.TZ_LOCAL), "cmg_usd_mwh": valor,
                         "n_cuartos": pd.array([pd.NA] * horas, dtype="Int64"),
                         "version": "x", "fuente": fuente, "descargado_el": "2026-12-15"})


def test_union_prioriza_web_sobre_v2_y_cne(tmp_path, monkeypatch):
    web = tmp_path / "web"
    web.mkdir()
    (web / "w.tsv").write_text((FIX / "web_ancho_real.tsv").read_text(encoding="utf-8"),
                               encoding="utf-8")
    interim = tmp_path / "interim"
    interim.mkdir()
    sep = pd.Timestamp("2024-09-07 04:00", tz="UTC")
    v2 = _h("v2", 71, 999.0, "2024-09-06 04:00")  # 24 h solo v2 + 48 h que pisa la web
    cne = _h("cne", 95, 555.0, "2024-09-05 04:00")
    cne.to_parquet(interim / cmg.CNE_PATH.name, index=False)
    from energia.ingest import cmg_v2

    monkeypatch.setattr(cmg_v2, "load_hourly", lambda _d: v2)
    hist = cmg.build_history(web, interim)
    q = hist[hist["barra"] == "QUILLOTA______220"].set_index("ts_utc")
    assert not hist.duplicated(["barra", "ts_utc"]).any()
    assert (q.loc[q.index >= sep, "fuente"] == "web").all()
    assert (q.loc[(q.index < sep) & (q.index >= sep - pd.Timedelta(hours=24)), "fuente"]
            == "v2").all()
    assert (q.loc[q.index < sep - pd.Timedelta(hours=24), "fuente"] == "cne").all()
    # la hora fantasma de la web (2024-09-08 00:00 local) no la tapa ninguna otra fuente
    # ni deja un cero: v2 y CNE no llegan ahí y la web la descarta
    assert (hist["cmg_usd_mwh"] > 0).all()
    assert set(hist.columns) >= {"barra", "ts_local_inicio", "ts_utc", "cmg_usd_mwh",
                                 "fuente", "version"}
