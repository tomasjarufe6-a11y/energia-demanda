"""CMg Definitivo mensual del CEN: parser de bloques, extracción por Range (sin red), unión de
fuentes y reanudación."""

from __future__ import annotations

import io
import json
import random
import re
import zipfile
from pathlib import Path

import pandas as pd
import pytest

from energia.ingest import cmg, cmg_def

FIX = Path(__file__).parents[1] / "fixtures" / "bess"
MINI = FIX / "cmg_def_mini.xlsx"


# --------------------------------------------------------------------------------------------
# Parser
# --------------------------------------------------------------------------------------------


def test_find_blocks_cada_9_columnas():
    hdr = ("Mes", "Día", "Hora", "Barra", "CMg", "USD", "CMg$", None, None) * 3 + ("Mes",)
    assert cmg_def.find_blocks(hdr) == [0, 9, 18, 27]


def test_parse_rows_apila_bloques_y_filtra_barras():
    hdr = ("Mes", "Día", "Hora", "Barra", "CMg", "USD", "CMg$", None, None,
           "Mes", "Día", "Hora", "Barra", "CMg", "USD", "CMg$")
    rows = [("titulo",), hdr,
            (202401, 1, 1, "QUILLOTA______220", 50.0, 900.0, 45.0, None, None,
             202401, 1, 1, "CRUCERO_______220", 60.0, 900.0, 54.0),
            (202401, 1, 2, "OTRA__________220", 1.0, 900.0, 0.9, None, None,
             202401, 1, 2, "CRUCERO_______220", 61.0, 900.0, 54.9),
            (202401, 1, 2, "QUILLOTA______220", 51.0, 900.0, 45.9)]  # fila corta: sin bloque 2
    df = cmg_def.parse_rows(rows)
    assert list(df.columns) == cmg_def.MONTH_COLS
    assert sorted(df["barra"].unique()) == ["CRUCERO_______220", "QUILLOTA______220"]
    assert len(df) == 4
    q = df[df["barra"] == "QUILLOTA______220"]
    assert q["hora"].tolist() == [1, 2] and q["fecha"].unique().tolist() == ["2024-01-01"]
    assert q["id_barra"].iloc[0] == 519 and (df["fuente"] == "cen_def").all()


def test_parse_rows_sin_encabezado_falla():
    with pytest.raises(ValueError):
        cmg_def.parse_rows([(1, 2, 3)])


def test_lector_rapido_igual_a_openpyxl():
    fast = cmg_def.parse_xlsm(MINI, engine="fast")
    ref = cmg_def.parse_xlsm(MINI, engine="openpyxl")
    pd.testing.assert_frame_equal(fast, ref)
    n = fast.groupby("barra").size().to_dict()
    assert n == {"QUILLOTA______220": 48, "CRUCERO_______220": 43, "P.MONTT_______220": 43}
    assert "QUILLOTA______110" not in set(fast["barra"])


def test_parse_index_toma_definitivo_y_no_reliquidacion():
    def item(title: str, href: str) -> str:
        return (f'<span class="informes-estudio-Titulo" title="{title}">{title}</span>'
                f'<span>Fecha</span><a href="{href}">Descargar ZIP</a>')

    html = "".join([
        item("Costo Marginal para Reliquidación Enero 2018", "https://x/u/cmg1801_rel01.zip"),
        item("Costo Marginal Definitivo Enero 2018", "https://x/old/cmg1801_def-2.zip"),
        item("Costo Marginal Preliminar Enero 2018", "https://x/u/cmg1801_pre.zip"),
        item("Costo Marginal Definitivo Septiembre 2018", "https://x/u/cmg1809_def.zip"),
        item("Costo Marginal Definitivo", "https://x/u/cmg_2008_def.zip"),  # sin mes
    ])
    assert cmg_def.parse_index(html) == {
        "2018-01": "https://x/old/cmg1801_def-2.zip",
        "2018-09": "https://x/u/cmg1809_def.zip",
        "2020-08": "https://x/u/cmg_2008_def.zip",
    }


# --------------------------------------------------------------------------------------------
# Extracción por Range con un servidor falso
# --------------------------------------------------------------------------------------------


class _Resp:
    def __init__(self, body: bytes, total: int, a: int, b: int):
        self.status_code = 206
        self.content = body
        self.headers = {"Content-Range": f"bytes {a}-{b}/{total}"}

    def iter_content(self, n: int):
        for i in range(0, len(self.content), n):
            yield self.content[i:i + n]


class FakeSession:
    def __init__(self, blob: bytes):
        self.blob = blob
        self.bytes_served = 0

    def get(self, url, headers=None, timeout=None, stream=False):
        a, b = map(int, re.fullmatch(r"bytes=(\d+)-(\d+)", headers["Range"]).groups())
        body = self.blob[a:b + 1]
        self.bytes_served += len(body)
        return _Resp(body, len(self.blob), a, b)


def _zip(members: dict[str, bytes], method=zipfile.ZIP_DEFLATED) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=method) as z:
        for k, v in members.items():
            z.writestr(k, v, compress_type=method)
    return buf.getvalue()


