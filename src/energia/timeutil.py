"""Tiempo: zona horaria del SEN, compuerta de emisión y días con cambio de hora.

Convención única del proyecto:
- Todo se guarda en UTC (`ts_utc`, inicio de la hora).
- La hora local (`America/Santiago`) se deriva, nunca se guarda como clave.
- La compuerta del día objetivo D es D−1 a las 08:00 hora local (PLAN B.1.2).
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pandas as pd

TZ_LOCAL = ZoneInfo("America/Santiago")
GATE_LOCAL_TIME = time(8, 0)


def gate(target_day: date) -> pd.Timestamp:
    """Instante de emisión (UTC) del pronóstico para el día local `target_day`."""
    d1 = target_day - timedelta(days=1)
    local = datetime.combine(d1, GATE_LOCAL_TIME, tzinfo=TZ_LOCAL)
    return pd.Timestamp(local).tz_convert("UTC")


def local_day_hours_utc(target_day: date) -> pd.DatetimeIndex:
    """Inicios de hora (UTC) del día local `target_day`: 23, 24 o 25 horas."""
    start = pd.Timestamp(datetime.combine(target_day, time(0), tzinfo=TZ_LOCAL))
    end = pd.Timestamp(
        datetime.combine(target_day + timedelta(days=1), time(0), tzinfo=TZ_LOCAL)
    )
    return pd.date_range(start.tz_convert("UTC"), end.tz_convert("UTC"), freq="h",
                         inclusive="left")


def to_local(ts_utc: pd.Series | pd.DatetimeIndex):
    """Convierte timestamps UTC a hora local del SEN."""
    if isinstance(ts_utc, pd.Series):
        return ts_utc.dt.tz_convert(TZ_LOCAL)
    return ts_utc.tz_convert(TZ_LOCAL)
