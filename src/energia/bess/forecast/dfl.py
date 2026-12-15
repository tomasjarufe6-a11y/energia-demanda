"""S4g y S5: gemelas diferenciables, MSE contra MSE + λ·SPO+ (PLAN.md C.4 y C.6 HC6; REVISION I6).

**Arquitectura (idéntica en las dos):** lineal por (adelanto k, hora h) sobre las variables
angostas de `features.py` estandarizadas:

    p̂[T, h] = μ + s·(x[T, h]·W[k, h] + b[k, h])

con μ y s la media y la desviación de los precios de entrenamiento. Mismas variables, misma
ventana, mismo calendario de recalibración (ficha C01: el día 1 de cada mes, con
`backtest.run(refit="monthly")` y `frozen()`), mismo presupuesto de búsqueda
(`twin_search_configs`) y mismas semillas. **Solo cambia la pérdida:**

- S4g: MSE (λ = 0);
- S5: MSE + λ·SPO+ (λ > 0).

Términos (por muestra = un día objetivo con su adelanto, 24 horas):
- MSE = media de ((p̂ − p)/s)²;
- SPO+ (Elmachtoub y Grigas 2022) del LP de la batería (`battery.REFERENCE` por defecto,
  horizonte de 24 h, SoC inicial mínimo, final libre), escrito en beneficios
  π(x; q) = q·(d − c) − κ·Σd:

      ℓ(p̂, p) = π*(2p̂ − p) − 2·π(x*(p); p̂) + π*(p)

  que equivale a la forma original con ĉ_SPO = 2ĉ − c (el costo del LP es afín en el precio y
  el término de desgaste se conserva). Subgradiente: ∂ℓ/∂p̂ = 2·[(d̃ − c̃) − (d* − c*)], con
  x̃ la solución del LP con precios 2p̂ − p y x* la de los precios reales. Se normaliza por
  s·E (E = energía de la batería) para que λ no dependa de la escala de precios.

**Entrenamiento:** descenso por gradiente (Adam) en NumPy, por lotes de `batch_size`
muestras (con semilla: inicialización y orden de los lotes), regularización L2 y early
stopping sobre un período de validación con `patience`. El criterio de early stopping es el
mismo para las dos gemelas: el **regret** medio (USD/día, LP de 24 h) en ese período
(`stop_metric="regret"`); `"loss"` usa la propia pérdida. Selección (ficha C01, adenda):
early stopping y λ con 2023-01-01 → 2024-03-14; selección final por el regret del backtest
48/24 en 2024-03-15 → 2024-12-31 (`select_twins`). Cada gemela promedia los pronósticos
de 5 semillas (`seeds`); `predict_members` devuelve cada una para publicar la dispersión.

Los LP de cada lote se resuelven juntos como un LP de bloques diagonales en HiGHS (`highspy`),
con el modelo en caché por tamaño de lote y arranque en caliente; la solución es la misma que
`optimizer.solve_numpy` día a día (lo comprueba un test).

Cumple `contracts.PriceForecaster` (pronostica D y D+1 en la compuerta de D).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta
from typing import Literal

import numpy as np
import pandas as pd
from scipy import sparse

from energia.bess import split
from energia.bess.battery import REFERENCE, Battery
from energia.bess.forecast.features import (
    HOURS,
    LEADS,
    PRICE_COLUMNS,
    ExogenousForecast,
    FeatureTable,
    check_predict_gate,
    feature_matrix_for_training,
    predict_table,
    to_hourly,
)
from energia.bess.optimizer import _lp_matrix
from energia.features.calendar import DAY_TYPES

DEFAULT_SEEDS = (0, 1, 2, 3, 4)
# Búsqueda de la ficha C01 (adenda): rangos, semilla y presupuesto (igual para las gemelas).
SEARCH_SEED = 0
DEFAULT_BUDGET = 8
LAM_RANGE = (0.1, 30.0)
L2_RANGE = (1e-4, 1e-1)
LR_CHOICES = (0.01, 0.02, 0.05)
#: Early stopping y λ: 2023-01-01 → 2024-03-14 (validación con clima perfecto).
STOP_PERIOD = (split.VAL_START, split.VAL_DECIDE_START - timedelta(days=1))
#: Selección final: regret del backtest 48/24 en la validación que decide.
SELECT_PERIOD = (split.VAL_DECIDE_START, split.VAL_END)
BASE_COLUMNS = (
    *PRICE_COLUMNS, "doy_sin", "doy_cos", "is_holiday", *[f"dt_{t}" for t in DAY_TYPES],
)


# ================================================================ LP por lotes


class BatchLP:
    """LP de la batería para n días independientes de T horas, resuelto como un solo LP de
    bloques diagonales (HiGHS). Variables por bloque: [c_0..c_{T−1}, d_.., s_..]."""

    def __init__(self, battery: Battery = REFERENCE, horizon: int = HOURS, soc0=None) -> None:
        self.battery = battery
        self.T = int(horizon)
        self.soc0 = battery.soc_min_mwh if soc0 is None else float(soc0)
        self._models: dict[int, object] = {}

    def _model(self, n: int):
        h = self._models.get(n)
        if h is not None:
            return h
        import highspy

        b, T = self.battery, self.T
        A = sparse.kron(sparse.identity(n, format="csc"), _lp_matrix(T, b), format="csc")
        nc = 3 * T * n
        lp = highspy.HighsLp()
        lp.num_col_ = nc
        lp.num_row_ = T * n
        lp.col_cost_ = np.zeros(nc)
        lp.col_lower_ = np.tile(np.r_[np.zeros(2 * T), np.full(T, b.soc_min_mwh)], n)
        lp.col_upper_ = np.tile(np.r_[np.full(2 * T, b.power_mw), np.full(T, b.soc_max_mwh)], n)
        rhs = np.zeros(T * n)
        rhs[::T] = self.soc0
        lp.row_lower_ = rhs
        lp.row_upper_ = rhs.copy()
        lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise
        lp.a_matrix_.start_ = A.indptr
        lp.a_matrix_.index_ = A.indices
        lp.a_matrix_.value_ = A.data
        lp.a_matrix_.num_col_ = nc
        lp.a_matrix_.num_row_ = T * n
        h = highspy.Highs()
        h.setOptionValue("output_flag", False)
        h.setOptionValue("random_seed", 0)
        h.setOptionValue("threads", 1)
        h.passModel(lp)
        if len(self._models) >= 8:
            self._models.pop(next(iter(self._models)))
        self._models[n] = h
        return h

    def solve(self, prices: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """(carga, descarga, beneficio óptimo) para cada fila de `prices` (n, T)."""
        import highspy

        P = np.atleast_2d(np.asarray(prices, dtype=float))
        n, T = P.shape
        if T != self.T:
            raise ValueError(f"se esperaban {self.T} horas y llegaron {T}")
        if not np.all(np.isfinite(P)):
            raise ValueError("precios no finitos en el LP")
        h = self._model(n)
        kappa = self.battery.wear_usd_per_mwh
        cost = np.concatenate([P, -P + kappa, np.zeros((n, T))], axis=1).ravel()
        idx = np.arange(cost.size, dtype=np.int32)
        h.changeColsCost(cost.size, idx, cost)
        h.run()
        if h.getModelStatus() != highspy.HighsModelStatus.kOptimal:
            h.clearSolver()  # reintenta en frío
            h.run()
            if h.getModelStatus() != highspy.HighsModelStatus.kOptimal:
                raise RuntimeError(f"HiGHS no resolvió el lote: {h.getModelStatus()}")
        x = np.asarray(h.getSolution().col_value).reshape(n, 3 * T)
        c = np.clip(x[:, :T], 0.0, self.battery.power_mw)
        d = np.clip(x[:, T : 2 * T], 0.0, self.battery.power_mw)
        return c, d, profit(P, c, d, self.battery)


def profit(prices: np.ndarray, c: np.ndarray, d: np.ndarray, battery: Battery) -> np.ndarray:
    """π(x; p) = p·(d − c) − κ·Σd, por fila (USD)."""
    return np.sum(prices * (d - c), axis=-1) - battery.wear_usd_per_mwh * np.sum(d, axis=-1)


def spo_plus(
    p_hat: np.ndarray,
    p: np.ndarray,
    lp: BatchLP,
    true_sol: tuple[np.ndarray, np.ndarray, np.ndarray] | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Pérdida SPO+ por fila y su subgradiente respecto de `p_hat` (ver docstring)."""
    p_hat = np.atleast_2d(np.asarray(p_hat, dtype=float))
    p = np.atleast_2d(np.asarray(p, dtype=float))
    c_t, d_t, prof_t = true_sol if true_sol is not None else lp.solve(p)
    c_s, d_s, prof_s = lp.solve(2.0 * p_hat - p)
    loss = prof_s - 2.0 * profit(p_hat, c_t, d_t, lp.battery) + prof_t
    grad = 2.0 * ((d_s - c_s) - (d_t - c_t))
    return loss, grad


