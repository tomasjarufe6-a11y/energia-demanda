"""Precios de desarrollo de Crucero 220 para `confirm prepare`: recortados al fin de la validación.

Lee `data/interim/bess/cmg_hourly.parquet` y escribe `data/interim/bess/crucero_dev.parquet`
(índice `ts_local_inicio`, columna `cmg`), solo hasta `split.VAL_END`. No calcula estadísticas.
"""

from datetime import timedelta
from pathlib import Path

import pandas as pd

from energia.bess import split

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "interim" / "bess" / "cmg_hourly.parquet"
OUT = ROOT / "data" / "interim" / "bess" / "crucero_dev.parquet"
BARRA = "CRUCERO_______220"

h = pd.read_parquet(SRC, columns=["barra", "ts_local_inicio", "cmg_usd_mwh"])
h = h[h["barra"] == BARRA]
ts = pd.to_datetime(h["ts_local_inicio"])
end = pd.Timestamp(split.VAL_END + timedelta(days=1), tz=ts.dt.tz)
h = h[ts < end]
out = h.set_index("ts_local_inicio")[["cmg_usd_mwh"]].rename(columns={"cmg_usd_mwh": "cmg"})
out = out.sort_index()
assert out.index.max() < end
out.to_parquet(OUT)
print(f"{OUT}: {len(out)} horas, {out.index.min()} -> {out.index.max()}")
