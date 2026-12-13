"""Cliente del SIP del Coordinador: `<recurso>/<version>/findByDate` con paginación completa."""

from __future__ import annotations

import hashlib
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd

from energia.ingest.http import fetch

BASE_URL = "https://sipub.api.coordinador.cl"
RAW_DIR = Path("data/raw/coordinador")
PAGE_SIZE_MAX = 10_000

# Recurso -> (versión, primera página, nombre del parámetro de tamaño de página).
# Medido el 2026-12-13: v3 usa `pageSize`; v4 usa `limit` (el otro se ignora y
# devuelve 10 filas). Ver docs/fuentes.md.
RESOURCES: dict[str, tuple[str, int, str]] = {
    "generacion-real": ("v3", 1, "pageSize"),
    "pronosticos-demanda-corto-plazo": ("v4", 1, "limit"),
    "demanda-neta": ("v4", 1, "limit"),
    "demanda-real-estimada": ("v4", 0, "limit"),
    "costo-marginal-real": ("v4", 0, "limit"),
    "energia-no-suministrada": ("v4", 1, "limit"),
}


def _rows(payload: Any) -> list[dict]:
    if isinstance(payload, dict):
        for k in ("data", "content"):
            if isinstance(payload.get(k), list):
                return payload[k]
        return []
    return payload if isinstance(payload, list) else []


def _total_pages(payload: Any) -> int | None:
    if isinstance(payload, dict):
        tp = payload.get("totalPages")
        return int(tp) if tp is not None else None
    return None


def page_cache_path(resource: str, version: str, start: date, end: date, page: int,
                    limit: int, cache_dir: Path, size_param: str = "limit") -> Path:
    name = f"{resource}_{version}_{start}_{end}_p{page}_{size_param}{limit}.json"
    return Path(cache_dir) / name


def fetch_page(resource: str, version: str, start: date, end: date, page: int,
               limit: int, cache_dir: Path, min_interval_s: float = 3.5,
               size_param: str = "limit") -> Any:
    url = f"{BASE_URL}/{resource}/{version}/findByDate"
    params = {"startDate": str(start), "endDate": str(end), "page": page, size_param: limit}
    path = page_cache_path(resource, version, start, end, page, limit, cache_dir, size_param)
    return fetch(url, params, path, min_interval_s)


def fetch_range(
    resource: str,
    version: str,
    start: date,
    end: date | None = None,
    *,
    limit: int = PAGE_SIZE_MAX,
    first_page: int | None = None,
    size_param: str | None = None,
    max_pages: int = 1000,
    cache_dir: Path | None = None,
    min_interval_s: float = 3.5,
) -> pd.DataFrame:
    """Descarga todas las páginas y devuelve un DataFrame sin filas duplicadas.

    `first_page` depende del recurso (0 o 1; ver docs/fuentes.md). El orden no es estable
    entre páginas, por eso se deduplica por fila completa.
    """
    end = end or start
    _, def_first, def_size = RESOURCES.get(resource, (version, 1, "limit"))
    first_page = def_first if first_page is None else first_page
    size_param = size_param or def_size
    cache_dir = cache_dir or RAW_DIR / resource
    rows: list[dict] = []
    page = first_page
    while page < first_page + max_pages:
        payload = fetch_page(resource, version, start, end, page, limit, cache_dir, min_interval_s,
                              size_param)
        chunk = _rows(payload)
        rows.extend(chunk)
        tp = _total_pages(payload)
        if not chunk or (tp is not None and page - first_page + 1 >= tp) or (
            tp is None and len(chunk) < limit
        ):
            break
        page += 1
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    key = df.astype(str).agg("|".join, axis=1).map(lambda s: hashlib.md5(s.encode()).hexdigest())
    return df.loc[~key.duplicated()].reset_index(drop=True)
