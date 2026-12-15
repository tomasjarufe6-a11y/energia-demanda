"""LEAR con transformación asinh y ensamble de ventanas (PLAN.md C.4 S4; informe 06 §3–§4).

LEAR (Lago et al. 2021, reimplementado; `epftoolbox` es AGPL-3.0): una regresión lineal con
LASSO **por hora** (y aquí también por adelanto: D y D+1 tienen modelos distintos, porque el
último dato conocido está a 2 o a 3 días). Por cada (adelanto k, hora h):

- variables: los 24 valores de D−2, D−3 y T−7 (`wide=True` de `features.py`), el tipo de día
  (one-hot) y, si existen, los ganchos exógenos de la hora h y su media diaria;
- transformación asinh con escala robusta de la ventana (informe 06 §3, lectura (a)):
  z = asinh((p − mediana) / (MAD/0,6745)); se aplica al objetivo y a las variables de precio, y
  se invierte con sinh. Las demás variables se estandarizan (media y desviación de la ventana);
- LASSO con λ elegido por AIC (`LassoLarsIC`). La varianza del ruido se fija con el residuo
  del ingenuo semanal (T−7) en la misma escala, para que funcione también con ventanas más
  cortas que el número de variables (56 días < 85 variables). Esto penaliza algo más que la
  estimación por MCO: es una elección propia, declarada;
- la predicción en escala z se recorta al rango de los objetivos de la ventana ± 25 % antes de
  invertir (sinh amplifica de forma exponencial cualquier extrapolación);
- ensamble: promedio, en precios, de los modelos de cada ventana de calibración (`windows`,
  en días; por defecto 56, 84, 364 y 728, adaptados a la historia disponible). Una ventana más
  larga que la historia se omite si no alcanza `min_window` y se registra.

Cumple `contracts.PriceForecaster`: `fit(history, until)` usa solo precios disponibles en
`until`; `predict(d, history)` usa solo la información de `gate(d)` y falla si el ajuste es
posterior a esa compuerta.
"""

from __future__ import annotations

import warnings
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date, datetime

import numpy as np
import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LassoLarsIC

from energia.bess.forecast.features import (
    HOURS,
    LEADS,
    WIDE_PREFIXES,
    ExogenousForecast,
    FeatureTable,
    check_predict_gate,
    feature_matrix_for_training,
    predict_table,
    to_hourly,
)
from energia.features.calendar import DAY_TYPES

MAD_TO_SD = 0.6745
DEFAULT_WINDOWS = (56, 84, 364, 728)
#: Margen (fracción del rango) al recortar z antes de invertir sinh: una variable fuera de rango
#: no debe producir un precio que crece exponencialmente.
Z_MARGIN = 0.25


@dataclass(frozen=True)
class AsinhScaler:
    """z = asinh((p − loc) / scale), con loc = mediana y scale = MAD/0,6745 de la ventana."""

    loc: float
    scale: float

    @classmethod
    def fit(cls, prices: np.ndarray) -> AsinhScaler:
        p = np.asarray(prices, dtype=float)
        p = p[np.isfinite(p)]
        loc = float(np.median(p))
        mad = float(np.median(np.abs(p - loc))) / MAD_TO_SD
        if not mad > 1e-9:
            mad = float(np.std(p)) or 1.0
        return cls(loc, mad)

    def transform(self, p: np.ndarray) -> np.ndarray:
        return np.arcsinh((np.asarray(p, dtype=float) - self.loc) / self.scale)

    def inverse(self, z: np.ndarray) -> np.ndarray:
        return self.loc + self.scale * np.sinh(np.asarray(z, dtype=float))


def _price_cols() -> list[str]:
    return [f"{p}_h{h:02d}" for p in WIDE_PREFIXES for h in range(HOURS)]


@dataclass
class _HourModel:
    coef: np.ndarray
    intercept: float
    mu: np.ndarray
    sd: np.ndarray
    n_nonzero: int


@dataclass
class _WindowModel:
    window: int
    n_days: int
    scaler: AsinhScaler
    z_bounds: tuple[float, float] = (-np.inf, np.inf)
    hour_models: dict[tuple[int, int], _HourModel] = field(default_factory=dict)


