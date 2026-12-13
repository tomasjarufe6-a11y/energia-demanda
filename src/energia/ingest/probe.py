"""Sondeo de recursos del Coordinador: `uv run python -m energia.ingest.probe`.

Pide pocos días por recurso con tamaño de página 1 (así `totalPages` = filas del día) y guarda
los crudos en data/raw/coordinador/probe/. Máximo MAX_CALLS llamadas a la red.
"""

from __future__ import annotations

import json
from pathlib import Path

from energia.ingest.coordinador import BASE_URL, RESOURCES
from energia.ingest.http import FetchError, fetch, get_key, mask

PROBE_DIR = Path("data/raw/coordinador/probe")
MAX_CALLS = 80
DAYS = ["2018-06-15", "2020-06-15", "2022-06-15", "2024-06-15", "2025-10-15",
        "2026-05-15", "2026-12-01", "2026-12-12"]
LATE_DAYS = ["2026-12-11", "2026-12-09", "2026-12-05", "2026-11-25"]
LEGACY_DAYS = ["2018-06-15", "2026-05-15", "2026-12-01"]

V2 = f"{BASE_URL}/api/v2/recursos"
V1 = "https://sipub.coordinador.cl/api/v1/recursos/demandasistemareal"
# (nombre, url, params base según estilo)
LEGACY = [
    ("v3 demanda-programada", f"{BASE_URL}/demanda-programada/v3/findByDate", "new", 1),
    ("v2 demanda_sistema_real", f"{V2}/demanda_sistema_real/", "v2", 0),
    ("v2 demanda_programada_sistema", f"{V2}/demanda_programada_sistema/", "v2", 0),
    ("v1 demandasistemareal", V1, "v2", 0),
]

_calls = 0


def _probe(name: str, url: str, params: dict, day: str, results: list, first_page: int) -> dict:
    global _calls
    safe = name.replace(" ", "_").replace("/", "_")
    path = PROBE_DIR / f"{safe}_{day}.json"
    if not path.exists():
        if _calls >= MAX_CALLS:
            return {"recurso": name, "dia": day, "estado": "omitido (tope de llamadas)"}
        _calls += 1
    rec: dict = {"recurso": name, "dia": day}
    try:
        data = fetch(url, params, path, min_interval_s=3.5)
    except FetchError as exc:
        rec.update(estado="error", status=exc.status, detalle=mask(exc))
    else:
        rows = []
        if isinstance(data, dict):
            rows = data.get("data") or data.get("content") or []
            tp = data.get("totalPages", data.get("totalElements", data.get("count")))
            ps = data.get("pageSize") or data.get("limit") or 1
            rec["filas_dia"] = tp * ps if isinstance(tp, int) else tp
            rec["claves_respuesta"] = sorted(k for k in data if k not in ("data", "content"))
        elif isinstance(data, list):
            rows = data
        rec.update(estado="ok", con_datos=bool(rows), columnas=sorted(rows[0]) if rows else [])
    results.append(rec)
    return rec


def run() -> list[dict]:
    PROBE_DIR.mkdir(parents=True, exist_ok=True)
    get_key()  # falla pronto si no hay clave
    results: list[dict] = []
    for res, (ver, first, size) in RESOURCES.items():
        url = f"{BASE_URL}/{res}/{ver}/findByDate"
        name = f"{res} {ver}"
        last_ok = None
        for day in DAYS:
            p = {"startDate": day, "endDate": day, "page": first, size: 1}
            r = _probe(name, url, p, day, results, first)
            if r.get("con_datos"):
                last_ok = day
        if last_ok != DAYS[-1]:
            for day in LATE_DAYS:
                p = {"startDate": day, "endDate": day, "page": first, size: 1}
                r = _probe(name, url, p, day, results, first)
                if r.get("con_datos"):
                    break
    for name, url, style, first in LEGACY:
        for day in LEGACY_DAYS:
            if style == "new":
                p = {"startDate": day, "endDate": day, "page": first, "pageSize": 1}
            else:
                p = {"fecha__gte": day, "fecha__lte": day, "limit": 1, "offset": 0}
            _probe(name, url, p, day, results, first)
    (PROBE_DIR / "_resumen.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    return results


if __name__ == "__main__":
    out = run()
    for r in out:
        cols = len(r.get("columnas", []))
        print(r["recurso"], r["dia"], r.get("estado"), r.get("status", ""),
              "filas_dia=", r.get("filas_dia"), "cols=", cols)
    print("llamadas a la red:", _calls)
