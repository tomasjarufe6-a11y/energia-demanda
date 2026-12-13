import pandas as pd

from energia.evaluation.official_reference import load_official_mape

COLUMNS = [
    "mes", "mape_pct", "peor_hora", "peor_hora_mape_pct", "peor_dia", "peor_dia_mape_pct",
    "mejor_dia", "mejor_dia_mape_pct", "causa_declarada", "reporte_fuente", "n_fuentes",
    "discrepancia", "nota",
]  # fmt: skip

# Huecos legítimos entre 2020-01 y 2026-06 (ninguno: el informe 02 cubre los 78 meses).
HUECOS_LEGITIMOS: list[str] = []


def test_columnas_y_tipos():
    df = load_official_mape()
    assert list(df.columns) == COLUMNS
    assert df["mape_pct"].dtype == "float64"
    assert pd.api.types.is_datetime64_any_dtype(df["peor_dia"])


def test_mape_en_rango():
    df = load_official_mape()
    assert df["mape_pct"].between(1.0, 5.0).all()


def test_meses_unicos_y_sin_huecos():
    df = load_official_mape()
    assert df["mes"].is_unique
    esperado = pd.period_range("2020-01", "2026-06", freq="M")
    faltan = {str(m) for m in esperado.difference(pd.PeriodIndex(df["mes"]))}
    assert faltan == set(HUECOS_LEGITIMOS)
    assert df["mes"].min() == pd.Period("2020-01") and df["mes"].max() == pd.Period("2026-06")


def test_octubre_2025_contaminado():
    df = load_official_mape().set_index("mes")
    fila = df.loc[pd.Period("2025-10")]
    assert fila["mape_pct"] == 4.3
    assert "contaminado: quiebre SAE + falla S/E Charrúa" in fila["nota"]
