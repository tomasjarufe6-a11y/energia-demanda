"""Búsqueda de bloques en la API v2 de CMg con una API falsa (sin red) y horas v2 → UTC."""

from __future__ import annotations

import random
from datetime import date

import pandas as pd
import pytest

from energia.ingest import cmg_v2

TARGETS = sorted(cmg_v2.IDS)


def _fake_day(extra_ids: list[int], hours: int = 24, drop: int | None = None,
              seed: int = 0) -> list[dict]:
    """Filas ordenadas por id de barra, `hours` filas seguidas por barra."""
    rng = random.Random(seed)
    ids = set(extra_ids) | set(TARGETS)
    if drop is not None:
        ids.discard(drop)
    rows = []
    for bid in sorted(ids):
        for h in range(1, hours + 1):
            rows.append({"fecha": "2024-07-14", "hora": h, "barra": bid,
                         "costo_en_dolares": round(rng.uniform(0, 100), 3),
                         "costo_en_pesos": 0.0, "barra_referencia": 519})
    return rows


class FakeApi:
    def __init__(self, rows: list[dict]):
        self.rows = rows
        self.calls: list[tuple[int, int]] = []

    def __call__(self, offset: int, limit: int) -> dict:
        assert limit <= 100
        self.calls.append((offset, limit))
        return {"count": len(self.rows), "results": self.rows[offset:offset + limit]}


def _universe(n: int = 1100, seed: int = 1) -> list[int]:
    rng = random.Random(seed)
    pool = [i for i in range(1, 2800) if i not in cmg_v2.IDS]
    return rng.sample(pool, n - len(TARGETS))


def _check(api: FakeApi, idx, found, hours=24):
    assert set(found) <= set(TARGETS)
    for bid, (a, b) in found.items():
        assert b - a + 1 == hours
        assert all(api.rows[o]["barra"] == bid for o in range(a, b + 1))
        assert a == 0 or api.rows[a - 1]["barra"] != bid
        assert b == len(api.rows) - 1 or api.rows[b + 1]["barra"] != bid


def test_sin_conjetura_encuentra_las_8_barras():
    api = FakeApi(_fake_day(_universe()))
    idx, found = cmg_v2.locate_blocks(api, TARGETS)
    assert set(found) == set(TARGETS)
    _check(api, idx, found)
    assert idx.calls <= 60


def test_conjetura_exacta_cuesta_a_lo_sumo_una_llamada_por_barra():
    api = FakeApi(_fake_day(_universe()))
    _, found = cmg_v2.locate_blocks(api, TARGETS)
    guesses = {b: v[0] for b, v in found.items()}
    api2 = FakeApi(api.rows)
    idx, found2 = cmg_v2.locate_blocks(api2, TARGETS, guesses)
    assert found2 == found
    assert idx.calls <= len(TARGETS)


@pytest.mark.parametrize("shift_ids", [[1], [1, 2, 3], [2000], [470, 471, 472, 473, 474]])
def test_conjetura_corrida_se_corrige(shift_ids):
    base = [i for i in _universe() if i not in shift_ids]
    api = FakeApi(_fake_day(base))
    _, found = cmg_v2.locate_blocks(api, TARGETS)
    guesses = {b: v[0] for b, v in found.items()}
    api2 = FakeApi(_fake_day(base + shift_ids))  # barras nuevas: bloques corridos
    idx, found2 = cmg_v2.locate_blocks(api2, TARGETS, guesses)
    assert set(found2) == set(TARGETS)
    _check(api2, idx, found2)
    assert idx.calls <= 3 * len(TARGETS)


def test_barra_ausente_no_aparece():
    api = FakeApi(_fake_day(_universe(), drop=2373))
    idx, found = cmg_v2.locate_blocks(api, TARGETS)
    assert 2373 not in found and len(found) == 7
    _check(api, idx, found)


def test_dia_de_25_horas():
    api = FakeApi(_fake_day(_universe(), hours=25))
    idx, found = cmg_v2.locate_blocks(api, TARGETS)
    _check(api, idx, found, hours=25)


def test_orden_roto_falla():
    rows = _fake_day(_universe())
    rows[5], rows[60] = rows[60], rows[5]
    rows[5]["barra"], rows[60]["barra"] = 2799, 1
    with pytest.raises(cmg_v2.LocateError):
        cmg_v2.locate_blocks(FakeApi(rows), TARGETS)


def test_day_frame_y_horario():
    api = FakeApi(_fake_day(_universe()))
    idx, found = cmg_v2.locate_blocks(api, TARGETS)
    df = cmg_v2.day_frame(idx, found, date(2024, 7, 14))
    assert len(df) == 8 * 24 and set(df["barra"]) == set(cmg_v2.IDS.values())
    h = cmg_v2.to_hourly(df)
    assert (h["fuente"] == "v2").all() and len(h) == 8 * 24
    # 2024-07-14 es invierno (UTC−4): hora 1 = 00:00 local = 04:00 UTC
    assert h["ts_utc"].min() == pd.Timestamp("2024-07-14 04:00", tz="UTC")


def _v2(fecha: str, horas: list[int]) -> pd.DataFrame:
    return pd.DataFrame({"barra": "QUILLOTA______220", "id_barra": 519, "fecha": fecha,
                         "hora": horas, "cmg_usd_mwh": [float(h) for h in horas],
                         "cmg_clp_kwh": 0.0, "offset": 0})


def test_horas_v2_dia_de_23_horas_descarta_fantasma():
    # 2023-09-03: el reloj salta de 00:00 a 01:00 (23 h)
    h = cmg_v2.to_hourly(_v2("2023-09-03", list(range(1, 25))))
    assert len(h) == 23 and 1.0 not in set(h["cmg_usd_mwh"])
    assert h["ts_utc"].is_unique
    assert h.iloc[0]["ts_local_inicio"].hour == 1


def test_horas_v2_dia_de_25_horas():
    # 2024-04-06: 23:00–23:59 se repite (25 h)
    h = cmg_v2.to_hourly(_v2("2024-04-06", list(range(1, 26))))
    assert len(h) == 25 and h["ts_utc"].is_unique
    assert (h["ts_utc"].diff().dropna() == pd.Timedelta(hours=1)).all()


def test_strip_quita_next_y_previous():
    d = cmg_v2._strip({"count": 1, "next": "x?user_key=abc", "previous": None, "results": []})
    assert "next" not in d and "previous" not in d