def regret(
    p_hat: np.ndarray,
    p: np.ndarray,
    lp: BatchLP,
    true_sol: tuple[np.ndarray, np.ndarray, np.ndarray] | None = None,
) -> np.ndarray:
    """Regret por fila (USD): beneficio con información perfecta − beneficio de decidir con
    `p_hat` y liquidar con `p`. Mismo LP de 24 h que el entrenamiento."""
    p = np.atleast_2d(np.asarray(p, dtype=float))
    _, _, prof_t = true_sol if true_sol is not None else lp.solve(p)
    c_h, d_h, _ = lp.solve(p_hat)
    return prof_t - profit(p, c_h, d_h, lp.battery)


# ================================================================ modelo


@dataclass(frozen=True)
class DFLConfig:
    """Hiperparámetros compartidos por las gemelas (todo menos λ)."""

    columns: tuple[str, ...] | None = None  # None: BASE_COLUMNS + ganchos disponibles
    window_days: int = 728
    epochs: int = 200
    batch_size: int = 64
    lr: float = 0.02
    l2: float = 1e-3
    init_scale: float = 0.05
    eval_every: int = 5
    patience: int = 6
    stop_days: int = 56  # si no hay `stop_period`: últimos días de emisión del ajuste
    stop_period: tuple[date, date] | None = None
    stop_metric: Literal["regret", "loss"] = "regret"
    battery: Battery = REFERENCE
    seeds: tuple[int, ...] = DEFAULT_SEEDS
    #: Épocas fijas por semilla ((semilla, épocas), ...): si se dan, no hay early stopping.
    #: Es lo que usa la recalibración mensual con los hiperparámetros congelados.
    epochs_by_seed: tuple[tuple[int, int], ...] | None = None


