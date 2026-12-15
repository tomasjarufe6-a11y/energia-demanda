"""Tests de energia.data.retiros con un caché escrito a mano (y uno opcional con datos reales)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from energia.data import retiros


def _write_page(cache: Path, day: date, page: int, limit: int, total: int, rows: list[dict]):
    name = f"{retiros.RESOURCE}_{retiros.VERSION}_{day}_{day}_p{page}_limit{limit}.json"
    payload = {"data": rows, "totalPages": total, "page": page, "limit": limit}
    (cache / name).write_text(json.dumps(payload), encoding="utf-8")


def _row(fh: str, kwh: float, tipo: str) -> dict:
    return {
        "fecha_hora": fh,
        "medida_kwh": kwh,
        "tipo": tipo,
        "barra": "B",
        "retiro": "X",
        "suministrador": "S",
        "clave_anio_mes": 2412,
        "date_control": "2024-12-01 00:00:00",
    }


@pytest.fixture
def cache(tmp_path: Path) -> Path:
    d0, d1 = date(2024, 12, 7), date(2024, 12, 8)
    # Día anterior: solo la última página (parcial) con la hora 23:00 UTC−4.
    _write_page(
        tmp_path,
        d0,
        1,
        2,
        2,
        [_row("2024-12-07 23:00:00", -1000.0, "R"), _row("2024-12-07 23:00:00", -500.0, "L")],
    )
    rows = []
    for h in range(24):
        fh = f"2024-12-08 {h:02d}:00:00"
        rows += [
            _row(fh, -3000.0 if h == 0 else -2000.0, "R"),
            _row(fh, -1000.0, "L"),
            _row(fh, -400.0, "L_D"),
            _row(fh, -9999.0, "OTRO"),
        ]
    _write_page(tmp_path, d1, 0, 50, 2, rows[:50])
    _write_page(tmp_path, d1, 1, 50, 2, rows[50:])
    # Juego incompleto con otro limit: debe ignorarse.
    _write_page(tmp_path, d1, 0, 10, 10, rows[:10])
    return tmp_path


def test_convencion_local(cache: Path):
    out = retiros.suma_horaria([date(2024, 12, 8)], cache_dir=cache)
    assert len(out) == 24
    assert out["hora_cen"].tolist() == list(range(1, 25))
    # fecha_hora 2024-12-08 00:00 hora local (UTC−3) = 03:00 UTC.
    assert out["ts_utc"].iloc[0] == pd.Timestamp("2024-12-08 03:00", tz="UTC")
    assert out["mwh"].iloc[0] == pytest.approx(4.4)
    assert out["mwh"].iloc[1:].tolist() == pytest.approx([3.4] * 23)


def test_convencion_utc_menos_4(cache: Path):
    out = retiros.suma_horaria([date(2024, 12, 8)], cache_dir=cache, convencion="utc-4")
    assert len(out) == 24
    assert out["hora_cen"].tolist() == list(range(1, 25))
    # Hora local 00–01 (UTC−3) = 03:00 UTC = 2024-12-07 23:00 en UTC−4 fija.
    assert out["ts_utc"].iloc[0] == pd.Timestamp("2024-12-08 03:00", tz="UTC")
    assert out["mwh"].iloc[0] == pytest.approx(1.5)
    assert out["mwh"].iloc[1] == pytest.approx(4.4)
    assert out["mwh"].iloc[2:].tolist() == pytest.approx([3.4] * 22)


def test_convencion_invalida(cache: Path):
    with pytest.raises(ValueError):
        retiros.suma_horaria([date(2024, 12, 8)], cache_dir=cache, convencion="utc")


def test_tipos_y_por_tipo(cache: Path):
    todos = retiros.suma_horaria([date(2024, 12, 8)], tipos=None, cache_dir=cache, por_tipo=True)
    assert todos["mwh"].iloc[5] == pytest.approx(3.4 + 9.999)
    assert todos["L_D"].iloc[5] == pytest.approx(0.4)
    solo_r = retiros.suma_horaria([date(2024, 12, 8)], tipos=["R"], cache_dir=cache)
    assert solo_r["mwh"].iloc[5] == pytest.approx(2.0)


def test_falta_dia_pedido(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        retiros.suma_horaria([date(2024, 12, 8)], cache_dir=tmp_path)


def test_mape_diario():
    real = pd.Series([100.0, 200.0])
    assert retiros.mape_diario(pd.Series([110.0, 180.0]), real) == pytest.approx(10.0)


@pytest.mark.skipif(
    not any(retiros.CACHE_DIR.glob(f"{retiros.RESOURCE}_v4_2024-12-21_2024-12-21_p19_*.json")),
    reason="faltan datos reales de retiros del 2024-12-21",
)
def test_datos_reales_2024_12_21():
    for conv in retiros.CONVENCIONES:
        out = retiros.suma_horaria([date(2024, 12, 21)], convencion=conv)
        assert len(out) == 24
        assert out["mwh"].between(6000, 13000).all()
