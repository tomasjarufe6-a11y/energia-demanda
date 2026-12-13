"""Pisos y baselines serios (SINTESIS D13, pasos 1 y 2).

- `NaiveWeekly`: misma hora local de D−7 (ingenuo semanal con compuerta).
- `SameType4w`: promedio de la misma hora en las últimas 4 semanas del mismo tipo de día.
- `TaoVanilla`: OLS de Hong (2010): tendencia, mes, día de la semana × hora, temperatura
  (polinomio cúbico) × hora y × mes. `TaoVanilla(recency=True)` agrega el efecto de recencia
  (Wang, Liu y Hong 2016): rezagos de 1–3 h y media de las 24 h previas de la temperatura,
  (lineal y cuadrática) × hora. Temperatura: `temp_nat` (ponderada por población).
- `LightGBMMinimal`: calendario + rezagos con compuerta + temperatura de un punto (`temp_pt`),
  con `deterministic=True`, `num_threads=1` y semilla fija.
"""

from __future__ import annotations

from datetime import date
from typing import Any

import numpy as np
import pandas as pd
from scipy.linalg import lstsq

from energia.backtest import History, Model
from energia.features.build import FeatureMatrix
from energia.features.calendar import DAY_TYPES

SEED = 20261213
TREND_ORIGIN = pd.Timestamp("2018-01-01")


class InsufficientHistory(RuntimeError):
    """La historia con todas las variables no alcanza para ajustar el modelo."""


class NaiveWeekly(Model):
    name = "naive_weekly"

    def predict(self, day: date, features: FeatureMatrix) -> np.ndarray:
        return features.X["y_lag7d"].to_numpy(dtype=float)


class SameType4w(Model):
    name = "same_type_4w"

    def predict(self, day: date, features: FeatureMatrix) -> np.ndarray:
        return features.X["y_same_type_4w"].to_numpy(dtype=float)


# --------------------------------------------------------------------------- Tao Hong
def _dummies(codes: np.ndarray, n: int, drop_first: bool = True) -> np.ndarray:
    m = np.zeros((len(codes), n))
    m[np.arange(len(codes)), codes] = 1.0
    return m[:, 1:] if drop_first else m


def vanilla_design(X: pd.DataFrame, recency: bool = False, temp: str = "temp_nat"
                   ) -> tuple[np.ndarray, np.ndarray]:
    """Matriz de diseño del vanilla (y recencia); devuelve (diseño, filas completas)."""
    dl = pd.to_datetime(pd.Series(X["date_local"]).astype(str))
    trend = ((dl - TREND_ORIGIN).dt.days.to_numpy() / 365.25)
    month = dl.dt.month.to_numpy() - 1
    hour = X["hour_local"].to_numpy().astype(int)
    wd = X["weekday"].to_numpy().astype(int)
    t = (X[temp].to_numpy(dtype=float) - 15.0) / 10.0
    H = _dummies(hour, 24, drop_first=False)
    M = _dummies(month, 12, drop_first=False)
    poly = np.column_stack([t, t ** 2, t ** 3])
    blocks = [np.ones((len(X), 1)), trend[:, None], M[:, 1:],
              _dummies(wd * 24 + hour, 168),
              (H[:, :, None] * poly[:, None, :]).reshape(len(X), -1),
              (M[:, :, None] * poly[:, None, :]).reshape(len(X), -1)]
    cols_used = [t]
    if recency:
        for c in ("temp_nat_lag1h", "temp_nat_lag2h", "temp_nat_lag3h", "temp_nat_ma24h"):
            r = (X[c].to_numpy(dtype=float) - 15.0) / 10.0
            rp = np.column_stack([r, r ** 2])
            blocks.append((H[:, :, None] * rp[:, None, :]).reshape(len(X), -1))
            cols_used.append(r)
    D = np.hstack(blocks)
    ok = np.all(np.isfinite(np.column_stack(cols_used)), axis=1)
    return D, ok


