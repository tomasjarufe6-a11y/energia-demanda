"""Variables de calendario y reglas locales del SEN, por hora.

Fuentes: `data/reference/feriados.csv`, `horas_punta.csv` y `cambios_hora.csv` (fase B4,
informe 05). Todas las filas salen en UTC (`ts_utc`, inicio de la hora) para cada hora del día
local (`local_day_hours_utc`: 23, 24 o 25 filas).

Disponibilidad (`COLUMN_AVAILABILITY`): todo el calendario se conoce de antemano (feriados
legales, elecciones y cambios de hora se fijan por ley o decreto semanas o meses antes; la
salida del sol es astronómica). La excepción es el período de control de punta: para el día D
se usa la versión de `horas_punta.csv` con `anunciado_el` ≤ compuerta de D (08:00 de D−1). Si
para el año de D todavía no se anunciaba nada, se usa la regla **ordinaria** del año anterior
(las modificaciones extraordinarias, como la suspensión de 2020–2021 o la de sep-2026, no se
heredan).

Tipos de día (`day_type`, 8 clases, con esta prioridad):
- `holiday`: feriado nacional, irrenunciable o elección (los regionales no cuentan);
- `bridge`: interferiado legal (17-09/20-09 de Fiestas Patrias, 16-09-2022) o puente de hecho
  (día hábil entre dos días no laborables);
- `eve`: día hábil cuyo día siguiente es feriado;
- `post_holiday`: día hábil cuyo día anterior es feriado o interferiado;
- `saturday`, `sunday`, `friday`, `workday`.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from energia.timeutil import TZ_LOCAL, gate, local_day_hours_utc

REFERENCE_DIR = Path(__file__).resolve().parents[3] / "data" / "reference"

HOLIDAY_TYPES = ("nacional", "irrenunciable", "interferiado", "eleccion")
DAY_TYPES = ("workday", "friday", "saturday", "sunday", "holiday", "eve", "post_holiday",
             "bridge")

# Santiago (Quinta Normal, aprox.)
SANTIAGO_LAT = -33.445
SANTIAGO_LON = -70.683

_CAL = "calendario: conocido de antemano (ley, decreto o astronomía)"
_PEAK = "horas_punta.csv: versión con anunciado_el ≤ compuerta del día objetivo"
COLUMN_AVAILABILITY: dict[str, str] = {
    "ts_utc": _CAL,
    "date_local": _CAL,
    "hour_local": _CAL,
    "hour_index": _CAL,
    "n_hours_day": _CAL,
    "weekday": _CAL,
    "doy_sin": _CAL,
    "doy_cos": _CAL,
    "day_type": _CAL,
    "is_holiday": _CAL,
    "is_election": _CAL,
    "is_irrenunciable": _CAL,
    "is_regional_holiday": _CAL,
    "fiestas_patrias_offset": _CAL,
    "christmas_offset": _CAL,
    "new_year_offset": _CAL,
    "is_fiestas_patrias": _CAL,
    "is_christmas": _CAL,
    "is_new_year": _CAL,
    "dst_week": _CAL,
    "days_to_holiday": _CAL,
    "days_since_holiday": _CAL,
    "sunrise_local_h": _CAL,
    "sunset_local_h": _CAL,
    "daylight_h": _CAL,
    "sun_up": _CAL,
    "peak_period": _PEAK,
    "peak_hour": _PEAK,
    "peak_rule_version": _PEAK,
}


# ---------------------------------------------------------------- tablas de referencia
@lru_cache(maxsize=1)
def load_holidays() -> pd.DataFrame:
    df = pd.read_csv(REFERENCE_DIR / "feriados.csv", dtype=str, encoding="utf-8")
    df["fecha"] = pd.to_datetime(df["fecha"]).dt.date
    return df


@lru_cache(maxsize=1)
def load_peak_rules() -> pd.DataFrame:
    df = pd.read_csv(REFERENCE_DIR / "horas_punta.csv", encoding="utf-8")
    for c in ("inicio", "fin", "anunciado_el"):
        df[c] = pd.to_datetime(df[c]).dt.date
    return df


@lru_cache(maxsize=1)
def load_dst_changes() -> pd.DataFrame:
    df = pd.read_csv(REFERENCE_DIR / "cambios_hora.csv", encoding="utf-8")
    df["fecha_local"] = pd.to_datetime(df["fecha_local"]).dt.date
    df["domingo_decreto"] = pd.to_datetime(df["domingo_decreto"]).dt.date
    return df


@lru_cache(maxsize=1)
def _holiday_sets() -> tuple[frozenset, frozenset, frozenset, frozenset, frozenset]:
    h = load_holidays()
    nat = frozenset(h.loc[h["tipo"].isin(HOLIDAY_TYPES), "fecha"])
    inter = frozenset(h.loc[h["tipo"] == "interferiado", "fecha"])
    elec = frozenset(h.loc[h["tipo"] == "eleccion", "fecha"])
    irr = frozenset(h.loc[h["irrenunciable"] == "si", "fecha"])
    reg = frozenset(h.loc[h["tipo"] == "regional_relevante", "fecha"])
    return nat, inter, elec, irr, reg


# ---------------------------------------------------------------- reglas
def _is_off(d: date, holidays: frozenset) -> bool:
    return d.weekday() >= 5 or d in holidays


def day_type(d: date) -> str:
    """Una de las 8 clases de `DAY_TYPES` (prioridad en el docstring del módulo)."""
    nat, inter, *_ = _holiday_sets()
    if d in inter:
        return "bridge"
    if d in nat:
        return "holiday"
    wd = d.weekday()
    if wd == 5:
        return "saturday"
    if wd == 6:
        return "sunday"
    prev, nxt = d - timedelta(days=1), d + timedelta(days=1)
    if _is_off(prev, nat) and _is_off(nxt, nat):
        return "bridge"
    if nxt in nat:
        return "eve"
    if prev in nat:
        return "post_holiday"
    return "friday" if wd == 4 else "workday"


def peak_rule(target_day: date, as_of: pd.Timestamp | None = None) -> pd.DataFrame:
    """Filas de `horas_punta.csv` vigentes para `target_day` según lo anunciado a `as_of`.

    `as_of` es por defecto la compuerta del día objetivo. Un `anunciado_el` se considera
    conocido desde las 00:00 locales de esa fecha (el Diario Oficial publica de madrugada).
    """
    as_of = gate(target_day) if as_of is None else pd.Timestamp(as_of)
    rules = load_peak_rules()
    rules = rules[rules["tipo"] != "por_definir"]
    known_since = pd.to_datetime(rules["anunciado_el"]).dt.tz_localize(TZ_LOCAL)
    known = rules[(known_since <= as_of).to_numpy()]
    this_year = known[known["anio"] == target_day.year]
    if not this_year.empty:
        last = this_year["anunciado_el"].max()
        return this_year[this_year["anunciado_el"] == last]
    # nada anunciado aún para este año: regla ordinaria más reciente, trasladada al año
    ordinary = known[(known["tipo"] == "ordinaria") & (known["anio"] < target_day.year)]
    if ordinary.empty:
        return ordinary
    src = ordinary[ordinary["anio"] == ordinary["anio"].max()].copy()
    shift = target_day.year - int(src["anio"].iloc[0])
    for c in ("inicio", "fin"):
        src[c] = [x.replace(year=x.year + shift) for x in src[c]]
    src["anio"] = target_day.year
    src["version"] = src["version"] + "->heredada"
    return src


def _peak_for_day(d: date, as_of: pd.Timestamp | None) -> tuple[bool, int, int, str]:
    rule = peak_rule(d, as_of)
    nat = _holiday_sets()[0]
    for r in rule.itertuples():
        if r.inicio <= d <= r.fin:
            active = d.weekday() < 5 and d not in nat
            return active, int(r.hora_inicio), int(r.hora_fin), r.version
    version = rule["version"].iloc[0] if not rule.empty else "sin_regla"
    return False, 18, 22, version


def sun_times_utc(d: date, lat: float = SANTIAGO_LAT, lon: float = SANTIAGO_LON
                  ) -> tuple[pd.Timestamp, pd.Timestamp]:
    """Salida y puesta del sol (UTC) con la aproximación de NOAA (error ~1–2 min)."""
    n = d.timetuple().tm_yday
    g = 2 * np.pi / 365 * (n - 1 + 0.5)
    eqtime = 229.18 * (0.000075 + 0.001868 * np.cos(g) - 0.032077 * np.sin(g)
                       - 0.014615 * np.cos(2 * g) - 0.040849 * np.sin(2 * g))
    decl = (0.006918 - 0.399912 * np.cos(g) + 0.070257 * np.sin(g)
            - 0.006758 * np.cos(2 * g) + 0.000907 * np.sin(2 * g)
            - 0.002697 * np.cos(3 * g) + 0.00148 * np.sin(3 * g))
    phi = np.radians(lat)
    cos_ha = (np.cos(np.radians(90.833)) / (np.cos(phi) * np.cos(decl))
              - np.tan(phi) * np.tan(decl))
    ha = np.degrees(np.arccos(np.clip(cos_ha, -1, 1)))
    midnight = pd.Timestamp(d, tz="UTC")
    rise = midnight + pd.Timedelta(round(60 * float(720 - 4 * (lon + ha) - eqtime)), unit="s")
    sset = midnight + pd.Timedelta(round(60 * float(720 - 4 * (lon - ha) - eqtime)), unit="s")
    return rise, sset


def _local_hours(ts: pd.Timestamp) -> float:
    t = ts.tz_convert(TZ_LOCAL)
    return t.hour + t.minute / 60 + t.second / 3600


def _offset(d: date, anchor: date, window: int = 7) -> float:
    k = (d - anchor).days
    return float(k) if abs(k) <= window else np.nan


# ---------------------------------------------------------------- API
def calendar_features(days: pd.DatetimeIndex | Iterable[date],
                      as_of: pd.Timestamp | None = None) -> pd.DataFrame:
    """Variables de calendario horarias para cada día local de `days`.

    Devuelve una fila por hora local (23/24/25 por día), con `ts_utc` en UTC. `as_of` fija el
    instante de información para la regla de punta (por defecto, la compuerta de cada día).
    """
    if isinstance(days, pd.DatetimeIndex):
        day_list = [ts.date() for ts in days]
    else:
        day_list = [d.date() if isinstance(d, pd.Timestamp) else d for d in days]
    nat, inter, elec, irr, reg = _holiday_sets()
    hol_ord = np.array(sorted(x.toordinal() for x in nat))
    dst = load_dst_changes()
    dst_days = list(dst["fecha_local"]) + list(dst["domingo_decreto"])

    frames = []
    for d in day_list:
        hours = local_day_hours_utc(d)
        local = hours.tz_convert(TZ_LOCAL)
        peak_on, h0, h1, version = _peak_for_day(d, as_of)
        rise, sset = sun_times_utc(d)
        o = d.toordinal()
        i = np.searchsorted(hol_ord, o)
        to_h = float(hol_ord[i] - o) if i < len(hol_ord) else np.nan
        j = np.searchsorted(hol_ord, o, side="right") - 1
        since_h = float(o - hol_ord[j]) if j >= 0 else np.nan
        ny_anchor = date(d.year + 1, 1, 1) if d.month == 12 else date(d.year, 1, 1)
        doy = d.timetuple().tm_yday
        ang = 2 * np.pi * (doy - 1) / 365.25
        dst_week = any(0 <= (d - c).days <= 7 for c in dst_days)
        mid = hours + pd.Timedelta(30, unit="min")
        fp = _offset(d, date(d.year, 9, 18))
        xmas = _offset(d, date(d.year, 12, 25))
        ny = _offset(d, ny_anchor)
        frames.append(pd.DataFrame({
            "ts_utc": hours,
            "date_local": d,
            "hour_local": local.hour,
            "hour_index": np.arange(len(hours)),
            "n_hours_day": len(hours),
            "weekday": d.weekday(),
            "doy_sin": np.sin(ang),
            "doy_cos": np.cos(ang),
            "day_type": day_type(d),
            "is_holiday": d in nat,
            "is_election": d in elec,
            "is_irrenunciable": d in irr,
            "is_regional_holiday": d in reg,
            "fiestas_patrias_offset": fp,
            "christmas_offset": xmas,
            "new_year_offset": ny,
            "is_fiestas_patrias": abs(fp) <= 3 if not np.isnan(fp) else False,
            "is_christmas": abs(xmas) <= 1 if not np.isnan(xmas) else False,
            "is_new_year": abs(ny) <= 1 if not np.isnan(ny) else False,
            "dst_week": dst_week,
            "days_to_holiday": to_h,
            "days_since_holiday": since_h,
            "sunrise_local_h": _local_hours(rise),
            "sunset_local_h": _local_hours(sset),
            "daylight_h": (sset - rise).total_seconds() / 3600,
            "sun_up": (mid >= rise) & (mid < sset),
            "peak_period": peak_on,
            "peak_hour": peak_on & (local.hour >= h0) & (local.hour < h1),
            "peak_rule_version": version,
        }))
    out = pd.concat(frames, ignore_index=True)
    out["day_type"] = pd.Categorical(out["day_type"], categories=DAY_TYPES)
    return out
