"""Métricas de evaluación puntual y probabilística (puras: no leen datos).

Convenciones (docs/investigacion/06-evaluacion.md y SINTESIS D7–D8):

- Entrada horaria: un DataFrame con `ts_utc` (inicio de hora, UTC con zona), `day` (día
  operativo local, `datetime.date`), `y` (demanda real, MWh/h) y una columna por pronóstico.
  Si falta `day` se deriva de `ts_utc` en `America/Santiago`.
- Error: `e = y − f` (signo del reporte mensual: positivo = subestimación).
- APE horario: `|y − f| / y · 100`. `y ≤ 0` es un error (las horas en falla se excluyen antes,
  con la lista cerrada de D12).
- Muestra pareada: una hora cuenta solo si existen el real y todos los pronósticos comparados.
- Unidad estadística: el día local (23, 24 o 25 horas).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

from energia.timeutil import TZ_LOCAL

TS = "ts_utc"
DAY = "day"
Y = "y"
OFFICIAL_HOURS_PER_DAY = 24


# --------------------------------------------------------------------------- preparación


def _prepare(df: pd.DataFrame, cols: Sequence[str], y: str = Y) -> pd.DataFrame:
    """Copia ordenada con `day` y `hour_local`, solo filas con `y` y todas las `cols` válidas."""
    missing = [c for c in (TS, y, *cols) if c not in df.columns]
    if missing:
        raise KeyError(f"faltan columnas: {missing}")
    out = df.loc[df[[y, *cols]].notna().all(axis=1)].copy()
    local = pd.DatetimeIndex(out[TS]).tz_convert(TZ_LOCAL)
    if DAY not in out.columns:
        out[DAY] = local.date
    out["hour_local"] = local.hour
    out = out.sort_values(TS, kind="stable")
    if (out[y] <= 0).any():
        raise ValueError("hay horas con demanda real ≤ 0: exclúyelas antes de evaluar")
    return out


def _first_hours(df: pd.DataFrame, max_hours_per_day: int | None) -> pd.DataFrame:
    """Primeras `max_hours_per_day` horas (en orden UTC) de cada día local; None = todas."""
    if max_hours_per_day is None:
        return df
    return df.loc[df.groupby(DAY, sort=False).cumcount() < max_hours_per_day]


def _arr(x) -> np.ndarray:
    return np.asarray(x, dtype=float)


# --------------------------------------------------------------------------- MAPE


def ape(y, f) -> np.ndarray:
    """Error porcentual absoluto horario `|y − f| / y · 100` (fórmula del reporte mensual)."""
    y, f = _arr(y), _arr(f)
    return np.abs(y - f) / y * 100.0


def mape_hourly(df: pd.DataFrame, fc: str) -> pd.Series:
    """APE de cada hora válida, indexado como `df`."""
    d = _prepare(df, [fc])
    return pd.Series(ape(d[Y], d[fc]), index=d.index, name=f"ape_{fc}")


def mape_daily(df: pd.DataFrame, fc: str, max_hours_per_day: int | None = None) -> pd.Series:
    """MAPE de cada día local: media de los APE de sus horas (23, 24 o 25)."""
    d = _first_hours(_prepare(df, [fc]), max_hours_per_day)
    d = d.assign(_ape=ape(d[Y], d[fc]))
    return d.groupby(DAY)["_ape"].mean().rename(f"mape_{fc}")


def mape_month_official(
    df: pd.DataFrame, fc: str, max_hours_per_day: int | None = OFFICIAL_HOURS_PER_DAY
) -> pd.Series:
    """MAPE mensual con la regla que supongo para el reporte del Coordinador.

    - Media de **todos** los APE horarios del mes (no la media de los MAPE diarios): las dos solo
      difieren en meses con días de 23/25 horas o con horas faltantes (06 §4.2).
    - Solo las primeras 24 horas de cada día local (el reporte evalúa "las primeras 24 h" del
      pronóstico de 168 h emitido en D−1). En el día de 25 h se descarta la última hora (la
      segunda 23:00 local); el día de 23 h aporta 23. `max_hours_per_day=None` usa todas.
    - El mes es el del día local, no el de `ts_utc`.

    Ambas son supuestos a confirmar con la huella del reporte (Bronce 1).
    """
    d = _first_hours(_prepare(df, [fc]), max_hours_per_day)
    d = d.assign(_ape=ape(d[Y], d[fc]), _month=pd.PeriodIndex(pd.to_datetime(d[DAY]), freq="M"))
    return d.groupby("_month")["_ape"].mean().rename(f"mape_{fc}").rename_axis("month")


@dataclass(frozen=True)
class MonthlyFingerprint:
    """Huella del reporte mensual: lo que se compara en Bronce 1."""

    month: pd.Period
    mape: float
    hourly: pd.Series  # 24 MAPE por hora local de inicio (0–23)
    daily: pd.Series  # MAPE por día local
    worst_day: object
    worst_day_mape: float
    best_day: object
    best_day_mape: float
    bias_report: float  # media de (real − pron), MWh/h


def monthly_fingerprint(
    df: pd.DataFrame,
    fc: str,
    month: str | pd.Period,
    max_hours_per_day: int | None = OFFICIAL_HOURS_PER_DAY,
) -> MonthlyFingerprint:
    """Huella de un mes: MAPE mensual, 24 MAPE por hora local, MAPE diario, peor y mejor día.

    La hora local es la de **inicio** del intervalo (0–23). El reporte rotula 1–24; si su hora
    h es fin de intervalo corresponde a mi `h − 1` (a verificar, 06 §4.2). La hora repetida del
    día de 25 h (si no se descarta) cae en el mismo casillero que la primera.
    """
    month = pd.Period(month, freq="M")
    d = _first_hours(_prepare(df, [fc]), max_hours_per_day)
    d = d.loc[pd.PeriodIndex(pd.to_datetime(d[DAY]), freq="M") == month]
    if d.empty:
        raise ValueError(f"sin horas válidas en {month}")
    d = d.assign(_ape=ape(d[Y], d[fc]))
    daily = d.groupby(DAY)["_ape"].mean()
    hourly = d.groupby("hour_local")["_ape"].mean().reindex(range(24))
    return MonthlyFingerprint(
        month=month,
        mape=float(d["_ape"].mean()),
        hourly=hourly,
        daily=daily,
        worst_day=daily.idxmax(),
        worst_day_mape=float(daily.max()),
        best_day=daily.idxmin(),
        best_day_mape=float(daily.min()),
        bias_report=float((d[Y] - d[fc]).mean()),
    )


# --------------------------------------------------------------------------- puntuales


def mae(y, f) -> float:
    """Error absoluto medio (MWh/h)."""
    return float(np.mean(np.abs(_arr(y) - _arr(f))))


def rmse(y, f) -> float:
    """Raíz del error cuadrático medio (MWh/h)."""
    return float(np.sqrt(np.mean((_arr(y) - _arr(f)) ** 2)))


def bias_report(y, f) -> float:
    """Sesgo con el signo del reporte mensual: media de (real − pron). Positivo = subestima."""
    return float(np.mean(_arr(y) - _arr(f)))


def norm_indices(y, f, dmax: float | None = None) -> dict[str, float]:
    """Indicadores de la Norma Técnica (art. 2-145), en % de la demanda máxima horaria.

    `EA_i = (estimado_i − real_i) / Dmax · 100`; RMSE = √media(EA²), MAE = media|EA|,
    BIAS = media(EA). Con datos horarios Δ = 1 y n = horas evaluadas. `Dmax` es la demanda
    real máxima horaria del período evaluado (se puede fijar a mano).

    **Signo opuesto al reporte:** BIAS de la norma = estimado − real; `bias_report` = real − pron.
    """
    y, f = _arr(y), _arr(f)
    dmax = float(np.max(y)) if dmax is None else float(dmax)
    ea = (f - y) / dmax * 100.0
    return {
        "dmax": dmax,
        "rmse_norm": float(np.sqrt(np.mean(ea**2))),
        "mae_norm": float(np.mean(np.abs(ea))),
        "bias_norm": float(np.mean(ea)),
    }


def skill(y, f_model, f_ref) -> float:
    """Skill = 1 − Σ|e_modelo| / Σ|e_rival| (cociente de sumas, no media de cocientes)."""
    y = _arr(y)
    return float(1.0 - np.abs(y - _arr(f_model)).sum() / np.abs(y - _arr(f_ref)).sum())


def mae_ratio(y, f_model, f_ref) -> float:
    """MAE_modelo / MAE_rival = 1 − skill (sobre la misma muestra pareada)."""
    return 1.0 - skill(y, f_model, f_ref)


def daily_loss(df: pd.DataFrame, fc: str, metric: str = "mae") -> pd.Series:
    """Pérdida diaria L_d: MAE del día local (MWh/h) o MAPE del día (`metric="mape"`)."""
    d = _prepare(df, [fc])
    if metric == "mae":
        loss = np.abs(d[Y] - d[fc])
    elif metric == "mape":
        loss = pd.Series(ape(d[Y], d[fc]), index=d.index)
    else:
        raise ValueError(f"métrica desconocida: {metric}")
    return loss.groupby(d[DAY]).mean().rename(f"loss_{fc}")


def paired_daily_table(df: pd.DataFrame, model: str, ref: str, min_hours: int = 20) -> pd.DataFrame:
    """Tabla diaria pareada para bootstrap, DM y criterios.

    Columnas: `n_hours`, `abs_m`, `abs_r` (sumas de |e| del día), `mae_m`, `mae_r`,
    `mape_m`, `mape_r`, `delta` (= mae_m − mae_r; negativo = gana el modelo). Días con menos
    de `min_hours` horas válidas (las tres series presentes) se excluyen para ambos.
    """
    d = _prepare(df, [model, ref])
    am, ar = np.abs(d[Y] - d[model]), np.abs(d[Y] - d[ref])
    g = pd.DataFrame(
        {
            DAY: d[DAY],
            "abs_m": am,
            "abs_r": ar,
            "ape_m": am / d[Y] * 100.0,
            "ape_r": ar / d[Y] * 100.0,
        }
    ).groupby(DAY)
    t = pd.DataFrame(
        {
            "n_hours": g.size(),
            "abs_m": g["abs_m"].sum(),
            "abs_r": g["abs_r"].sum(),
            "mape_m": g["ape_m"].mean(),
            "mape_r": g["ape_r"].mean(),
        }
    )
    t = t.loc[t["n_hours"] >= min_hours]
    t["mae_m"] = t["abs_m"] / t["n_hours"]
    t["mae_r"] = t["abs_r"] / t["n_hours"]
    t["delta"] = t["mae_m"] - t["mae_r"]
    return t


# --------------------------------------------------------------------------- peak y otras


def daily_peak_errors(df: pd.DataFrame, fc: str) -> pd.DataFrame:
    """Error en el máximo diario: magnitud y hora.

    Por día local: `y_peak`, `f_peak` (máximos de cada serie), `peak_err = y_peak − f_peak`
    (signo del reporte), `peak_ape = |peak_err| / y_peak · 100`, horas locales de inicio de cada
    máximo y `hour_err = (instante del máximo pronosticado − instante del máximo real)` en horas
    (medido en UTC, así que es correcto en días de 23/25 h). Empates: la primera hora.
    """
    d = _prepare(df, [fc]).reset_index(drop=True)
    iy = d.groupby(DAY)[Y].idxmax()
    iff = d.groupby(DAY)[fc].idxmax()
    y_peak = d.loc[iy.values, Y].to_numpy()
    f_peak = d.loc[iff.values, fc].to_numpy()
    ty = pd.DatetimeIndex(d.loc[iy.values, TS])
    tf = pd.DatetimeIndex(d.loc[iff.values, TS])
    out = pd.DataFrame(
        {
            "y_peak": y_peak,
            "f_peak": f_peak,
            "peak_err": y_peak - f_peak,
            "peak_ape": np.abs(y_peak - f_peak) / y_peak * 100.0,
            "y_peak_hour": d.loc[iy.values, "hour_local"].to_numpy(),
            "f_peak_hour": d.loc[iff.values, "hour_local"].to_numpy(),
            "hour_err": np.asarray((tf - ty).total_seconds()) / 3600.0,
        },
        index=iy.index,
    )
    return out


def share_hours_ape_above(y, f, threshold: float = 5.0) -> float:
    """% de horas con APE estrictamente mayor que `threshold` puntos."""
    return float(np.mean(ape(y, f) > threshold) * 100.0)


def win_rate_hourly(y, f_model, f_ref) -> float:
    """Fracción de horas en que |e_modelo| < |e_rival|; los empates cuentan 1/2."""
    y = _arr(y)
    am, ar = np.abs(y - _arr(f_model)), np.abs(y - _arr(f_ref))
    return float(np.mean((am < ar) + 0.5 * (am == ar)))


# --------------------------------------------------------------------------- probabilísticas


def pinball(y, q, tau: float) -> np.ndarray:
    """Pérdida pinball `ρ_τ(y, q) = (y − q)(τ − 1{y < q})`, elemento a elemento."""
    y, q = _arr(y), _arr(q)
    u = y - q
    return u * (tau - (u < 0))


def pinball_by_quantile(y, quantiles, taus: Sequence[float]) -> pd.Series:
    """Pinball medio por cuantil. `quantiles` tiene forma (n, K), una columna por τ."""
    q = np.asarray(quantiles, dtype=float)
    y = _arr(y)
    if q.ndim != 2 or q.shape[1] != len(taus):
        raise ValueError("quantiles debe ser (n, K) con K = len(taus)")
    vals = [float(np.mean(pinball(y, q[:, k], t))) for k, t in enumerate(taus)]
    return pd.Series(vals, index=pd.Index(list(taus), name="tau"), name="pinball")


def crps_quantiles(y, quantiles, taus: Sequence[float]) -> np.ndarray:
    """CRPS aproximado por cuantiles: `(2/K) Σ_k ρ_{τ_k}(y, q_k)`, por observación.

    Con K cuantiles equiespaciados (τ_k = (k − ½)/K) converge al CRPS exacto; con pocos niveles
    (p. ej. 5–95 %) ignora las colas: llamarlo "CRPS por cuantiles (K = …)".
    """
    q = np.asarray(quantiles, dtype=float)
    y = _arr(y)
    if q.ndim != 2 or q.shape[1] != len(taus):
        raise ValueError("quantiles debe ser (n, K) con K = len(taus)")
    tot = np.zeros_like(y)
    for k, t in enumerate(taus):
        tot += pinball(y, q[:, k], t)
    return 2.0 * tot / len(taus)


def coverage(y, lo, hi) -> float:
    """Fracción de horas con `lo ≤ y ≤ hi`."""
    y = _arr(y)
    return float(np.mean((y >= _arr(lo)) & (y <= _arr(hi))))


def miss_rates(y, lo, hi) -> dict[str, float]:
    """Fallas por abajo (y < lo) y por arriba (y > hi) por separado."""
    y = _arr(y)
    return {"below": float(np.mean(y < _arr(lo))), "above": float(np.mean(y > _arr(hi)))}


def mean_width(lo, hi) -> float:
    """Ancho medio `media(hi − lo)` (infinito si algún intervalo lo es)."""
    return float(np.mean(_arr(hi) - _arr(lo)))


def share_infinite(lo, hi) -> float:
    """Fracción de intervalos con algún extremo no finito."""
    return float(np.mean(~(np.isfinite(_arr(lo)) & np.isfinite(_arr(hi)))))


def interval_score(y, lo, hi, alpha: float = 0.1) -> np.ndarray:
    """Puntaje de Winkler / interval score del intervalo central (1 − α), por observación.

    `IS = (u − l) + (2/α)(l − y)·1{y < l} + (2/α)(y − u)·1{y > u}`.
    """
    y, lo, hi = _arr(y), _arr(lo), _arr(hi)
    return (hi - lo) + (2.0 / alpha) * (lo - y) * (y < lo) + (2.0 / alpha) * (y - hi) * (y > hi)


def conditional_coverage(y, lo, hi, groups) -> pd.DataFrame:
    """Cobertura, n y fallas por grupo (las etiquetas de `groups` se declaran antes)."""
    y = _arr(y)
    inside = (y >= _arr(lo)) & (y <= _arr(hi))
    frame = pd.DataFrame(
        {"g": np.asarray(groups), "inside": inside, "below": y < _arr(lo), "above": y > _arr(hi)}
    )
    out = frame.groupby("g").agg(
        coverage=("inside", "mean"), n=("inside", "size"), below=("below", "mean"),
        above=("above", "mean"),
    )  # fmt: skip
    return out.rename_axis("group")
