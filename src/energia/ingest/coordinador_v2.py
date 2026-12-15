"""Recursos v2 del SIP (`/api/v2/recursos/<recurso>/?fecha=AAAA-MM-DD`), un día por llamada.

Hallazgo del 2026-12-15: los recursos `demanda_sistema_real` y `demanda_programada_sistema`
responden 200 solo con el parámetro `fecha` (con `startDate`/`endDate` devuelven 400
"Debe incluir todos los parámetros obligatorios"). Cada día trae 24 filas
`{fecha, hora (1-24), demanda [MWh]}`. `demanda_sistema_real` tiene datos del 2018-01-01
al 2026-05-13 (ese día, incompleto). Ver docs/fuentes.md.
"""

from __future__ import annotations

import argparse
import json
import logging
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from energia.ingest.http import fetch

BASE_URL = "https://sipub.api.coordinador.cl/api/v2/recursos"
RAW_DIR = Path("data/raw/coordinador/v2")
INTERIM_DIR = Path("data/interim/coordinador")
RESOURCES = ("demanda_sistema_real", "demanda_programada_sistema")

log = logging.getLogger(__name__)


def cache_path(resource: str, day: date, raw_dir: Path = RAW_DIR) -> Path:
    return Path(raw_dir) / resource / f"{day}.json"


def fetch_day(resource: str, day: date, raw_dir: Path = RAW_DIR,
              min_interval_s: float = 4.0) -> list[dict]:
    url = f"{BASE_URL}/{resource}/"
    data = fetch(url, {"fecha": str(day), "limit": 50}, cache_path(resource, day, raw_dir),
                 min_interval_s)
    rows = data.get("results", []) if isinstance(data, dict) else []
    if isinstance(data, dict) and data.get("next"):
        raise RuntimeError(f"{resource} {day}: más de una página ({data.get('count')} filas)")
    return rows


def download(start: date, end: date, resources=RESOURCES, raw_dir: Path = RAW_DIR,
             min_interval_s: float = 4.0) -> None:
    d = start
    while d <= end:
        for r in resources:
            try:
                fetch_day(r, d, raw_dir, min_interval_s)
            except Exception as exc:  # noqa: BLE001 - se registra y se sigue
                log.error("%s %s: %s", r, d, exc)
        d += timedelta(days=1)


def to_frame(resource: str, raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    """Une el caché de un recurso. Columnas: fecha_local, hora_cen (1-24), demanda_mwh."""
    rows = []
    for f in sorted((Path(raw_dir) / resource).glob("*.json")):
        data = json.loads(f.read_text(encoding="utf-8"))
        rows += data.get("results", []) if isinstance(data, dict) else data
    df = pd.DataFrame(rows, columns=["fecha", "hora", "demanda"])
    df = df.rename(columns={"fecha": "fecha_local", "hora": "hora_cen", "demanda": "demanda_mwh"})
    df["fecha_local"] = pd.to_datetime(df["fecha_local"])
    return df.sort_values(["fecha_local", "hora_cen"]).reset_index(drop=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2018-01-01")
    ap.add_argument("--end", default=str(date.today()))
    ap.add_argument("--interval", type=float, default=4.0)
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO)
    download(date.fromisoformat(a.start), date.fromisoformat(a.end), min_interval_s=a.interval)
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    for r in RESOURCES:
        to_frame(r).to_parquet(INTERIM_DIR / f"{r}_v2.parquet", index=False)


if __name__ == "__main__":
    main()
