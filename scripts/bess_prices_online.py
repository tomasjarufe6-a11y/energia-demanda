"""CMg EN LÍNEA de Crucero 220 para los rezagos de la corrida confirmatoria (C01, lags=online).

Lee las exportaciones manuales del widget "Costo Marginal en Línea" del CEN
(`data/raw/coordinador/cmg_online_web/*.xlsx|csv|tsv`, frecuencia horaria, las 8 barras), con
`energia.ingest.cmg.parse_web_export`; si no hay, los días de la API v4 bajados por
`scripts/bess_online_api.py` (`data/interim/bess/cmg_online/hourly/`).
Escribe `data/interim/bess/crucero_online.parquet`
(índice `ts_local_inicio`, columna `cmg`). Solo integridad: imprime cobertura, nunca precios.
"""

import sys
from pathlib import Path

import pandas as pd

from energia.ingest.cmg import parse_web_export

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "raw" / "coordinador" / "cmg_online_web"
OUT = ROOT / "data" / "interim" / "bess" / "crucero_online.parquet"
BARRA = "CRUCERO_______220"

API_DIR = ROOT / "data" / "interim" / "bess" / "cmg_online" / "hourly"
files = sorted(f for f in SRC.glob("*") if f.suffix.lower() in {".xlsx", ".xls", ".csv", ".tsv"})
parts = []
if files:
    for f in files:
        d = parse_web_export(f)
        vers = sorted(d["version"].unique())
        if any("defin" in v.lower() for v in vers):
            sys.exit(f"{f.name}: trae versión {vers}; se esperaba la EN LÍNEA")
        parts.append(d[d["barra"] == BARRA])
        print(f"{f.name}: versiones {vers}")
else:  # API v4 (scripts/bess_online_api.py)
    api = sorted(API_DIR.glob("*.parquet"))
    if not api:
        sys.exit(f"no hay exportaciones en {SRC} ni días de la API en {API_DIR}")
    d = pd.concat([pd.read_parquet(f) for f in api], ignore_index=True)
    vers = sorted(d["version"].astype(str).unique())
    if any("defin" in v.lower() or "real" in v.lower() for v in vers):
        sys.exit(f"la API trae versión {vers}; se esperaba la EN LÍNEA")
    print(f"API: {len(api)} días, versiones {vers}")
    parts.append(d[d["barra"] == BARRA])
h = pd.concat(parts).sort_values("descargado_el").drop_duplicates("ts_utc", keep="last")
out = (h.set_index("ts_local_inicio")[["cmg_usd_mwh"]].rename(columns={"cmg_usd_mwh": "cmg"})
       .sort_index())
# Alineación (auditoría pre-apertura, B2): en el tramo de DESARROLLO 2024-11-27 → 2024-12-31,
# el desfase horario que minimiza |en línea − definitivo| debe ser 0. Nada de ≥ 2025.
dev = pd.read_parquet(ROOT / "data" / "interim" / "bess" / "crucero_dev.parquet")["cmg"]
lo = pd.Timestamp("2024-11-27", tz="America/Santiago")
hi = pd.Timestamp("2025-01-01", tz="America/Santiago")
on = out["cmg"][(out.index >= lo) & (out.index < hi)]
de = dev[(dev.index >= lo) & (dev.index < hi)]
if len(on) < 24 * 20:
    sys.exit(f"solo {len(on)} horas en línea en 2024-11-27 → 2024-12-31: no puedo verificar la "
             "alineación")
mae = {}
for k in range(-3, 4):
    shifted = pd.Series(on.to_numpy(), index=on.index + pd.Timedelta(hours=k))
    j = shifted.index.intersection(de.index)
    mae[k] = float((shifted[j] - de[j]).abs().mean())
best = min(mae, key=mae.get)
print("MAE en línea vs definitivo por desfase (h), desarrollo 2024-12:",
      {k: round(v, 2) for k, v in mae.items()})
if best != 0:
    sys.exit(f"el CMg en línea calza mejor con un desfase de {best} h: revisar la convención")
OUT.parent.mkdir(parents=True, exist_ok=True)
out.to_parquet(OUT)
full = pd.date_range(out.index.min(), out.index.max(), freq="h")
print(f"{OUT}: {len(out)} horas, {out.index.min()} -> {out.index.max()}; "
      f"faltan {len(full.difference(out.index))} horas")
