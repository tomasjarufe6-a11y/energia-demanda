"""Vivo del Proyecto C (`energia.bess.live`) con fixtures sintéticos, sin red."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from energia.bess import live, split
from energia.bess.backtest import synthetic_series
from energia.bess.battery import REFERENCE
from energia.bess.contracts import TZ, day_index
from energia.bess.optimizer import margin
from energia.ingest import cmg

FIRST = date(2026, 10, 1)
LAST = date(2027, 1, 31)
D = date(2026, 12, 18)  # día operativo "live"


def _hourly(kind: str) -> pd.DataFrame:
    parts = []
    for i, barra in enumerate(cmg.BARRAS):
        s = synthetic_series(FIRST, LAST, seed=10 + i)
        if kind == "real":  # el real difiere del en línea
            s = s * 1.07 + 1.3
        parts.append(pd.DataFrame({
            "barra": barra,
            "ts_local_inicio": s.index,
            "ts_utc": s.index.tz_convert("UTC"),
            "cmg_usd_mwh": s.to_numpy(),
            "n_cuartos": 4,
            "version": "REAL-DEF" if kind == "real" else "ONLINE",
            "fuente": f"v4_{kind}",
            "descargado_el": "2026-12-15T00:00:00+00:00",
        }))
    df = pd.concat(parts, ignore_index=True)
    df["n_cuartos"] = df["n_cuartos"].astype("Int64")
    return df[cmg.HOURLY_COLS]


HOURLY = {k: _hourly(k) for k in live.KINDS}


def _day(kind: str, d: date) -> pd.DataFrame:
    df = HOURLY[kind]
    return df[df["ts_local_inicio"].dt.date == d]


class FakeAPI:
    """Sirve días de la fixture y registra las llamadas (kind, día)."""

    def __init__(self):
        self.calls: list[tuple[str, date]] = []
        self.probes: list[date] = []
        self.real_ok = True

    def fetch(self, kind: str, d: date) -> pd.DataFrame:
        self.calls.append((kind, d))
        return _day(kind, d)

    def ready(self, d: date) -> bool:
        self.probes.append(d)
        return self.real_ok


def _local(y, m, dd, hh, mi=0) -> datetime:
    return datetime(y, m, dd, hh, mi, tzinfo=TZ)


@pytest.fixture
def store(tmp_path) -> live.Store:
    return live.Store(tmp_path / "store")


@pytest.fixture
def full_store(store) -> live.Store:
    """Almacén con el en línea completo hasta D−2 (lo que sabe el bot en la compuerta)."""
    df = HOURLY["online"]
    store.upsert("online", df[df["ts_local_inicio"].dt.date <= D - timedelta(days=2)])
    return store


def _plan(store, out, now, api=None):
    api = api or FakeAPI()
    return live.plan(now=now, store=store, out_dir=out, fetcher=api.fetch), api


# ---------------------------------------------------------------- compuerta y sello


def test_plan_antes_de_la_compuerta_sella(full_store, tmp_path):
    out = tmp_path / "pred"
    res, api = _plan(full_store, out, _local(2026, 12, 17, 6, 7))
    assert res["estado"] == "sellado" and res["dia"] == str(D)
    doc = json.loads((out / f"{D}.json").read_text(encoding="utf-8"))
    assert doc["tardio"] is False and doc["antes_de_compuerta"] is True
    assert doc["compuerta"] == "2026-12-17T08:00:00-03:00"
    assert doc["emitido_el"] == "2026-12-17T09:07:00Z"
    assert set(doc["estrategias"]) == {"S3(k=4)", "S2", "S1b"}
    for by_barra in doc["estrategias"].values():
        assert set(by_barra) == set(cmg.BARRAS)
        for e in by_barra.values():
            assert len(e["carga_mw"]) == len(day_index(D)) == len(e["descarga_mw"])
    assert doc["codigo"]["modules_sha256"] and doc["codigo"]["live_sha256"]
    assert api.calls == []  # el almacén ya estaba completo: cero llamadas


def test_plan_despues_de_la_compuerta_es_tardio(full_store, tmp_path):
    out = tmp_path / "pred"
    res, _ = _plan(full_store, out, _local(2026, 12, 17, 8, 0))
    assert res["estado"] == "tardio"
    doc = json.loads((out / f"{D}.json").read_text(encoding="utf-8"))
    assert doc["tardio"] is True and doc["antes_de_compuerta"] is False


def test_respaldo_no_re_sella(full_store, tmp_path):
    out = tmp_path / "pred"
    _plan(full_store, out, _local(2026, 12, 17, 6, 7))
    before = (out / f"{D}.json").read_bytes()
    api = FakeAPI()
    res, _ = _plan(full_store, out, _local(2026, 12, 17, 7, 37), api)  # cron de respaldo
    assert res["estado"] == "ya_existe" and res["tardio"] is False
    res, _ = _plan(full_store, out, _local(2026, 12, 17, 9, 0), api)  # ni después de la compuerta
    assert res["estado"] == "ya_existe"
    assert (out / f"{D}.json").read_bytes() == before
    assert api.calls == []


def test_dry_run_no_escribe(full_store, tmp_path):
    out = tmp_path / "pred"
    res = live.plan(now=_local(2026, 12, 17, 6, 7), store=full_store, out_dir=out,
                    fetcher=FakeAPI().fetch, dry_run=True)
    assert res["estado"] == "sellado" and not (out / f"{D}.json").exists()


def test_now_simulado_exige_dry_run():
    with pytest.raises(SystemExit):
        live.main(["plan", "--now", "2026-12-17T06:07:00-03:00"])


# ---------------------------------------------------------------- relleno del almacén


def test_relleno_solo_hasta_D_menos_2_y_35_dias(store, tmp_path):
    res, api = _plan(store, tmp_path / "pred", _local(2026, 12, 17, 6, 7))
    days = [d for _, d in api.calls]
    assert {k for k, _ in api.calls} == {"online"}
    assert max(days) == D - timedelta(days=2)  # nunca D−1 ni posterior
    assert min(days) == D - timedelta(days=2 + live.BACKFILL_DAYS - 1)
    assert len(days) == live.BACKFILL_DAYS
    assert res["estado"] == "sellado"
    assert all(store.day_complete("online", d) for d in days)


def test_relleno_se_corta_sin_presupuesto(store, tmp_path):
    api = FakeAPI()

    def limited(kind, d):
        if len(api.calls) >= 3:
            raise live.BudgetExhausted("tope")
        return api.fetch(kind, d)

    res = live.plan(now=_local(2026, 12, 17, 6, 7), store=store, out_dir=tmp_path / "p",
                    fetcher=limited, dry_run=True)
    assert res["relleno"]["bajados"] == [str(D - timedelta(days=i)) for i in (2, 3, 4)]
    assert len(res["relleno"]["faltan"]) == live.BACKFILL_DAYS - 3
    assert res["relleno"]["corte"] == ["presupuesto"]


def test_presupuesto_cuenta_llamadas_http(monkeypatch):
    class Resp:
        status_code = 500

    calls = []
    monkeypatch.setattr(live.http.requests, "get", lambda *a, **k: calls.append(1) or Resp())
    b = live.CallBudget(2)
    with b.active():
        live.http.requests.get("x")
        live.http.requests.get("x")
        with pytest.raises(live.BudgetExhausted):
            live.http.requests.get("x")
    assert b.used == 2 and len(calls) == 2
    import requests

    assert live.http.requests is requests  # se restaura al salir


# ---------------------------------------------------------------- sin precios de terceros


def _numeric_lists(obj):
    if isinstance(obj, dict):
        for v in obj.values():
            yield from _numeric_lists(v)
    elif isinstance(obj, list):
        if obj and all(isinstance(x, (int, float)) for x in obj):
            yield obj
        else:
            for v in obj:
                yield from _numeric_lists(v)


def test_sello_no_contiene_cmg_pasados(full_store, tmp_path):
    out = tmp_path / "pred"
    _plan(full_store, out, _local(2026, 12, 17, 6, 7))
    doc = json.loads((out / f"{D}.json").read_text(encoding="utf-8"))
    assert all(e["precio_pronosticado_usd_mwh"] is None for e in doc["estrategias"]["S2"].values())
    lists = [np.round(np.asarray(x, float), 2) for x in _numeric_lists(doc)]
    past = pd.concat([HOURLY["online"], HOURLY["real"]])
    past = past[past["ts_local_inicio"].dt.date < D]
    for (_, _), g in past.groupby(["barra", past["ts_local_inicio"].dt.date]):
        day = np.round(g["cmg_usd_mwh"].to_numpy(float), 2)
        for arr in lists:
            if len(arr) < len(day):
                continue
            win = np.lib.stride_tricks.sliding_window_view(arr, len(day))
            assert not (win == day).all(axis=1).any(), "el sello repite un día de CMg crudo"
    text = json.dumps(doc)
    assert "cmg_usd_mwh" not in text


# ---------------------------------------------------------------- liquidación


def _seal(store, out):
    res, _ = _plan(store, out, _local(2026, 12, 17, 6, 7))
    return json.loads(Path(res["ruta"]).read_text(encoding="utf-8"))


def _expected(plan_doc, kind, barra, name):
    p = _day(kind, D)
    p = p[p["barra"] == barra].sort_values("ts_utc")["cmg_usd_mwh"].to_numpy(float)
    e = plan_doc["estrategias"][name][barra]
    return margin(p, e["carga_mw"], e["descarga_mw"], REFERENCE)


def test_liquidacion_en_linea_y_luego_real(full_store, tmp_path):
    out = tmp_path / "pred"
    plan_doc = _seal(full_store, out)
    api = FakeAPI()
    kw = dict(store=full_store, pred_dir=out, fetcher=api.fetch, real_ready=api.ready)

    rep = live.settle(now=_local(2026, 12, 19, 11, 17), **kw)  # D+1
    assert rep["provisoria"] == [str(D)]
    assert api.calls == [("online", D)] and api.probes == []  # todavía no se busca el real
    s = json.loads((out / "settled" / f"{D}.json").read_text(encoding="utf-8"))
    assert s["tipo"] == "provisoria" and s["fuente_precios"].startswith("costo-marginal-online")
    b = "CRUCERO_______220"
    assert s["barras"][b]["estrategias"]["S2"]["margen_usd"] == pytest.approx(
        _expected(plan_doc, "online", b, "S2"), abs=0.01)
    techo = s["barras"][b]["techo_usd"]
    assert all(v["margen_usd"] <= techo + 1e-6
               for v in s["barras"][b]["estrategias"].values())

    rep = live.settle(now=_local(2026, 12, 25, 11, 17), **kw)  # sin real aún: nada cambia
    assert rep["sin_cambio"] == [str(D)] and api.probes == []

    rep = live.settle(now=_local(2027, 1, 6, 11, 17), **kw)  # D+19: definitiva
    assert rep["definitiva"] == [str(D)] and api.probes == [D]
    s = json.loads((out / "settled" / f"{D}.json").read_text(encoding="utf-8"))
    assert s["tipo"] == "definitiva" and s["versiones"] == ["REAL-DEF"]
    m_real = s["barras"][b]["estrategias"]["S3(k=4)"]["margen_usd"]
    assert m_real == pytest.approx(_expected(plan_doc, "real", b, "S3(k=4)"), abs=0.01)
    assert m_real != pytest.approx(_expected(plan_doc, "online", b, "S3(k=4)"), abs=0.01)

    n = len(api.calls)
    rep = live.settle(now=_local(2027, 1, 7, 11, 17), **kw)  # definitiva: no se toca más
    assert len(api.calls) == n and rep["definitiva"] == []


def test_plan_tardio_se_liquida_con_S3(full_store, tmp_path):
    out = tmp_path / "pred"
    _plan(full_store, out, _local(2026, 12, 17, 9, 30))
    api = FakeAPI()
    live.settle(store=full_store, pred_dir=out, fetcher=api.fetch, real_ready=api.ready,
                now=_local(2026, 12, 19, 11, 17))
    s = json.loads((out / "settled" / f"{D}.json").read_text(encoding="utf-8"))
    assert s["sellado"] is False
    for v in s["barras"].values():
        s3 = v["estrategias"]["S3(k=4)"]["margen_usd"]
        for e in v["estrategias"].values():
            assert e["liquidado_con"] == "S3(k=4)" and e["margen_usd"] == s3


def test_liquidacion_respeta_check_scored_day(full_store, tmp_path, monkeypatch):
    out = tmp_path / "pred"
    _seal(full_store, out)
    gap = date(2026, 12, 10)  # tramo "gap": protegido
    assert split.segment(gap) == "gap"
    (out / f"{gap}.json").write_text((out / f"{D}.json").read_text(encoding="utf-8"),
                                     encoding="utf-8")
    seen = []
    real_check = split.check_scored_day
    monkeypatch.setattr(split, "check_scored_day", lambda d: seen.append(d) or real_check(d))
    api = FakeAPI()
    rep = live.settle(store=full_store, pred_dir=out, fetcher=api.fetch, real_ready=api.ready,
                      now=_local(2026, 12, 19, 11, 17))
    assert rep["bloqueado"] == [str(gap)] and rep["provisoria"] == [str(D)]
    assert not (out / "settled" / f"{gap}.json").exists()
    assert gap in seen and D in seen
    assert all(d != gap for _, d in api.calls)


def test_soc_se_encadena_con_lo_ejecutado(full_store, tmp_path):
    out = tmp_path / "pred"
    prev = _seal(full_store, out)
    full_store.upsert("online", _day("online", D - timedelta(days=1)))
    res, _ = _plan(full_store, out, _local(2026, 12, 18, 6, 7))
    doc = res["doc"]
    for name, by_barra in doc["estrategias"].items():
        for barra, e in by_barra.items():
            assert e["soc_inicial_mwh"] == prev["estrategias"][name][barra]["soc_final_mwh"]


def test_protected_window_detection():
    from datetime import date as _d

    from energia.bess.live import _uses_protected_prices

    assert _uses_protected_prices(_d(2026, 12, 16))
    assert not _uses_protected_prices(_d(2028, 6, 1))
