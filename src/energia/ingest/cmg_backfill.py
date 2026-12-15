"""Carga histórica de CMg v4 (`costo-marginal-real`, cada 15 min) desde 2024-07-15, día a día.

Reanudable: salta los días cuyo parquet ya existe. Tras construir el día comprime sus páginas
crudas con gzip (≈ 43 MB → ≈ 4 MB) para no llenar el disco; el crudo comprimido se conserva.
Solo integridad sobre días protegidos: aquí no se calcula ninguna estadística de precios.
"""

from __future__ import annotations

import argparse
import gzip
import logging
import shutil
from datetime import date, timedelta
from pathlib import Path

from energia.ingest.cmg import INTERIM_DIR, RAW_V4_DIR, build_day, check_complete, page_path

log = logging.getLogger(__name__)


def _gzip_day(resource: str, day: date) -> None:
    d = page_path(resource, day, 0, RAW_V4_DIR).parent
    for f in d.glob("p*.json"):
        with open(f, "rb") as src, gzip.open(f.with_suffix(".json.gz"), "wb") as dst:
            shutil.copyfileobj(src, dst)
        f.unlink()


def backfill(resource: str, start: date, end: date) -> None:
    d = start
    while d <= end:
        out = Path(INTERIM_DIR) / f"cmg_{resource}" / f"{d}.parquet"
        if not out.exists():
            try:
                q = build_day(resource, d)
                log.info("%s %s %s", resource, d, check_complete(q, d))
                _gzip_day(resource, d)
            except Exception as exc:  # noqa: BLE001 - se registra y se sigue
                log.error("%s %s: %s", resource, d, exc)
        d += timedelta(days=1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--resource", default="real", choices=["real", "online"])
    ap.add_argument("--start", default="2024-07-15")
    ap.add_argument("--end", default=str(date.today() - timedelta(days=1)))
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    backfill(a.resource, date.fromisoformat(a.start), date.fromisoformat(a.end))


if __name__ == "__main__":
    main()
