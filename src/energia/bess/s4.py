"""S4: una sola configuración del pronóstico propio, elegida en la validación que decide.

Ficha C01 (adenda): S4 es una configuración elegida entre {LEAR, LightGBM, promedio de ambos}
× {con ganchos de demanda de B y solar, sin ganchos}, por **captura del backtest 48/24** en
2024-03-15 → 2024-12-31. Ventanas de LEAR e hiperparámetros de LightGBM: los valores por
omisión del código. Se congela con SHA antes de abrir.

Aquí también viven las selecciones que usan el mismo backtest:
- `select_by_backtest`: corre el backtest 48/24 (recalibración mensual) de cada candidata en la
  validación que decide y elige por captura (o por regret; con el mismo techo, el orden es el
  mismo). **Solo acepta días de la validación que decide**: falla con cualquier otro rango.
- `select_s4`, `select_s3_k` (k ∈ {1, 2, 3, 4, 6, 8}) y `twin_backtest_regret` (el gancho de
  `dfl.select_twins` para S4g y S5, con el mismo criterio de regret).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal

import numpy as np
import pandas as pd

from energia.bess import split
from energia.bess.backtest import Refit, Solver, ceiling_global, run
from energia.bess.battery import Battery
from energia.bess.forecast.features import ExogenousForecast, check_predict_gate, to_hourly
from energia.bess.forecast.gbm import LGBMForecaster
from energia.bess.forecast.lear import LEARForecaster
from energia.bess.strategies import SeasonalNaive

Model = Literal["lear", "lgbm", "mean"]
DECIDE_WINDOW = (split.VAL_DECIDE_START, split.VAL_END)
S3_KS = (1, 2, 3, 4, 6, 8)


@dataclass(frozen=True)
class S4Config:
    """Una configuración de S4: modelo y si usa los ganchos exógenos."""

    model: Model
    hooks: bool

    def __post_init__(self) -> None:
        if self.model not in ("lear", "lgbm", "mean"):
            raise ValueError(f"modelo desconocido: {self.model!r}")

    @property
    def label(self) -> str:
        return f"{self.model}{'+hooks' if self.hooks else ''}"


S4_GRID: tuple[S4Config, ...] = tuple(
    S4Config(m, h) for m in ("lear", "lgbm", "mean") for h in (True, False)
)


class S4:
    """Envoltorio de la configuración elegida de S4 (cumple `contracts.PriceForecaster`).

    `mean` promedia, hora a hora, los pronósticos de LEAR y LightGBM. Con `config.hooks`,
    los componentes reciben `hooks` (demanda de B y solar); sin ganchos, ninguno.
    `lear_kwargs` y `lgbm_kwargs` solo se usan en ensayos sintéticos (por omisión, los valores
    por omisión del código, como pide la ficha).
    """

    name = "S4"

    def __init__(
        self,
        config: S4Config,
        hooks: Sequence[ExogenousForecast] = (),
        *,
        lear_kwargs: Mapping | None = None,
        lgbm_kwargs: Mapping | None = None,
        name: str = "S4",
    ) -> None:
        if config.hooks and not hooks:
            raise ValueError("la configuración usa ganchos y no se entregó ninguno")
        self.config = config
        self.name = name
        self.hooks = tuple(hooks) if config.hooks else ()
        self.lear_kwargs = dict(lear_kwargs or {})
        self.lgbm_kwargs = dict(lgbm_kwargs or {})
        self.components: list = []
        if config.model in ("lear", "mean"):
            self.components.append(LEARForecaster(hooks=self.hooks, **self.lear_kwargs))
        if config.model in ("lgbm", "mean"):
            self.components.append(LGBMForecaster(hooks=self.hooks, **self.lgbm_kwargs))
        self.fitted_until: datetime | None = None

    def __repr__(self) -> str:
        return (
            f"S4(config={self.config.label}, hooks={[h.name for h in self.hooks]}, "
            f"lear_kwargs={self.lear_kwargs}, lgbm_kwargs={self.lgbm_kwargs})"
        )

    def fit(self, history: pd.Series, until: datetime) -> None:
        for c in self.components:
            c.fit(history, until)
        self.fitted_until = until

    def predict_matrix(self, d: date, history: pd.Series) -> np.ndarray:
        check_predict_gate(d, self.fitted_until)
        return np.mean([c.predict_matrix(d, history) for c in self.components], axis=0)

    def predict(self, d: date, history: pd.Series) -> pd.Series:
        return to_hourly(d, self.predict_matrix(d, history))


# ---------------------------------------------------------------- selección


def check_decide_window(
    start: date, end: date, window: tuple[date, date] = DECIDE_WINDOW
) -> None:
    """Falla si [start, end] no está dentro de la validación que decide."""
    if end < start or start < window[0] or end > window[1]:
        raise ValueError(
            f"la selección solo acepta días de la validación que decide "
            f"({window[0]} → {window[1]}); recibió {start} → {end}"
        )


def select_by_backtest(
    factories: Mapping[str, Callable[[], object]],
    prices: pd.Series,
    battery: Battery,
    start: date,
    end: date,
    *,
    criterion: Literal["capture", "regret"] = "capture",
    refit: Refit = "monthly",
    window: tuple[date, date] = DECIDE_WINDOW,
    solver: Solver = "linprog",
    history_prices: pd.Series | None = None,
) -> tuple[str, pd.DataFrame, dict]:
    """Backtest 48/24 de cada candidata en la validación que decide y elección.

    Captura = Σ M_s / Σ M_S0 (máxima gana); regret = Σ (M_S0 − M_s) (mínimo gana). Empates:
    la primera en el orden de `factories`. Devuelve (clave elegida, tabla, márgenes diarios).
    """
    check_decide_window(start, end, window)
    if criterion not in ("capture", "regret"):
        raise ValueError(f"criterio desconocido: {criterion!r}")
    s0 = ceiling_global(prices, battery, start, end, solver=solver).margins
    rows, margins = [], {}
    for key, make in factories.items():
        res = run(make(), prices, battery, start, end, solver=solver, refit=refit,
                  history_prices=history_prices)
        m = res.margins
        margins[key] = m
        rows.append({
            "candidate": key,
            "capture": float(m.sum() / s0.sum()),
            "regret_usd": float((s0 - m).sum()),
            "fits": len(res.meta["fits"]),
        })
    tab = pd.DataFrame(rows).set_index("candidate")
    best = tab["capture"].idxmax() if criterion == "capture" else tab["regret_usd"].idxmin()
    margins["S0"] = s0
    return str(best), tab, margins


def select_s4(
    prices: pd.Series,
    battery: Battery,
    start: date,
    end: date,
    hooks: Sequence[ExogenousForecast],
    *,
    grid: Sequence[S4Config] = S4_GRID,
    window: tuple[date, date] = DECIDE_WINDOW,
    lear_kwargs: Mapping | None = None,
    lgbm_kwargs: Mapping | None = None,
    **kw,
) -> tuple[S4Config, pd.DataFrame, dict]:
    """S4 por captura del backtest 48/24 (recalibración mensual) en la validación que decide.

    Devuelve (configuración, tabla, márgenes diarios por etiqueta y "S0")."""
    check_decide_window(start, end, window)
    by_label = {c.label: c for c in grid}
    factories = {
        c.label: (lambda c=c: S4(c, hooks, lear_kwargs=lear_kwargs, lgbm_kwargs=lgbm_kwargs))
        for c in grid
    }
    best, tab, margins = select_by_backtest(
        factories, prices, battery, start, end, criterion="capture", window=window, **kw
    )
    return by_label[best], tab, margins


def select_s3_k(
    prices: pd.Series,
    battery: Battery,
    start: date,
    end: date,
    *,
    ks: Sequence[int] = S3_KS,
    window: tuple[date, date] = DECIDE_WINDOW,
    **kw,
) -> tuple[int, pd.DataFrame, dict]:
    """k de S3 por captura en la validación que decide (devuelve también los márgenes)."""
    factories = {str(k): (lambda k=k: SeasonalNaive(k=k)) for k in ks}
    best, tab, margins = select_by_backtest(
        factories, prices, battery, start, end, criterion="capture", window=window, **kw
    )
    return int(best), tab, margins


def twin_backtest_regret(
    prices: pd.Series,
    battery: Battery,
    start: date,
    end: date,
    *,
    window: tuple[date, date] = DECIDE_WINDOW,
    refit: Refit = "monthly",
    solver: Solver = "linprog",
    history_prices: pd.Series | None = None,
) -> Callable[[object], float]:
    """Gancho de `dfl.select_twins`: regret del backtest 48/24 de la candidata congelada.

    La candidata (ya ajustada con early stopping) se congela con `frozen()` y se corre con la
    recalibración mensual; el regret es Σ (M_S0 − M_s) en [start, end]. El gancho guarda los
    márgenes diarios de cada candidata en `gancho.margins[id(candidata)]` y el techo en
    `gancho.ceiling`.
    """
    check_decide_window(start, end, window)
    s0 = ceiling_global(prices, battery, start, end, solver=solver).margins

    def _regret(model) -> float:
        strat = model.frozen() if hasattr(model, "frozen") else model
        res = run(strat, prices, battery, start, end, solver=solver, refit=refit,
                  history_prices=history_prices)
        _regret.margins[id(model)] = res.margins
        return float((s0 - res.margins).sum())

    _regret.margins = {}
    _regret.ceiling = s0
    return _regret
