"""Datos sintéticos para probar los pronosticadores (nunca precios reales; C.5.7).

`synthetic_cmg` arma una serie horaria con zona `America/Santiago` (incluye los días de 23 y
25 h): nivel diario AR(1), curva de pato con amplitud variable, efecto de fin de semana y una
variable exógena de "solar" que modula la profundidad del valle de mediodía. `synthetic_hook`
devuelve esa variable como pronóstico emitido a las 00:00 UTC de D−1 (antes de la compuerta),
con ruido, como haría Single Runs.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

import numpy as np
import pandas as pd

from energia.bess.contracts import TZ
from energia.bess.forecast.features import ExogenousForecast


def _hours(start: date, end: date) -> pd.DatetimeIndex:
    a = pd.Timestamp(datetime.combine(start, time(0)), tz=TZ)
    b = pd.Timestamp(datetime.combine(end + timedelta(days=1), time(0)), tz=TZ)
    return pd.date_range(a, b, freq="h", inclusive="left")


def _solar_index(days: list[date], seed: int) -> dict[date, float]:
    rng = np.random.default_rng(seed + 1000)
    doy = np.array([d.timetuple().tm_yday for d in days])
    base = 0.6 + 0.3 * np.cos(2 * np.pi * (doy - 15) / 365.25)  # verano austral más soleado
    return dict(zip(days, np.clip(base + rng.normal(0, 0.15, len(days)), 0.05, 1.0), strict=True))


def synthetic_cmg(start: date, end: date, seed: int = 0) -> pd.Series:
    """CMg sintético horario (USD/MWh, ≥ 0) entre `start` y `end` inclusive."""
    rng = np.random.default_rng(seed)
    idx = _hours(start, end)
    days = sorted(set(idx.date))
    solar = _solar_index(days, seed)
    level = {}
    x = 0.0
    for d in days:
        x = 0.85 * x + rng.normal(0, 8)
        level[d] = 75 + x - (8 if d.weekday() >= 5 else 0)
    h = idx.hour.to_numpy()
    dd = idx.date
    lv = np.array([level[d] for d in dd])
    sol = np.array([solar[d] for d in dd])
    evening = 30 * np.exp(-((h - 20) ** 2) / 6)
    valley = -70 * sol * np.exp(-((h - 13) ** 2) / 7)
    p = lv + evening + valley + rng.normal(0, 5, len(idx))
    return pd.Series(np.clip(p, 0, None), index=idx, name="cmg")


def synthetic_hook(
    start: date, end: date, seed: int = 0, name: str = "solar_fc", noise: float = 0.05
) -> ExogenousForecast:
    """Pronóstico de la variable "solar" de `synthetic_cmg`, como corridas 00z.

    Cada día objetivo T tiene dos emisiones: la corrida 00z de T−1 (ruido `noise`) y la de T−2
    (ruido 2·`noise`). En la compuerta de D (08:00 local de D−1) la de T−1 sirve para D y la de
    T−2 para D+1; la 00z de D (posterior a la compuerta) nunca debe usarse.
    """
    rng = np.random.default_rng(seed + 2000)
    idx = _hours(start, end)
    days = sorted(set(idx.date))
    solar = _solar_index(days, seed)
    shape = np.exp(-((idx.hour.to_numpy() - 13) ** 2) / 7)
    frames = []
    for lag, sd in ((1, noise), (2, 2 * noise)):
        fc = {d: solar[d] + rng.normal(0, sd) for d in days}
        issued = pd.DatetimeIndex(
            [pd.Timestamp(d - timedelta(days=lag)) for d in idx.date]
        ).tz_localize("UTC")
        vals = np.array([fc[d] for d in idx.date]) * shape
        frames.append(
            pd.DataFrame({"ts_local_inicio": idx, "value": vals, "disponible_desde": issued})
        )
    frame = pd.concat(frames, ignore_index=True)
    return ExogenousForecast(name=name, frame=frame, description="sintético, corridas 00z")


def order_world(
    start: date, end: date, seed: int = 0, flip_at: float = 0.7, flip_gain: float = 6.0
) -> tuple[pd.Series, ExogenousForecast]:
    """Mundo donde el **orden** de las horas importa más que el nivel (prueba de S5 vs S4g).

    Cada día tiene una señal z ~ U(0, 1) conocida antes de la compuerta (gancho `zfc`). El
    precio es 150 + 20·A(z)·forma(h), con forma = −1 de 10 a 15 h y +1 de 18 a 23 h, y
    A(z) = 1 si z < `flip_at` y −`flip_gain` si no (días invertidos con más spread). Un modelo
    lineal en z ajustado por MSE cruza el cero de A(z) mucho antes de `flip_at` (lo arrastran
    los días invertidos) y ordena mal las horas en ~1/3 de los días; con la pérdida de la
    decisión el cruce se acerca a `flip_at`.
    """
    rng = np.random.default_rng(seed)
    idx = _hours(start, end)
    days = sorted(set(idx.date))
    z = dict(zip(days, rng.uniform(0, 1, len(days)), strict=True))
    shape = np.zeros(24)
    shape[10:16] = -1.0
    shape[18:24] = 1.0
    amp = np.array([1.0 if z[d] < flip_at else -flip_gain for d in idx.date])
    p = 150 + 20 * amp * shape[idx.hour.to_numpy()] + rng.normal(0, 3, len(idx))
    hist = pd.Series(p, index=idx, name="cmg")
    frames = []
    zv = np.array([z[d] for d in idx.date])
    for lag in (1, 2):
        issued = pd.DatetimeIndex(
            [pd.Timestamp(d - timedelta(days=lag)) for d in idx.date]
        ).tz_localize("UTC")
        frames.append(
            pd.DataFrame({"ts_local_inicio": idx, "value": zv, "disponible_desde": issued})
        )
    hook = ExogenousForecast("zfc", pd.concat(frames, ignore_index=True), "señal del orden")
    return hist, hook
