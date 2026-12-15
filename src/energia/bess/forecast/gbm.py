"""LightGBM sobre la tabla de `features.py` (PLAN.md C.4 S4; informe 06 §4, nivel 2).

Un solo modelo para las 48 horas del plan: la hora de reloj (`hour_num`, `hour_sin`,
`hour_cos`) y el adelanto (`lead_num`) son variables. Usa las columnas angostas de la tabla
(rezagos D−2, D−3 y T−7 de la misma hora, estadísticos de la semana anterior disponible,
calendario) y los ganchos exógenos que existan; con `wide=True` agrega además los 72 valores
de los tres días de rezago.

Objetivo en escala asinh robusta (la misma de LEAR, ajustada a la ventana) para que las horas
cercanas a cero y los picos no dominen la pérdida; `transform="none"` lo desactiva.

Determinista: semilla fija, `deterministic=True`, `force_row_wise=True` y `num_threads=1`.
Cumple `contracts.PriceForecaster`.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime
from typing import Any

import numpy as np
import pandas as pd

from energia.bess.forecast.features import (
    CALENDAR_COLUMNS,
    HOURS,
    LEADS,
    PRICE_COLUMNS,
    WIDE_PREFIXES,
    ExogenousForecast,
    FeatureTable,
    check_predict_gate,
    feature_matrix_for_training,
    predict_table,
    to_hourly,
)
from energia.bess.forecast.lear import AsinhScaler

SEED = 20261215
DEFAULT_PARAMS: dict[str, Any] = {
    "objective": "regression",
    "learning_rate": 0.05,
    "num_leaves": 31,
    "min_data_in_leaf": 40,
    "feature_fraction": 0.9,
    "bagging_fraction": 0.9,
    "bagging_freq": 1,
    "lambda_l2": 1.0,
    "deterministic": True,
    "force_row_wise": True,
    "num_threads": 1,
    "verbosity": -1,
}


class LGBMForecaster:
    """LightGBM para las 48 h con la hora como variable. Ver el docstring del módulo."""

    def __init__(
        self,
        window_days: int = 728,
        rounds: int = 400,
        hooks: Sequence[ExogenousForecast] = (),
        wide: bool = False,
        transform: str = "asinh",
        seed: int = SEED,
        params: dict[str, Any] | None = None,
        name: str = "lgbm",
    ) -> None:
        if transform not in ("asinh", "none"):
            raise ValueError("transform debe ser 'asinh' o 'none'")
        self.window_days = int(window_days)
        self.rounds = int(rounds)
        self.hooks = tuple(hooks)
        self.wide = bool(wide)
        self.transform = transform
        self.seed = int(seed)
        self.params = {**DEFAULT_PARAMS, **(params or {})}
        self.params.update(
            seed=self.seed, bagging_seed=self.seed, feature_fraction_seed=self.seed,
            data_random_seed=self.seed,
        )
        self.name = name
        self.fitted_until: datetime | None = None
        self.booster_ = None
        self.columns_: list[str] = []
        self.scaler_: AsinhScaler | None = None
        self.log_: list[str] = []

    def _columns(self, table: FeatureTable) -> list[str]:
        cols = list(PRICE_COLUMNS) + list(CALENDAR_COLUMNS)
        if self.wide:
            cols += [f"{p}_h{h:02d}" for p in WIDE_PREFIXES for h in range(HOURS)]
        for hk in self.hooks:
            cols += [c for c in (hk.name, f"{hk.name}_daymean") if c in table.feature_names]
        return cols

    def fit(self, history: pd.Series, until: datetime) -> None:
        import lightgbm as lgb

        table = feature_matrix_for_training(
            history, until, hooks=self.hooks, wide=self.wide, max_days=self.window_days
        )
        self.log_ = list(table.log)
        self.columns_ = self._columns(table)
        X = table.X[self.columns_].to_numpy(dtype=float)
        y = table.y.to_numpy(dtype=float)
        if self.transform == "asinh":
            self.scaler_ = AsinhScaler.fit(y)
            y = self.scaler_.transform(y)
        else:
            self.scaler_ = None
        ds = lgb.Dataset(X, label=y, feature_name=self.columns_, free_raw_data=True)
        self.booster_ = lgb.train(self.params, ds, num_boost_round=self.rounds)
        self.fitted_until = until

    def predict_matrix(self, d: date, history: pd.Series) -> np.ndarray:
        check_predict_gate(d, self.fitted_until)
        table = predict_table(d, history, hooks=self.hooks, wide=self.wide)
        miss = [c for c in self.columns_ if c not in table.X.columns]
        if miss:
            raise ValueError(f"faltan columnas del ajuste en la compuerta de {d}: {miss}")
        z = self.booster_.predict(table.X[self.columns_].to_numpy(dtype=float))
        p = self.scaler_.inverse(z) if self.scaler_ is not None else z
        out = np.zeros((len(LEADS), HOURS))
        out[table.X["lead"].to_numpy(), table.X["hour"].to_numpy()] = p
        return out

    def predict(self, d: date, history: pd.Series) -> pd.Series:
        return to_hourly(d, self.predict_matrix(d, history))