@dataclass
class _Params:
    W: np.ndarray  # (2, 24, f)
    b: np.ndarray  # (2, 24)


@dataclass
class _Samples:
    X: np.ndarray  # (n, 24, f), estandarizado
    k: np.ndarray  # (n,) adelanto
    Y: np.ndarray  # (n, 24) precio real
    target: np.ndarray  # (n,) día objetivo
    true_sol: tuple | None = None


def predict_linear(params: _Params, S_X: np.ndarray, k: np.ndarray, mu: float, s: float):
    z = np.einsum("nhf,nhf->nh", S_X, params.W[k]) + params.b[k]
    return mu + s * z


def loss_and_grad(
    params: _Params,
    S: _Samples,
    mu: float,
    s: float,
    lam: float,
    l2: float,
    lp: BatchLP,
) -> tuple[float, _Params, dict[str, float]]:
    """Pérdida total (MSE + λ·SPO+ + L2) y su (sub)gradiente respecto de W y b."""
    n = len(S.k)
    P_hat = predict_linear(params, S.X, S.k, mu, s)
    R = P_hat - S.Y
    mse = float(np.mean((R / s) ** 2))
    G = 2.0 * R / (s * s * n * HOURS)  # ∂MSE/∂p̂
    spo = 0.0
    if lam > 0:
        E = lp.battery.energy_mwh
        loss_spo, g_spo = spo_plus(P_hat, S.Y, lp, S.true_sol)
        spo = float(np.mean(loss_spo) / (s * E))
        G = G + lam * g_spo / (s * E * n)
    Gz = G * s  # p̂ = μ + s·z
    dW = np.zeros_like(params.W)
    db = np.zeros_like(params.b)
    for k in LEADS:
        m = S.k == k
        if m.any():
            dW[k] = np.einsum("nh,nhf->hf", Gz[m], S.X[m])
            db[k] = Gz[m].sum(axis=0)
    dW += l2 * params.W
    total = mse + lam * spo + 0.5 * l2 * float(np.sum(params.W**2))
    return total, _Params(dW, db), {"mse": mse, "spo": spo}