class LEARForecaster:
    """LEAR-asinh con ensamble de ventanas. Ver el docstring del módulo."""

    def __init__(
        self,
        windows: Sequence[int] = DEFAULT_WINDOWS,
        hooks: Sequence[ExogenousForecast] = (),
        min_window: int = 28,
        criterion: str = "aic",
        name: str = "lear",
    ) -> None:
        if not windows or any(int(w) < 7 for w in windows):
            raise ValueError("cada ventana debe tener al menos 7 días")
        self.windows = tuple(sorted(int(w) for w in windows))
        self.hooks = tuple(hooks)
        self.min_window = int(min_window)
        self.criterion = criterion
        self.name = name
        self.fitted_until: datetime | None = None
        self.models_: list[_WindowModel] = []
        self.columns_: list[str] = []
        self.log_: list[str] = []

    # ------------------------------------------------------------ columnas
    def _columns(self, table: FeatureTable) -> tuple[list[str], list[str], list[str]]:
        price = _price_cols()
        dts = [f"dt_{t}" for t in DAY_TYPES]
        hook_cols = [
            c for c in table.feature_names
            if any(c == h.name or c == f"{h.name}_daymean" for h in self.hooks)
        ]
        return price, dts, hook_cols

    def _arrays(self, table: FeatureTable) -> tuple[np.ndarray, np.ndarray]:
        """(variables de precio, otras variables) como arreglos."""
        price, dts, hook_cols = self._columns(table)
        Xp = table.X[price].to_numpy(dtype=float)
        Xo = table.X[dts + hook_cols].to_numpy(dtype=float)
        return Xp, Xo

    @staticmethod
    def _design(Xp: np.ndarray, Xo: np.ndarray, scaler: AsinhScaler) -> np.ndarray:
        return np.hstack([scaler.transform(Xp), Xo])

    # ------------------------------------------------------------ ajuste
    def fit(self, history: pd.Series, until: datetime) -> None:
        """Recalibra todas las ventanas con los precios disponibles en `until`."""
        table = feature_matrix_for_training(
            history, until, hooks=self.hooks, wide=True, max_days=max(self.windows) + 1
        )
        self.log_ = list(table.log)
        price, dts, hook_cols = self._columns(table)
        if len(self.hooks) and len(hook_cols) < 2 * len(self.hooks):
            self.log_.append("LEAR: algún gancho se omitió en el ajuste")
        self.columns_ = price + dts + hook_cols
        X = table.X
        Xp, Xo = self._arrays(table)
        naive_cols = [price.index(f"pw_h{h:02d}") for h in range(HOURS)]
        issue = X["issue_day"].to_numpy()
        lead = X["lead"].to_numpy()
        hour = X["hour"].to_numpy()
        y = table.y.to_numpy()
        days_all = np.array(sorted(set(issue)))
        self.models_ = []
        for w in self.windows:
            n_avail = len(days_all)
            if n_avail < w and n_avail < self.min_window:
                self.log_.append(f"LEAR: ventana {w} omitida ({n_avail} días disponibles)")
                continue
            if n_avail < w:
                if any(m.n_days == n_avail for m in self.models_):
                    self.log_.append(f"LEAR: ventana {w} igual a una más corta; omitida")
                    continue
                self.log_.append(f"LEAR: ventana {w} recortada a {n_avail} días")
            first = days_all[max(0, n_avail - w)]
            in_w = issue >= first
            scaler = AsinhScaler.fit(y[in_w & (lead == 0)])
            zy = scaler.transform(y[in_w])
            margin = Z_MARGIN * float(zy.max() - zy.min())
            wm = _WindowModel(
                window=w, n_days=min(w, n_avail), scaler=scaler,
                z_bounds=(float(zy.min()) - margin, float(zy.max()) + margin),
            )
            for k in LEADS:
                for h in range(HOURS):
                    rows = np.flatnonzero(in_w & (lead == k) & (hour == h))
                    if len(rows) < 7:
                        continue
                    wm.hour_models[(k, h)] = self._fit_hour(
                        self._design(Xp[rows], Xo[rows], scaler),
                        scaler.transform(y[rows]),
                        scaler.transform(Xp[rows, naive_cols[h]]),
                    )
            if len(wm.hour_models) < len(LEADS) * HOURS:
                self.log_.append(f"LEAR: ventana {w} con modelos incompletos; omitida")
                continue
            self.models_.append(wm)
        if not self.models_:
            raise ValueError("LEAR: ninguna ventana tiene datos suficientes")
        self.fitted_until = until

    def _fit_hour(self, Xd: np.ndarray, yz: np.ndarray, naive: np.ndarray) -> _HourModel:
        mu = Xd.mean(axis=0)
        sd = Xd.std(axis=0)
        keep = sd > 1e-9  # columnas constantes en la ventana (p. ej. un tipo de día ausente)
        sd[~keep] = 1.0
        Z = (Xd - mu) / sd
        noise = float(np.var(yz - naive)) or float(np.var(yz)) or 1e-6
        m = LassoLarsIC(criterion=self.criterion, noise_variance=noise, fit_intercept=True)
        with warnings.catch_warnings():
            # LARS avisa de regresores degenerados con ventanas cortas; el ajuste sigue siendo
            # válido (descarta el regresor) y es determinista.
            warnings.simplefilter("ignore", ConvergenceWarning)
            m.fit(Z[:, keep], yz)
        coef = np.zeros(Xd.shape[1])
        coef[keep] = m.coef_
        return _HourModel(coef, float(m.intercept_), mu, sd, int((coef != 0).sum()))

    # ------------------------------------------------------------ pronóstico
    def predict_matrix(self, d: date, history: pd.Series) -> np.ndarray:
        """Pronóstico (2, 24) por adelanto y hora de reloj, promedio de las ventanas."""
        check_predict_gate(d, self.fitted_until)
        table = predict_table(d, history, hooks=self.hooks, wide=True)
        miss = [c for c in self.columns_ if c not in table.X.columns]
        extra = [c for c in self._columns(table)[2] if c not in self.columns_]
        if miss or extra:
            raise ValueError(
                f"faltan columnas del ajuste en la compuerta de {d}: {miss}; nuevas: {extra}"
            )
        Xp, Xo = self._arrays(table)
        lead = table.X["lead"].to_numpy()
        hour = table.X["hour"].to_numpy()
        out = np.zeros((len(self.models_), len(LEADS), HOURS))
        for i, wm in enumerate(self.models_):
            Xd = self._design(Xp, Xo, wm.scaler)
            for r in range(len(Xd)):
                k, h = int(lead[r]), int(hour[r])
                hm = wm.hour_models[(k, h)]
                z = ((Xd[r] - hm.mu) / hm.sd) @ hm.coef + hm.intercept
                out[i, k, h] = wm.scaler.inverse(np.clip(z, *wm.z_bounds))
        return out.mean(axis=0)

    def predict(self, d: date, history: pd.Series) -> pd.Series:
        return to_hourly(d, self.predict_matrix(d, history))
