"""Precios de Crucero 220 para `confirm`: recortados al fin de la validación (por omisión).

Lee `data/interim/bess/cmg_hourly.parquet` y escribe `data/interim/bess/crucero_dev.parquet`
(índice `ts_local_inicio`, columna `cmg`), solo hasta `split.VAL_END`. Con `--apertura` (exige la
frase de `BESS_FINAL_TEST`) escribe `crucero_full.parquet` hasta `split.REPLICA_END`.
No calcula estadísticas.
"""

import sys
from datetime import timedelta
from pathlib import Path

import pandas as pd

from energia.bess import split

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "interim" / "bess" / "cmg_hourly.parquet"
OPEN = "--apertura" in sys.argv
if OPEN and not split.final_test_open():
    sys.exit("--apertura exige la frase de la prueba final en BESS_FINAL_TEST")
OUT = ROOT / "data" / "interim" / "bess" / (
    "crucero_full.parquet" if OPEN else "crucero_dev.parquet")
LAST = split.REPLICA_END if OPEN else split.VAL_END
BARRA = "CRUCERO_______220"

h = pd.read_parquet(SRC, columns=["barra", "ts_local_inicio", "cmg_usd_mwh"])
h = h[h["barra"] == BARRA]
ts = pd.to_datetime(h["ts_local_inicio"])
end = pd.Timestamp(LAST + timedelta(days=1), tz=ts.dt.tz)
h = h[ts < end]
out = h.set_index("ts_local_inicio")[["cmg_usd_mwh"]].rename(columns={"cmg_usd_mwh": "cmg"})
out = out.sort_index()
assert out.index.max() < end
out.to_parquet(OUT)
print(f"{OUT}: {len(out)} horas, {out.index.min()} -> {out.index.max()}")
