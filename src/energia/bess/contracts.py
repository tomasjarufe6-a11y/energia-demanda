"""Contratos compartidos del Proyecto C (los fija la sesión principal; no editar sin avisar).

Convenciones:
- Precios horarios en USD/MWh, indexados por `ts_local_inicio` (inicio de la hora, hora de
  Chile, tz-aware `America/Santiago`), una columna por barra o una Serie para una barra.
- Un día operativo D va de 00:00 a 24:00 locales (23 o 25 h en los cambios de hora).
- Compuerta de D: 08:00 locales de D−1 (`gate(D)`). Información disponible en la compuerta:
  CMg (en línea en vivo / la versión declarada en backtest) hasta el final de D−2; nada de D−1.
- Horizonte del plan: D y D+1 (48 h ± 1); se ejecutan solo las horas de D.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import Protocol
from zoneinfo import ZoneInfo

import pandas as pd

TZ = ZoneInfo("America/Santiago")
GATE_HOUR = 8


def gate(d: date) -> datetime:
    """Compuerta del día operativo `d`: 08:00 locales de d−1."""
    return datetime.combine(d - timedelta(days=1), time(GATE_HOUR), tzinfo=TZ)


def last_complete_price_day(d: date) -> date:
    """Último día con CMg completo conocido en la compuerta de `d` (D−2)."""
    return d - timedelta(days=2)


def day_index(d: date, ndays: int = 1) -> pd.DatetimeIndex:
    """Horas locales (inicio) de `ndays` días desde `d`, respetando cambios de hora."""
    start = pd.Timestamp(datetime.combine(d, time(0)), tz=TZ)
    end = pd.Timestamp(datetime.combine(d + timedelta(days=ndays), time(0)), tz=TZ)
    return pd.date_range(start, end, freq="h", inclusive="left")


class PriceForecaster(Protocol):
    """Pronosticador de precios para una barra.

    `fit(history, until)` usa solo filas con disponibilidad ≤ `until`.
    `predict(d, history)` devuelve una Serie indexada por `day_index(d, 2)` (D y D+1), usando
    solo información disponible en `gate(d)`; debe fallar o ignorar todo lo posterior.
    """

    name: str

    def fit(self, history: pd.Series, until: datetime) -> None: ...

    def predict(self, d: date, history: pd.Series) -> pd.Series: ...
