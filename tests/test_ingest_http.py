"""Pruebas de energia.ingest.http sin red: requests simulado."""

import json

import pytest
import requests

from energia.ingest import http

KEY = "SECRETO-1234567890abcdef"
URL = "https://ejemplo.test/recurso/v4/findByDate"


class FakeResp:
    def __init__(self, status, payload=None):
        self.status_code = status
        self._payload = payload

    def json(self):
        if self._payload is None:
            raise ValueError("no json")
        return self._payload


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch):
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    monkeypatch.setattr(http, "_last_call", 0.0)


def _patch(monkeypatch, responses):
    calls = []

    def fake_get(url, params=None, timeout=None):
        calls.append((url, dict(params)))
        r = responses[min(len(calls) - 1, len(responses) - 1)]
        if isinstance(r, Exception):
            raise r
        return r

    monkeypatch.setattr(http.requests, "get", fake_get)
    return calls


def test_cache_evita_segunda_llamada(monkeypatch, tmp_path):
    calls = _patch(monkeypatch, [FakeResp(200, {"data": [1]})])
    p = tmp_path / "a.json"
    assert http.fetch(URL, {"page": 1}, p, key=KEY) == {"data": [1]}
    assert http.fetch(URL, {"page": 1}, p, key=KEY) == {"data": [1]}
    assert len(calls) == 1
    meta = json.loads((tmp_path / "a.json.meta.json").read_text(encoding="utf-8"))
    assert meta["status"] == 200 and meta["descargado_el"].endswith("+00:00")


def test_clave_nunca_en_disco(monkeypatch, tmp_path):
    calls = _patch(monkeypatch, [FakeResp(200, {"data": []})])
    p = tmp_path / "b.json"
    http.fetch(URL, {"page": 1, "user_key": KEY}, p, key=KEY)
    assert calls[0][1]["user_key"] == KEY  # sí viaja en la solicitud
    for f in tmp_path.iterdir():
        assert KEY not in f.name
        assert KEY not in f.read_text(encoding="utf-8")


def test_clave_enmascarada_en_excepciones(monkeypatch, tmp_path):
    err = requests.ConnectionError(f"fallo en {URL}?user_key={KEY}&page=1")
    _patch(monkeypatch, [err])
    with pytest.raises(http.FetchError) as ei:
        http.fetch(URL, {}, tmp_path / "c.json", key=KEY)
    assert KEY not in str(ei.value)
    assert KEY not in repr(ei.value)
    assert KEY not in "".join(f.name for f in tmp_path.iterdir())


def test_reintentos_y_exito(monkeypatch, tmp_path):
    calls = _patch(
        monkeypatch,
        [FakeResp(429), FakeResp(502), FakeResp(403), FakeResp(200, {"data": [2]})],
    )
    assert http.fetch(URL, {}, tmp_path / "d.json", key=KEY) == {"data": [2]}
    assert len(calls) == 4


def test_maximo_cinco_intentos(monkeypatch, tmp_path):
    calls = _patch(monkeypatch, [FakeResp(503)])
    with pytest.raises(http.FetchError) as ei:
        http.fetch(URL, {}, tmp_path / "e.json", key=KEY)
    assert len(calls) == 5 and ei.value.status == 503
    assert not (tmp_path / "e.json").exists()


def test_404_no_reintenta(monkeypatch, tmp_path):
    calls = _patch(monkeypatch, [FakeResp(404)])
    with pytest.raises(http.FetchError):
        http.fetch(URL, {}, tmp_path / "f.json", key=KEY)
    assert len(calls) == 1


def test_pausa_minima(monkeypatch, tmp_path):
    esperas = []
    monkeypatch.setattr(http.time, "sleep", esperas.append)
    _patch(monkeypatch, [FakeResp(200, {"data": []})])
    http.fetch(URL, {"p": 1}, tmp_path / "g1.json", key=KEY)
    http.fetch(URL, {"p": 2}, tmp_path / "g2.json", key=KEY)
    assert esperas and 0 < esperas[-1] <= 3.5


def test_paginacion_deduplica(monkeypatch, tmp_path):
    from datetime import date

    from energia.ingest import coordinador

    pages = {
        1: {"data": [{"a": 1}, {"a": 2}], "totalPages": 2},
        2: {"data": [{"a": 2}, {"a": 3}], "totalPages": 2},
    }
    monkeypatch.setattr(
        coordinador, "fetch",
        lambda url, params, path, min_interval_s: pages[params["page"]],
    )
    df = coordinador.fetch_range("x", "v4", date(2025, 1, 1), limit=2, cache_dir=tmp_path)
    assert sorted(df["a"]) == [1, 2, 3]


def test_cached_payload_never_contains_key(tmp_path, monkeypatch):
    """La API v2 repite la query con la clave en `next`: el caché debe enmascararla."""
    import json as _json

    from energia.ingest import http as _http

    secret = "CLAVE-SECRETA-123"

    class _Resp:
        status_code = 200

        def json(self):
            return {"count": 2, "next": f"http://x/?fecha=2020-01-01&user_key={secret}",
                    "results": [1]}

    monkeypatch.setattr(_http.requests, "get", lambda *a, **k: _Resp())
    monkeypatch.setattr(_http, "_wait", lambda *_: None)
    path = tmp_path / "p.json"
    _http.fetch("http://x/", {"fecha": "2020-01-01"}, path, 0, key=secret)
    assert secret not in path.read_text(encoding="utf-8")
    assert _json.loads(path.read_text(encoding="utf-8"))["results"] == [1]