class _Adam:
    def __init__(self, params: _Params, lr: float, b1=0.9, b2=0.999, eps=1e-8) -> None:
        self.lr, self.b1, self.b2, self.eps, self.t = lr, b1, b2, eps, 0
        self.m = _Params(np.zeros_like(params.W), np.zeros_like(params.b))
        self.v = _Params(np.zeros_like(params.W), np.zeros_like(params.b))

    def step(self, p: _Params, g: _Params) -> None:
        self.t += 1
        for name in ("W", "b"):
            gi = getattr(g, name)
            mi = self.b1 * getattr(self.m, name) + (1 - self.b1) * gi
            vi = self.b2 * getattr(self.v, name) + (1 - self.b2) * gi * gi
            setattr(self.m, name, mi)
            setattr(self.v, name, vi)
            mh = mi / (1 - self.b1**self.t)
            vh = vi / (1 - self.b2**self.t)
            setattr(p, name, getattr(p, name) - self.lr * mh / (np.sqrt(vh) + self.eps))


@dataclass
class TrainLog:
    seed: int
    best_epoch: int
    best_score: float
    # (época, MSE del último lote, SPO+ del último lote, puntaje de early stopping)
    history: list[tuple[int, float, float, float]] = field(default_factory=list)


class DFLForecaster:
    """Gemela S4g (λ = 0) o S5 (λ > 0). Ver el docstring del módulo."""

    def __init__(
        self,
        lam: float = 0.0,
        config: DFLConfig | None = None,
        hooks: Sequence[ExogenousForecast] = (),
        name: str | None = None,
    ) -> None:
        if lam < 0 or not np.isfinite(lam):
            raise ValueError("λ debe ser finito y ≥ 0")
        self.lam = float(lam)
        self.config = config or DFLConfig()
        self.hooks = tuple(hooks)
        self.name = name or ("S4g" if self.lam == 0 else "S5")
        self.fitted_until: datetime | None = None
        self.members_: list[_Params] = []
        self.logs_: list[TrainLog] = []
        self.columns_: list[str] = []
        self.log_: list[str] = []

    # ------------------------------------------------------------ datos
    def _columns(self, table: FeatureTable) -> list[str]:
        if self.config.columns is not None:
            return list(self.config.columns)
        cols = list(BASE_COLUMNS)
        for hk in self.hooks:
            cols += [c for c in (hk.name, f"{hk.name}_daymean") if c in table.feature_names]
        return cols

    def _samples(self, table: FeatureTable, standardize: bool) -> _Samples:
        X = table.X
        g = X.groupby(["issue_day", "lead"], sort=True).size()
        full = g[g == HOURS].index
        key = pd.MultiIndex.from_frame(X[["issue_day", "lead"]])
        rows = X[key.isin(full)].sort_values(["issue_day", "lead", "hour"], kind="stable")
        n = len(rows) // HOURS
        A = rows[self.columns_].to_numpy(dtype=float).reshape(n, HOURS, -1)
        if standardize:
            A = (A - self.x_mu_) / self.x_sd_
        y = table.y.loc[rows.index].to_numpy(dtype=float).reshape(n, HOURS)
        k = rows["lead"].to_numpy()[::HOURS].astype(int)
        target = rows["target_day"].to_numpy()[::HOURS]
        return _Samples(A, k, y, target)

    # ------------------------------------------------------------ ajuste
    def fit(self, history: pd.Series, until: datetime) -> None:
        """Entrena las semillas con los precios disponibles en `until`."""
        cfg = self.config
        table = feature_matrix_for_training(
            history, until, hooks=self.hooks, wide=False, max_days=cfg.window_days
        )
        self.log_ = list(table.log)
        self.columns_ = self._columns(table)
        miss = [c for c in self.columns_ if c not in table.X.columns]
        if miss:
            raise ValueError(f"{self.name}: columnas inexistentes {miss}")
        raw = self._samples_raw(table)
        tr_mask, st_mask = self._split(raw.target)
        if not tr_mask.any():
            raise ValueError(f"{self.name}: sin muestras de entrenamiento")
        Xtr = raw.X[tr_mask]
        self.x_mu_ = Xtr.reshape(-1, Xtr.shape[-1]).mean(axis=0)
        sd = Xtr.reshape(-1, Xtr.shape[-1]).std(axis=0)
        sd[sd < 1e-9] = 1.0
        self.x_sd_ = sd
        self.mu_ = float(raw.Y[tr_mask].mean())
        self.s_ = float(raw.Y[tr_mask].std()) or 1.0
        Xs = (raw.X - self.x_mu_) / self.x_sd_
        train = _Samples(Xs[tr_mask], raw.k[tr_mask], raw.Y[tr_mask], raw.target[tr_mask])
        stop = (
            _Samples(Xs[st_mask], raw.k[st_mask], raw.Y[st_mask], raw.target[st_mask])
            if st_mask.any()
            else None
        )
        lp = BatchLP(cfg.battery, HOURS)
        if self.lam > 0:
            train.true_sol = lp.solve(train.Y)
        if stop is not None:
            stop.true_sol = lp.solve(stop.Y)
        self.members_, self.logs_ = [], []
        for seed in cfg.seeds:
            p, lg = self._train_one(train, stop, seed, lp)
            self.members_.append(p)
            self.logs_.append(lg)
        self.n_train_, self.n_stop_ = len(train.k), (0 if stop is None else len(stop.k))
        self.stop_regret_ = np.nan
        if stop is not None:  # regret del promedio de semillas en el período de early stopping
            P = np.mean(
                [predict_linear(p, stop.X, stop.k, self.mu_, self.s_) for p in self.members_],
                axis=0,
            )
            self.stop_regret_ = float(np.mean(regret(P, stop.Y, lp, stop.true_sol)))
        self.fitted_until = until

    def frozen(self, name: str | None = None) -> DFLForecaster:
        """Copia sin ajustar con los hiperparámetros congelados para la recalibración mensual.

        Mismos λ, L2, lr, columnas, ventana y semillas; cada semilla entrena exactamente las
        épocas que eligió el early stopping de este ajuste y sin período de parada (usa toda la
        ventana disponible en la compuerta de cada día 1).
        """
        if not self.logs_:
            raise RuntimeError("frozen() necesita un modelo ajustado")
        ep = tuple((lg.seed, max(1, int(lg.best_epoch))) for lg in self.logs_)
        cfg = replace(self.config, stop_period=None, stop_days=0, epochs_by_seed=ep)
        return DFLForecaster(self.lam, cfg, self.hooks, name or self.name)

    def _samples_raw(self, table: FeatureTable) -> _Samples:
        return self._samples(table, standardize=False)

    def _split(self, target: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        cfg = self.config
        if cfg.epochs_by_seed is not None:
            tr = np.ones(len(target), dtype=bool)
            st = ~tr
        elif cfg.stop_period is not None:
            a, b = cfg.stop_period
            st = (target >= a) & (target <= b)
            tr = target < a
        elif cfg.stop_days > 0:
            days = np.array(sorted(set(target)))
            cut = days[max(0, len(days) - cfg.stop_days)]
            st = target >= cut
            tr = ~st
        else:
            tr = np.ones(len(target), dtype=bool)
            st = ~tr
        return tr, st

    def _score(self, params: _Params, S: _Samples, lp: BatchLP) -> float:
        P_hat = predict_linear(params, S.X, S.k, self.mu_, self.s_)
        if self.config.stop_metric == "regret":
            return float(np.mean(regret(P_hat, S.Y, lp, S.true_sol)))
        val, _, _ = loss_and_grad(params, S, self.mu_, self.s_, self.lam, 0.0, lp)
        return val

    def _train_one(
        self, S: _Samples, stop: _Samples | None, seed: int, lp: BatchLP
    ) -> tuple[_Params, TrainLog]:
        cfg = self.config
        rng = np.random.default_rng(seed)
        f = S.X.shape[-1]
        params = _Params(
            rng.normal(0.0, cfg.init_scale, (len(LEADS), HOURS, f)), np.zeros((len(LEADS), HOURS))
        )
        opt = _Adam(params, cfg.lr)
        n = len(S.k)
        bs = min(cfg.batch_size, n)
        log = TrainLog(seed=seed, best_epoch=0, best_score=np.inf)
        best = _Params(params.W.copy(), params.b.copy())
        bad = 0
        n_epochs = cfg.epochs
        if cfg.epochs_by_seed is not None:
            n_epochs = dict(cfg.epochs_by_seed)[seed]
            stop = None
        for ep in range(1, n_epochs + 1):
            perm = rng.permutation(n)
            last = {"mse": np.nan, "spo": np.nan}
            for i in range(0, n - bs + 1, bs):  # lotes completos (el LP en caché es por tamaño)
                idx = perm[i : i + bs]
                sub = _Samples(
                    S.X[idx], S.k[idx], S.Y[idx], S.target[idx],
                    None if S.true_sol is None else tuple(a[idx] for a in S.true_sol),
                )
                _, g, last = loss_and_grad(params, sub, self.mu_, self.s_, self.lam, cfg.l2, lp)
                opt.step(params, g)
            if stop is not None and (ep % cfg.eval_every == 0 or ep == n_epochs):
                score = self._score(params, stop, lp)
                log.history.append((ep, last["mse"], last["spo"], score))
                if score < log.best_score - 1e-9:
                    log.best_score, log.best_epoch = score, ep
                    best = _Params(params.W.copy(), params.b.copy())
                    bad = 0
                else:
                    bad += 1
                    if bad >= cfg.patience:
                        break
        if stop is None:
            best, log.best_epoch = params, n_epochs
        return best, log

    # ------------------------------------------------------------ pronóstico
    def _predict_X(self, d: date, history: pd.Series) -> tuple[np.ndarray, np.ndarray]:
        check_predict_gate(d, self.fitted_until)
        table = predict_table(d, history, hooks=self.hooks, wide=False)
        miss = [c for c in self.columns_ if c not in table.X.columns]
        if miss:
            raise ValueError(f"faltan columnas del ajuste en la compuerta de {d}: {miss}")
        X = table.X.sort_values(["lead", "hour"], kind="stable")
        A = X[self.columns_].to_numpy(dtype=float).reshape(len(LEADS), HOURS, -1)
        return (A - self.x_mu_) / self.x_sd_, np.array(LEADS)

    def predict_members(self, d: date, history: pd.Series) -> np.ndarray:
        """Pronóstico de cada semilla: (n_semillas, 2, 24)."""
        A, k = self._predict_X(d, history)
        return np.stack([predict_linear(p, A, k, self.mu_, self.s_) for p in self.members_])

    def predict_matrix(self, d: date, history: pd.Series) -> np.ndarray:
        return self.predict_members(d, history).mean(axis=0)

    def predict(self, d: date, history: pd.Series) -> pd.Series:
        return to_hourly(d, self.predict_matrix(d, history))


# ================================================================ gemelas y búsqueda


def make_twins(
    lam: float, config: DFLConfig | None = None, hooks: Sequence[ExogenousForecast] = ()
) -> tuple[DFLForecaster, DFLForecaster]:
    """(S4g, S5) con la misma configuración; solo cambia λ."""
    if lam <= 0:
        raise ValueError("S5 requiere λ > 0")
    cfg = config or DFLConfig()
    return DFLForecaster(0.0, cfg, hooks), DFLForecaster(lam, cfg, hooks)


def twin_search_configs(
    base: DFLConfig,
    budget: int = DEFAULT_BUDGET,
    seed: int = SEARCH_SEED,
    l2_range: tuple[float, float] = L2_RANGE,
    lr_choices: Sequence[float] = LR_CHOICES,
    lam_range: tuple[float, float] = LAM_RANGE,
) -> tuple[list[tuple[float, DFLConfig]], list[tuple[float, DFLConfig]]]:
    """Búsqueda aleatoria pareada con el mismo presupuesto para las dos gemelas.

    Las `budget` configuraciones comparten L2 y tasa de aprendizaje (mismos sorteos); S4g usa
    λ = 0 y S5 además sortea λ log-uniforme en `lam_range`. Devuelve [(λ, config)] por gemela.
    Por omisión, los rangos, la semilla (0) y el presupuesto de la adenda de la ficha C01.
    """
    if budget < 1:
        raise ValueError("budget ≥ 1")
    rng = np.random.default_rng(seed)
    l2 = np.exp(rng.uniform(np.log(l2_range[0]), np.log(l2_range[1]), budget))
    lr = rng.choice(np.asarray(lr_choices, dtype=float), budget)
    lam = np.exp(rng.uniform(np.log(lam_range[0]), np.log(lam_range[1]), budget))
    cfgs = [replace(base, l2=float(a), lr=float(b)) for a, b in zip(l2, lr, strict=True)]
    return [(0.0, c) for c in cfgs], [(float(x), c) for x, c in zip(lam, cfgs, strict=True)]


BacktestRegret = Callable[["DFLForecaster"], float]


def _fit_candidate(
    lam: float,
    cfg: DFLConfig,
    history: pd.Series,
    until: datetime,
    hooks: Sequence[ExogenousForecast],
    stop_period: tuple[date, date],
) -> DFLForecaster:
    m = DFLForecaster(lam, replace(cfg, stop_period=stop_period, stop_metric="regret"), hooks)
    m.fit(history, until)
    return m


def select_twin(
    candidates: Sequence[tuple[float, DFLConfig]],
    history: pd.Series,
    until: datetime,
    hooks: Sequence[ExogenousForecast] = (),
    *,
    backtest_regret: BacktestRegret,
    stop_period: tuple[date, date] = STOP_PERIOD,
    fitted: dict | None = None,
) -> tuple[DFLForecaster, pd.DataFrame]:
    """Selección final de una gemela entre las configuraciones de la búsqueda (adenda C01).

    Cada candidata se entrena con lo anterior a `stop_period` (dentro de la ventana) y con
    early stopping por el regret de `stop_period` (2023-01-01 → 2024-03-14). La elección es por
    el **regret del backtest 48/24** en la validación que decide, que entrega el gancho
    `backtest_regret(candidata ajustada)`; el mismo criterio para S4g y S5. `fitted` (opcional)
    reutiliza candidatas ya ajustadas, con clave (λ, config). Devuelve la elegida y la tabla.
    """
    rows, best, best_score = [], None, np.inf
    for i, (lam, cfg) in enumerate(candidates):
        key = (float(lam), cfg)
        m = (fitted or {}).get(key) or _fit_candidate(lam, cfg, history, until, hooks, stop_period)
        score = float(backtest_regret(m))
        rows.append({
            "i": i, "lam": lam, "l2": cfg.l2, "lr": cfg.lr,
            "stop_regret": m.stop_regret_, "backtest_regret": score,
            "best_epochs": [lg.best_epoch for lg in m.logs_],
        })
        if score < best_score:
            best, best_score = m, score
    if best is None:
        raise ValueError("sin candidatas válidas")
    return best, pd.DataFrame(rows)


def choose_lambda(
    candidates: Sequence[tuple[float, DFLConfig]],
    history: pd.Series,
    until: datetime,
    hooks: Sequence[ExogenousForecast] = (),
    *,
    stop_period: tuple[date, date] = STOP_PERIOD,
) -> tuple[float, pd.DataFrame, dict]:
    """λ de S5: el de la candidata con menor regret en `stop_period` (2023-01-01 →
    2024-03-14). Devuelve (λ, tabla, candidatas ajustadas por (λ, config))."""
    rows, fitted = [], {}
    for i, (lam, cfg) in enumerate(candidates):
        if lam <= 0:
            raise ValueError("choose_lambda es para S5 (λ > 0)")
        m = _fit_candidate(lam, cfg, history, until, hooks, stop_period)
        fitted[(float(lam), cfg)] = m
        rows.append({"i": i, "lam": lam, "l2": cfg.l2, "lr": cfg.lr,
                     "stop_regret": m.stop_regret_})
    tab = pd.DataFrame(rows)
    return float(tab.loc[tab["stop_regret"].idxmin(), "lam"]), tab, fitted


@dataclass
class TwinSelection:
    s4g: DFLForecaster
    s5: DFLForecaster
    lam: float
    table_s4g: pd.DataFrame
    table_s5: pd.DataFrame
    table_lambda: pd.DataFrame


def select_twins(
    base: DFLConfig,
    history: pd.Series,
    until: datetime,
    hooks: Sequence[ExogenousForecast] = (),
    *,
    backtest_regret: BacktestRegret,
    budget: int = DEFAULT_BUDGET,
    seed: int = SEARCH_SEED,
    stop_period: tuple[date, date] = STOP_PERIOD,
) -> TwinSelection:
    """S4g y S5 según la adenda de C01 (mismo presupuesto y criterio para las dos).

    1. Búsqueda pareada (`twin_search_configs`): `budget` sorteos de (L2, lr), compartidos, y
       λ log-uniforme en [0,1; 30] para S5; semilla 0.
    2. λ de S5 (y early stopping de todas): con el regret de `stop_period` (`choose_lambda`).
    3. Selección final de cada gemela entre las `budget` configuraciones (L2, lr) — con λ = 0
       en S4g y con el λ del paso 2 en S5 — por el regret del backtest 48/24 en la validación
       que decide (`select_twin`, gancho `backtest_regret`).
    """
    g_cands, s_cands = twin_search_configs(base, budget, seed)
    lam, tab_lam, fitted = choose_lambda(s_cands, history, until, hooks, stop_period=stop_period)
    s5_cands = [(lam, cfg) for _, cfg in s_cands]
    s4g, tab_g = select_twin(g_cands, history, until, hooks, backtest_regret=backtest_regret,
                             stop_period=stop_period)
    s5, tab_s = select_twin(s5_cands, history, until, hooks, backtest_regret=backtest_regret,
                            stop_period=stop_period, fitted=fitted)
    return TwinSelection(s4g, s5, lam, tab_g, tab_s, tab_lam)
