"""Referencia propia: MAPE mensual del pronóstico oficial del Coordinador (data/reference)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

CSV_PATH = Path(__file__).resolve().parents[3] / "data" / "reference" / "mape_oficial.csv"

_FLOAT_COLS = ["mape_pct", "peor_hora_mape_pct", "peor_dia_mape_pct", "mejor_dia_mape_pct"]
_TEXT_COLS = ["causa_declarada", "reporte_fuente", "discrepancia", "nota"]


def load_official_mape(path: Path | str | None = None) -> pd.DataFrame:
    """Lee mape_oficial.csv. `mes` es Period mensual; fechas como datetime; vacíos como NA."""
    df = pd.read_csv(path or CSV_PATH, dtype=str, keep_default_na=False)
    df = df.replace("", pd.NA)
    df["mes"] = pd.PeriodIndex(df["mes"], freq="M")
    for c in _FLOAT_COLS:
        df[c] = pd.to_numeric(df[c]).astype("float64")
    df["peor_hora"] = pd.to_numeric(df["peor_hora"]).astype("Int64")
    df["n_fuentes"] = pd.to_numeric(df["n_fuentes"]).astype("Int64")
    for c in ("peor_dia", "mejor_dia"):
        df[c] = pd.to_datetime(df[c])
    for c in _TEXT_COLS:
        df[c] = df[c].astype("string")
    return df