class TaoVanilla(Model):
    requires_fit = True
    needs_weather = True
    min_train_days = 28

    def __init__(self, recency: bool = False):
        self.recency = recency
        self.name = "tao_vanilla_recency" if recency else "tao_vanilla"
        self.coef: np.ndarray | None = None

    def fit(self, history: History) -> None:
        fm, y = history.training_set()
        D, ok = vanilla_design(fm.X, self.recency)
        ok &= np.isfinite(y)
        if ok.sum() < 24 * self.min_train_days:
            raise InsufficientHistory(
                f"{self.name}: {ok.sum()} horas con temperatura y demanda al {history.as_of} "
                f"(mínimo {24 * self.min_train_days}); ¿falta clima de entrenamiento? "
                "(--train-weather era5)")
        A = D[ok]
        used = np.any(A != 0, axis=0)  # columnas sin datos (p. ej., meses no vistos) → 0
        coef = np.zeros(D.shape[1])
        coef[used], *_ = lstsq(A[:, used], y[ok], lapack_driver="gelsy", check_finite=False)
        self.coef = coef

    def predict(self, day: date, features: FeatureMatrix) -> np.ndarray:
        if self.coef is None:
            raise RuntimeError(f"{self.name}: predict antes de fit")
        D, ok = vanilla_design(features.X, self.recency)
        out = D @ self.coef
        out[~ok] = np.nan
        return out

    def params(self) -> dict[str, Any]:
        return {"recency": self.recency, "temp": "temp_nat"}


# --------------------------------------------------------------------------- LightGBM
LGBM_FEATURES = [
    "hour_local", "weekday", "doy_sin", "doy_cos", "is_holiday", "day_type_code",
    "peak_hour", "y_lag2d", "y_lag7d", "y_lag14d", "y_same_type_4w", "y_level7d",
    "y_level28d", "temp_pt",
]
LGBM_PARAMS: dict[str, Any] = {
    "objective": "regression",
    "learning_rate": 0.05,
    "num_leaves": 31,
    "min_data_in_leaf": 20,
    "feature_fraction": 1.0,
    "bagging_fraction": 1.0,
    "deterministic": True,
    "force_row_wise": True,
    "num_threads": 1,
    "seed": SEED,
    "verbosity": -1,
}
LGBM_ROUNDS = 300


def lgbm_matrix(X: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=X.index)
    for c in LGBM_FEATURES:
        if c == "day_type_code":
            out[c] = pd.Categorical(X["day_type"], categories=DAY_TYPES).codes.astype(float)
        else:
            out[c] = X[c].astype(float)
    return out


class LightGBMMinimal(Model):
    name = "lgbm_minimal"
    requires_fit = True
    needs_weather = True

    def __init__(self, rounds: int = LGBM_ROUNDS, params: dict[str, Any] | None = None):
        self.rounds = rounds
        self.lgb_params = {**LGBM_PARAMS, **(params or {})}
        self.booster = None

    def fit(self, history: History) -> None:
        import lightgbm as lgb

        fm, y = history.training_set()
        Xm = lgbm_matrix(fm.X)
        ok = np.isfinite(y)
        if ok.sum() < 24 * 14:
            raise InsufficientHistory(f"{self.name}: solo {ok.sum()} horas de historia")
        ds = lgb.Dataset(Xm[ok].to_numpy(), label=y[ok], feature_name=LGBM_FEATURES,
                         params={"verbosity": -1}, free_raw_data=True)
        self.booster = lgb.train(self.lgb_params, ds, num_boost_round=self.rounds)

    def predict(self, day: date, features: FeatureMatrix) -> np.ndarray:
        if self.booster is None:
            raise RuntimeError(f"{self.name}: predict antes de fit")
        return self.booster.predict(lgbm_matrix(features.X).to_numpy())

    def params(self) -> dict[str, Any]:
        return {"rounds": self.rounds, "features": LGBM_FEATURES, **self.lgb_params}


REGISTRY = {
    "naive_weekly": NaiveWeekly,
    "same_type_4w": SameType4w,
    "tao_vanilla": lambda: TaoVanilla(recency=False),
    "tao_vanilla_recency": lambda: TaoVanilla(recency=True),
    "lgbm_minimal": LightGBMMinimal,
}
