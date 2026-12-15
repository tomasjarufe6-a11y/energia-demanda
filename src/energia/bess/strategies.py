"""Estrategias del Proyecto C (PLAN.md, C.4): pronosticadores de precio y reglas simples.

Pronosticadores (cumplen `contracts.PriceForecaster`; el plan lo arma el LP del backtest):
- **S2** `LastAvailableDay`: repite el perfil horario de D−2 para D y D+1 (un lunes copia al
  sábado, porque D−2 de un lunes es sábado).
- **S3** `SeasonalNaive(k)`: mediana, por hora local, de los días del mismo tipo (laboral,
  sábado, domingo o festivo) de las k semanas que terminan en D−2. D+1 usa su propio tipo.
- **S0r** `Oracle`: los precios reales de D y D+1 (techo rodante 48/24). No es realizable:
  guarda la serie real y no la toma de la historia truncada.

Reglas (no LP; `RuleStrategy`), ejecutadas con la física de la batería:
- **S1a** `SimpleRule.frozen(fit_start, fit_end)`: bloques fijados con el período de ajuste.
- **S1b** `SimpleRule.monthly()`: bloques recalibrados el día 1 de cada mes con los 365 días
  anteriores disponibles en la compuerta de ese día 1 (hasta el 1 − 2 días).

Regla (C.4, texto exacto): carga a potencia P durante las ⌈h/η_c⌉ horas consecutivas de menor
precio medio y descarga en las h horas consecutivas de mayor precio medio, con h la duración.
El perfil medio es por hora local del día (0–23). Si los dos bloques se traslapan, se elige el
par disjunto de mayor diferencia de medias. La ejecución recorta por SoC: carga
min(P, (s_max − s)/η_c) y descarga min(P, (s − s_min)·η_d). Opera todos los días.

Todo pronosticador recorta su entrada a lo disponible en `gate(d)` (CMg hasta el final de D−2)
aunque el backtest ya se la entregue truncada: doble guarda contra fugas.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from functools import lru_cache
from typing import Protocol

import numpy as np
import pandas as pd

from energia.bess import split
from energia.bess.battery import Battery
from energia.bess.contracts import day_index, last_complete_price_day


def _price_day_open(d: date) -> bool:
    """True si los precios del día `d` se pueden leer (no está protegido por `split`)."""
    try:
        split.check_price_stats_day(d)
    except split.FinalTestLocked:
        return False
    return True

# ---------------------------------------------------------------- utilidades


def available_at_gate(history: pd.Series, d: date) -> pd.Series:
    """Filas de `history` conocidas en `gate(d)`: horas que empiezan antes de D−1 00:00."""
    cutoff = day_index(last_complete_price_day(d) + timedelta(days=1))[0]
    pos = history.index.searchsorted(cutoff, side="left")
    return history.iloc[:pos]


def daily_profiles(history: pd.Series, first: date, last: date) -> tuple[list[date], np.ndarray]:
    """Matriz (días × 24) de precios por hora local entre `first` y `last` (incluidos).

    Una hora repetida (día de 25 h) se promedia; una hora faltante (día de 23 h o hueco) se
    rellena con la hora vecina. Días sin ningún dato se omiten.
    """
    if last < first or history.empty:
        return [], np.empty((0, 24))
    lo = day_index(first)[0]
    hi = day_index(last + timedelta(days=1))[0]
    i0, i1 = history.index.searchsorted([lo, hi], side="left")
    s = history.iloc[i0:i1]
    if s.empty:
        return [], np.empty((0, 24))
    idx = s.index
    frame = pd.DataFrame({"day": idx.date, "hour": idx.hour, "p": s.to_numpy(float)})
    wide = frame.pivot_table(index="day", columns="hour", values="p", aggfunc="mean")
    wide = wide.reindex(columns=range(24)).ffill(axis=1).bfill(axis=1)
    return list(wide.index), wide.to_numpy(float)


def expand_profile(profiles: dict[date, np.ndarray], idx: pd.DatetimeIndex) -> pd.Series:
    """Serie en `idx` tomando, para cada hora, el perfil de su día en la hora local."""
    days = idx.date
    hours = idx.hour
    vals = np.array([profiles[dd][hh] for dd, hh in zip(days, hours, strict=True)], dtype=float)
    return pd.Series(vals, index=idx)


@lru_cache(maxsize=8192)
def day_class(d: date) -> str:
    """Tipo de día para S3: `workday`, `saturday` o `sunday_holiday` (domingo o festivo).

    Usa `energia.features.calendar.day_type`: `holiday` y `bridge` (interferiado o puente) van
    con el domingo; `friday`, `eve` y `post_holiday` son laborales.
    """
    from energia.features.calendar import day_type

    t = day_type(d)
    if t in ("sunday", "holiday", "bridge"):
        return "sunday_holiday"
    if t == "saturday":
        return "saturday"
    return "workday"


# ---------------------------------------------------------------- pronosticadores


@dataclass
class LastAvailableDay:
    """S2: el perfil de D−2 para D y D+1."""

    name: str = "S2"

    def fit(self, history: pd.Series, until: datetime) -> None:  # sin parámetros
        return None

    def predict(self, d: date, history: pd.Series) -> pd.Series:
        h = available_at_gate(history, d)
        src = last_complete_price_day(d)
        days, mat = daily_profiles(h, src, src)
        if not days:
            raise ValueError(f"S2: no hay precios de {src} en la compuerta de {d}")
        prof = mat[0]
        idx = day_index(d, 2)
        return expand_profile({d: prof, d + timedelta(days=1): prof}, idx)


@dataclass
class SeasonalNaive:
    """S3: mediana por hora de los días del mismo tipo en las k semanas que terminan en D−2."""

    k: int = 4
    classify: Callable[[date], str] = field(default=day_class, repr=False)
    name: str = ""

    def __post_init__(self) -> None:
        if self.k < 1:
            raise ValueError("k ≥ 1")
        if not self.name:
            self.name = f"S3(k={self.k})"

    def fit(self, history: pd.Series, until: datetime) -> None:
        return None

    def predict(self, d: date, history: pd.Series) -> pd.Series:
        h = available_at_gate(history, d)
        last = last_complete_price_day(d)
        first = last - timedelta(days=7 * self.k - 1)
        days, mat = daily_profiles(h, first, last)
        if not days:
            raise ValueError(f"S3: no hay precios en la ventana de {d}")
        classes = np.array([self.classify(x) for x in days])
        profiles = {}
        for target in (d, d + timedelta(days=1)):
            sel = classes == self.classify(target)
            rows = mat[sel] if sel.any() else mat  # sin días del tipo: toda la ventana
            profiles[target] = np.median(rows, axis=0)
        return expand_profile(profiles, day_index(d, 2))


@dataclass
class Oracle:
    """S0r: pronóstico perfecto (precios reales de D y D+1) para el techo rodante 48/24.

    Guarda la serie real en el constructor; si D+1 no está en la serie, devuelve solo D.
    """

    prices: pd.Series = field(repr=False)
    name: str = "S0r"

    def fit(self, history: pd.Series, until: datetime) -> None:
        return None

    def predict(self, d: date, history: pd.Series) -> pd.Series:
        idx = day_index(d, 2)
        out = self.prices.reindex(idx)
        if out.iloc[: len(day_index(d))].isna().any():
            raise ValueError(f"Oracle: faltan precios reales de {d}")
        # Guarda: las horas de D+1 en un día protegido (p. ej. 2025-01-01 al planear el
        # 2024-12-31) no se leen; el plan de ese día usa solo D.
        dates = pd.Index(out.index.date)
        allowed = [_price_day_open(x) for x in dates]
        return out[allowed].dropna()


# ---------------------------------------------------------------- reglas


class RuleStrategy(Protocol):
    """Estrategia que decide carga y descarga sin LP."""

    name: str

    def fit(self, history: pd.Series, until: datetime) -> None: ...

    def actions(
        self, d: date, history: pd.Series, soc0: float, battery: Battery
    ) -> tuple[np.ndarray, np.ndarray]: ...


@dataclass(frozen=True)
class RuleBlocks:
    """Bloques de la regla: horas locales [start, start + len) de carga y de descarga."""

    charge_start: int
    charge_len: int
    discharge_start: int
    discharge_len: int

    def charge_hours(self) -> frozenset[int]:
        return frozenset(range(self.charge_start, self.charge_start + self.charge_len))

    def discharge_hours(self) -> frozenset[int]:
        return frozenset(range(self.discharge_start, self.discharge_start + self.discharge_len))


def rule_block_lengths(battery: Battery) -> tuple[int, int]:
    """(⌈h/η_c⌉, h) en horas; h = duración (redondeada hacia arriba si no es entera)."""
    h = math.ceil(battery.duration_h - 1e-9)
    n_c = math.ceil(battery.duration_h / battery.eta_charge - 1e-9)
    if n_c + h > 24:
        raise ValueError(f"los bloques ({n_c} + {h} h) no caben en 24 h")
    return n_c, h


def fit_rule_blocks(profile: np.ndarray, battery: Battery) -> RuleBlocks:
    """Bloques de la regla sobre un perfil medio de 24 h (sin envolver la medianoche)."""
    p = np.asarray(profile, dtype=float)
    if p.shape != (24,) or not np.all(np.isfinite(p)):
        raise ValueError("el perfil debe tener 24 valores finitos")
    n_c, n_d = rule_block_lengths(battery)
    mc = np.convolve(p, np.ones(n_c) / n_c, mode="valid")  # media del bloque que parte en i
    md = np.convolve(p, np.ones(n_d) / n_d, mode="valid")
    ic, idd = int(np.argmin(mc)), int(np.argmax(md))
    if ic + n_c <= idd or idd + n_d <= ic:
        return RuleBlocks(ic, n_c, idd, n_d)
    best, pair = -np.inf, None
    for i in range(len(mc)):
        for j in range(len(md)):
            if i + n_c <= j or j + n_d <= i:
                v = md[j] - mc[i]
                if v > best + 1e-12:
                    best, pair = v, (i, j)
    assert pair is not None
    return RuleBlocks(pair[0], n_c, pair[1], n_d)


def execute_rule(
    blocks: RuleBlocks, hours: np.ndarray, soc0: float, battery: Battery
) -> tuple[np.ndarray, np.ndarray]:
    """Carga y descarga (MW) en las horas locales `hours`, respetando SoC y eficiencias."""
    ch, dh = blocks.charge_hours(), blocks.discharge_hours()
    b = battery
    s = float(soc0)
    c = np.zeros(len(hours))
    dis = np.zeros(len(hours))
    for t, hh in enumerate(hours):
        if hh in ch:
            c[t] = max(0.0, min(b.power_mw, (b.soc_max_mwh - s) / b.eta_charge))
            s += b.eta_charge * c[t]
        elif hh in dh:
            dis[t] = max(0.0, min(b.power_mw, (s - b.soc_min_mwh) * b.eta_discharge))
            s -= dis[t] / b.eta_discharge
        s = min(max(s, b.soc_min_mwh), b.soc_max_mwh)
    return c, dis


@dataclass
class SimpleRule:
    """S1a (congelada) o S1b (recalibrada el día 1 de cada mes con 365 días)."""

    mode: str = "monthly"  # "frozen" o "monthly"
    fit_start: date | None = None
    fit_end: date | None = None
    lookback_days: int = 365
    name: str = ""
    _blocks: dict[object, RuleBlocks] = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        if self.mode not in ("frozen", "monthly"):
            raise ValueError(f"modo desconocido: {self.mode!r}")
        if self.mode == "frozen" and (self.fit_start is None or self.fit_end is None):
            raise ValueError("S1a necesita fit_start y fit_end")
        if not self.name:
            self.name = "S1a" if self.mode == "frozen" else "S1b"

    @classmethod
    def frozen(cls, fit_start: date, fit_end: date) -> SimpleRule:
        return cls(mode="frozen", fit_start=fit_start, fit_end=fit_end)

    @classmethod
    def monthly(cls, lookback_days: int = 365) -> SimpleRule:
        return cls(mode="monthly", lookback_days=lookback_days)

    def _profile(self, history: pd.Series, first: date, last: date) -> np.ndarray:
        days, mat = daily_profiles(history, first, last)
        if not days:
            raise ValueError(f"{self.name}: sin precios entre {first} y {last}")
        return mat.mean(axis=0)

    def fit(self, history: pd.Series, until: datetime) -> None:
        """Vacía la caché de bloques; en S1a, verifica que el ajuste termine antes de `until`."""
        self._blocks.clear()
        if self.mode != "frozen":
            return None
        assert self.fit_end is not None
        end_ts = day_index(self.fit_end + timedelta(days=1))[0]
        if end_ts > pd.Timestamp(until):
            raise ValueError(f"S1a: el ajuste termina después de la compuerta {until}")
        return None

    def blocks_for(self, d: date, history: pd.Series, battery: Battery) -> RuleBlocks:
        """Bloques vigentes para el día `d` (con caché por batería y mes)."""
        if self.mode == "frozen":
            key: object = ("frozen", battery)
            if key not in self._blocks:
                assert self.fit_start is not None and self.fit_end is not None
                h = available_at_gate(history, d)
                prof = self._profile(h, self.fit_start, self.fit_end)
                self._blocks[key] = fit_rule_blocks(prof, battery)
            return self._blocks[key]
        first_of_month = d.replace(day=1)
        key = (first_of_month, battery)
        if key not in self._blocks:
            # disponible en la compuerta del día 1: hasta el día 1 − 2
            h = available_at_gate(history, first_of_month)
            last = last_complete_price_day(first_of_month)
            prof = self._profile(h, last - timedelta(days=self.lookback_days - 1), last)
            self._blocks[key] = fit_rule_blocks(prof, battery)
        return self._blocks[key]

    def actions(
        self, d: date, history: pd.Series, soc0: float, battery: Battery
    ) -> tuple[np.ndarray, np.ndarray]:
        blocks = self.blocks_for(d, history, battery)
        return execute_rule(blocks, day_index(d).hour.to_numpy(), soc0, battery)
