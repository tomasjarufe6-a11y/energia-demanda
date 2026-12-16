"""CMg EN LÍNEA (API v4 `costo-marginal-online`) de las 8 barras, día por día, reanudable.

Para los rezagos de la corrida confirmatoria C01 (lags=online). La API no filtra por barra:
~9 llamadas por día a ≥ 4 s. Reintenta los 403/404/429/5xx aleatorios (documentados en
docs/fuentes.md). Solo integridad: registra horas por barra, nunca precios.

    uv run python scripts/bess_online_api.py [--start 2024-11-27] [--end 2026-11-30]
Estado: data/interim/bess/cmg_online/_estado.jsonl (una línea por día terminado).
"""

import argparse
import json
import logging
import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from energia.ingest.cmg import INTERIM_DIR, build_day, check_complete
from energia.ingest.http import FetchError

STATE = Path(INTERIM_DIR) / "cmg_online" / "_estado.jsonl"
ATTEMPTS = 6


def done_days() -> set[str]:
    if not STATE.exists():
        return set()
    return {json.loads(ln)["dia"] for ln in STATE.read_text(encoding="utf-8").splitlines() if ln}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2024-11-27")
    ap.add_argument("--end", default="2026-11-30")
    a = ap.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(message)s")
    d, end = date.fromisoformat(a.start), date.fromisoformat(a.end)
    done = done_days()
    STATE.parent.mkdir(parents=True, exist_ok=True)
    while d <= end:
        if str(d) in done:
            d += timedelta(days=1)
            continue
        t0, err, cnt = time.time(), None, {}
        for k in range(ATTEMPTS):
            try:
                q = build_day("online", d)
                cnt = check_complete(q, d)
                err = None
                break
            except FetchError as exc:  # 403/404/429 aleatorios: esperar y repetir
                err = str(exc)[-120:]
                time.sleep(20 * (k + 1))
        rec = {"dia": str(d), "ok": err is None, "cuartos_por_barra": cnt, "error": err,
               "segundos": round(time.time() - t0, 1),
               "a_las": pd.Timestamp.now(tz="UTC").isoformat()}
        if err is None:
            with STATE.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        with (STATE.parent / "_intentos.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(f"{d} ok={err is None} min_cuartos={min(cnt.values()) if cnt else 0} "
              f"{rec['segundos']} s", flush=True)
        if err is not None:
            time.sleep(120)  # un día fallido no se marca hecho: se reintenta en la próxima pasada
        d += timedelta(days=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