def test_extrae_solo_el_xlsm(tmp_path):
    payload = MINI.read_bytes()
    big = random.Random(0).randbytes(1_000_000)  # "Centrales marginales": no se baja
    blob = _zip({"cmg2401_def.xlsm": payload, "Centrales.xlsx": big,
                 "Homologación barras cmg_2401_def.xlsx": b"x"})
    s = FakeSession(blob)
    meta = cmg_def.extract_member(s, "https://x/cmg2401_def.zip", tmp_path / "m.xlsm")
    assert (tmp_path / "m.xlsm").read_bytes() == payload
    assert meta["miembro"] == "cmg2401_def.xlsm" and meta["tamano_bytes"] == len(payload)
    assert s.bytes_served < len(blob) // 3


def test_extrae_zip_dentro_de_zip_sin_comprimir(tmp_path):
    payload = MINI.read_bytes()
    inner = _zip({"cmg2012_def.xlsm": payload})
    blob = _zip({"FPen.zip": b"y" * 5000, "cmg2012_def.zip": inner}, method=zipfile.ZIP_STORED)
    meta = cmg_def.extract_member(FakeSession(blob), "https://x/a.zip", tmp_path / "m.xlsm")
    assert (tmp_path / "m.xlsm").read_bytes() == payload
    assert meta["miembro"] == "cmg2012_def.zip/cmg2012_def.xlsm"


# --------------------------------------------------------------------------------------------
# Reanudación
# --------------------------------------------------------------------------------------------


def test_process_month_cachea_meta_y_borra_xlsm(tmp_path):
    raw, out = tmp_path / "raw", tmp_path / "out"
    calls = []

    def extractor(session, url, dest):
        calls.append(url)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(MINI.read_bytes())
        return {"url": url}

    res = cmg_def.process_month("2024-01", "https://x/z.zip", raw, out, session=object(),
                                extractor=extractor)
    assert res["filas"] == 134 and calls == ["https://x/z.zip"]
    assert (out / "2024-01.parquet").exists() and not (raw / "2024-01.xlsm").exists()
    meta = json.loads((raw / "2024-01.xlsm.meta.json").read_text(encoding="utf-8"))
    assert len(meta["sha256"]) == 64 and meta["descargado_el"]

    # xlsm ya en caché (corrida cortada tras bajar): no se vuelve a bajar
    (raw / "2024-01.xlsm").write_bytes(MINI.read_bytes())
    (out / "2024-01.parquet").unlink()
    cmg_def.process_month("2024-01", "https://x/z.zip", raw, out, extractor=extractor)
    assert len(calls) == 1 and (out / "2024-01.parquet").exists()


def test_run_salta_meses_listos(tmp_path, monkeypatch):
    out = tmp_path / "out"
    out.mkdir()
    for m in ("2024-01", "2024-02"):
        (out / f"{m}.parquet").write_bytes(b"")

    def boom(*a, **k):
        raise AssertionError("no debería buscar enlaces")

    monkeypatch.setattr(cmg_def, "discover_links", boom)
    assert cmg_def.run("2024-01", "2024-02", raw_dir=tmp_path / "raw", out_dir=out)["hechos"] == 0
    assert cmg_def.months_between("2018-01", "2024-07")[-1] == "2024-07"
    assert len(cmg_def.months_between("2018-01", "2024-07")) == 79


# --------------------------------------------------------------------------------------------
# Unión de fuentes
# --------------------------------------------------------------------------------------------


def _v2_day(day: str, barra: str, vals: list[float]) -> pd.DataFrame:
    return pd.DataFrame({"barra": barra, "id_barra": cmg.BARRAS[barra]["id_info"],
                         "fecha": day, "hora": range(1, len(vals) + 1), "cmg_usd_mwh": vals,
                         "cmg_clp_kwh": 0.0, "offset": 0})


def test_build_history_def_igual_v2_y_aviso(tmp_path, caplog):
    interim = tmp_path / "interim"
    (interim / "cmg_def").mkdir(parents=True)
    (interim / "cmg_v2").mkdir()
    b = "QUILLOTA______220"
    rows = [("Mes", "Día", "Hora", "Barra", "c", "u", "p")]
    rows += [(202401, d, h, b, float(d * 100 + h), 900.0, 1.0) for d in (1, 2)
             for h in range(1, 25)]
    dfm = cmg_def.parse_rows(rows)
    dfm.to_parquet(interim / "cmg_def" / "2024-01.parquet", index=False)
    vals = [float(200 + h) for h in range(1, 25)]
    vals[4] += 3.0  # una hora distinta → aviso
    _v2_day("2024-01-02", b, vals).to_parquet(interim / "cmg_v2" / "2024-01-02.parquet")
    _v2_day("2024-01-03", b, [7.0] * 24).to_parquet(interim / "cmg_v2" / "2024-01-03.parquet")
    with caplog.at_level("WARNING"):
        hist = cmg.build_history(tmp_path / "noweb", interim)
    assert "difieren en 1 horas" in caplog.text
    assert not hist.duplicated(["barra", "ts_utc"]).any()
    assert len(hist) == 72
    by = hist.groupby(hist["ts_local_inicio"].dt.strftime("%Y-%m-%d"))["fuente"].agg(set)
    assert by.to_dict() == {"2024-01-01": {"cen_def"}, "2024-01-02": {"cen_def"},
                            "2024-01-03": {"v2"}}
    # gana cen_def en el empate: la hora 5 del 2 de enero es 205, no 208
    h5 = hist[(hist["ts_local_inicio"].dt.day == 2) & (hist["ts_local_inicio"].dt.hour == 4)]
    assert h5["cmg_usd_mwh"].iloc[0] == 205.0
