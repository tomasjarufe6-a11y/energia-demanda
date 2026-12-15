"""Optimizador de una batería tomadora de precios (PLAN.md, C.3 y C.5.2).

Programa lineal por hora t (paso de 1 h, así que MW = MWh por hora):

    max  Σ_t p_t·(d_t − c_t) − κ·Σ_t d_t  [+ v·s_T si la condición terminal es un valor]
    s_t = s_{t−1} + η_c·c_t − d_t/η_d,     s_{−1} = soc0
    0 ≤ c_t, d_t ≤ P,                      s_min ≤ s_t ≤ s_max

Sin variables binarias: con p ≥ 0, η < 1 y κ > 0 cargar y descargar a la vez nunca es
óptimo (se comprueba ex post en los tests). `s_t` es el SoC al **final** de la hora t.

Dos implementaciones que deben coincidir:
- `solve_horizon`: Pyomo + HiGHS (interfaz persistente `pyomo.contrib.solver`, con el
  modelo en caché y los precios como parámetros mutables).
- `solve_numpy`: matricial con `scipy.optimize.linprog(method="highs")`, para validar y para
  precalcular la grilla del simulador.

Condición terminal (`terminal`):
- `"free"`: el SoC final queda libre (el LP tiende a vaciar la batería al final);
- `"equal_initial"`: s_T = soc0;
- un número `v` (USD/MWh): la energía que queda al final se valora a `v`.

`rolling` aplica el horizonte rodante: cada día planifica con `prices_plan` (48 h), ejecuta
las primeras 24, liquida con `prices_settle` y encadena el SoC **ejecutado**.

Demo: `uv run python -m energia.bess.optimizer --demo`.
"""

from __future__ import annotations

import argparse
import math
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.optimize import linprog

from energia.bess.battery import REFERENCE, Battery

Terminal = Literal["free", "equal_initial"] | float
SOC_TOL = 1e-6  # MWh; holgura para aceptar un soc0 que viene de un LP anterior


@dataclass(frozen=True)
class Schedule:
    """Solución de un horizonte. Arreglos de largo T; `soc[t]` es el SoC al final de t."""

    prices: np.ndarray
    charge: np.ndarray
    discharge: np.ndarray
    soc: np.ndarray
    soc0: float
    objective: float
    battery: Battery
    terminal: Terminal

    @property
    def margin(self) -> float:
        """Margen con los precios del plan, sin el valor terminal (USD)."""
        return margin(self.prices, self.charge, self.discharge, self.battery)

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame(
            {
                "price": self.prices,
                "charge_mw": self.charge,
                "discharge_mw": self.discharge,
                "soc_mwh": self.soc,
            }
        )


def margin(prices, charge, discharge, battery: Battery) -> float:
    """Σ p·(d − c) − κ·Σ d, en USD."""
    p = np.asarray(prices, dtype=float)
    c = np.asarray(charge, dtype=float)
    d = np.asarray(discharge, dtype=float)
    return float(p @ (d - c) - battery.wear_usd_per_mwh * d.sum())


# ---------------------------------------------------------------- validación común


def _check_inputs(prices, battery: Battery, soc0: float | None, terminal: Terminal):
    p = np.asarray(prices, dtype=float)
    if p.ndim != 1 or p.size == 0:
        raise ValueError("prices debe ser un vector no vacío")
    if not np.all(np.isfinite(p)):
        raise ValueError("prices tiene valores no finitos")
    s0 = battery.soc_min_mwh if soc0 is None else float(soc0)
    lo, hi = battery.soc_min_mwh, battery.soc_max_mwh
    if not (lo - SOC_TOL <= s0 <= hi + SOC_TOL):
        raise ValueError(f"soc0={s0} fuera de [{lo}, {hi}] MWh")
    s0 = min(max(s0, lo), hi)
    if isinstance(terminal, str):
        if terminal not in ("free", "equal_initial"):
            raise ValueError(f"terminal desconocido: {terminal!r}")
    elif not math.isfinite(float(terminal)):
        raise ValueError("el valor terminal debe ser finito")
    return p, s0


def _terminal_value(terminal: Terminal) -> float:
    return 0.0 if isinstance(terminal, str) else float(terminal)


# ---------------------------------------------------------------- Pyomo + HiGHS

_PYOMO_CACHE: dict[tuple, tuple] = {}
_PYOMO_CACHE_MAX = 64


def _pyomo_model(T: int, battery: Battery, equal_initial: bool):
    """Modelo Pyomo con precios, soc0 y valor terminal mutables, más su solver persistente."""
    key = (T, battery, equal_initial)
    hit = _PYOMO_CACHE.get(key)
    if hit is not None:
        return hit
    import pyomo.environ as pyo
    from pyomo.contrib.solver.common.factory import SolverFactory

    b = battery
    m = pyo.ConcreteModel()
    m.T = pyo.RangeSet(0, T - 1)
    m.p = pyo.Param(m.T, mutable=True, initialize=0.0)
    m.s0 = pyo.Param(mutable=True, initialize=b.soc_min_mwh)
    m.v = pyo.Param(mutable=True, initialize=0.0)
    m.c = pyo.Var(m.T, bounds=(0.0, b.power_mw))
    m.d = pyo.Var(m.T, bounds=(0.0, b.power_mw))
    m.s = pyo.Var(m.T, bounds=(b.soc_min_mwh, b.soc_max_mwh))
    eta_c, inv_eta_d = b.eta_charge, 1.0 / b.eta_discharge

    def balance(m, t):
        prev = m.s0 if t == 0 else m.s[t - 1]
        return m.s[t] == prev + eta_c * m.c[t] - inv_eta_d * m.d[t]

    m.balance = pyo.Constraint(m.T, rule=balance)
    if equal_initial:
        m.terminal = pyo.Constraint(expr=m.s[T - 1] == m.s0)
    m.obj = pyo.Objective(
        expr=sum(m.p[t] * (m.d[t] - m.c[t]) - b.wear_usd_per_mwh * m.d[t] for t in m.T)
        + m.v * m.s[T - 1],
        sense=pyo.maximize,
    )
    opt = SolverFactory("highs")
    if len(_PYOMO_CACHE) >= _PYOMO_CACHE_MAX:
        _PYOMO_CACHE.pop(next(iter(_PYOMO_CACHE)))
    _PYOMO_CACHE[key] = (m, opt)
    return m, opt


def solve_horizon(
    prices: Sequence[float] | np.ndarray,
    battery: Battery,
    soc0: float | None = None,
    terminal: Terminal = "free",
) -> Schedule:
    """Resuelve un horizonte con Pyomo + HiGHS. `soc0` en MWh (por defecto, SoC mínimo)."""
    from pyomo.contrib.solver.common.results import TerminationCondition

    p, s0 = _check_inputs(prices, battery, soc0, terminal)
    T = p.size
    m, opt = _pyomo_model(T, battery, terminal == "equal_initial")
    for t in range(T):
        m.p[t].set_value(float(p[t]))
    m.s0.set_value(s0)
    m.v.set_value(_terminal_value(terminal))
    res = opt.solve(m, load_solutions=True)
    if res.termination_condition != TerminationCondition.convergenceCriteriaSatisfied:
        raise RuntimeError(f"HiGHS (Pyomo) no convergió: {res.termination_condition}")
    c = np.array([m.c[t].value for t in range(T)], dtype=float)
    d = np.array([m.d[t].value for t in range(T)], dtype=float)
    s = np.array([m.s[t].value for t in range(T)], dtype=float)
    return _make_schedule(p, c, d, s, s0, battery, terminal)


def _make_schedule(p, c, d, s, s0, battery: Battery, terminal: Terminal) -> Schedule:
    # Limpia el ruido numérico del solver (|x| < 1e-9) sin tocar soluciones reales.
    c = np.clip(c, 0.0, battery.power_mw) + 0.0  # + 0.0 convierte −0.0 en 0.0
    d = np.clip(d, 0.0, battery.power_mw) + 0.0
    s = np.clip(s, battery.soc_min_mwh, battery.soc_max_mwh) + 0.0
    obj = margin(p, c, d, battery) + _terminal_value(terminal) * float(s[-1])
    return Schedule(p, c, d, s, float(s0), float(obj), battery, terminal)


# ---------------------------------------------------------------- matricial (linprog)

_LP_CACHE: dict[tuple, sparse.csr_matrix] = {}


def _lp_matrix(T: int, battery: Battery) -> sparse.csr_matrix:
    """A_eq de x = [c_0..c_{T−1}, d_0..d_{T−1}, s_0..s_{T−1}] para el balance de SoC."""
    key = (T, battery.rte)
    A = _LP_CACHE.get(key)
    if A is None:
        eye = sparse.identity(T, format="csr")
        shift = sparse.eye(T, k=-1, format="csr")  # s_{t−1}
        A = sparse.hstack(
            [-battery.eta_charge * eye, (1.0 / battery.eta_discharge) * eye, eye - shift],
            format="csr",
        )
        _LP_CACHE[key] = A
    return A


def solve_numpy(
    prices: Sequence[float] | np.ndarray,
    battery: Battery,
    soc0: float | None = None,
    terminal: Terminal = "free",
) -> Schedule:
    """Mismo LP que `solve_horizon`, armado como matrices y resuelto con `linprog` (HiGHS)."""
    p, s0 = _check_inputs(prices, battery, soc0, terminal)
    T = p.size
    b = battery
    cost = np.concatenate([p, -p + b.wear_usd_per_mwh, np.zeros(T)])  # minimiza −objetivo
    cost[-1] -= _terminal_value(terminal)
    b_eq = np.zeros(T)
    b_eq[0] = s0
    bounds = np.empty((3 * T, 2))
    bounds[: 2 * T] = (0.0, b.power_mw)
    bounds[2 * T :] = (b.soc_min_mwh, b.soc_max_mwh)
    if terminal == "equal_initial":
        bounds[-1] = (s0, s0)
    res = linprog(cost, A_eq=_lp_matrix(T, b), b_eq=b_eq, bounds=bounds, method="highs")
    if res.status != 0:
        raise RuntimeError(f"linprog no convergió: {res.message}")
    x = res.x
    return _make_schedule(p, x[:T], x[T : 2 * T], x[2 * T :], s0, b, terminal)


SOLVERS = {"pyomo": solve_horizon, "linprog": solve_numpy}


# ---------------------------------------------------------------- horizonte rodante


def _day_blocks(index: pd.Index, execute_h: int) -> list[tuple[object, int, int]]:
    """(día, inicio, n horas) por bloque de ejecución. Con DatetimeIndex, por fecha local
    (días de 23 o 25 h incluidos); si no, bloques fijos de `execute_h` posiciones."""
    n = len(index)
    if isinstance(index, pd.DatetimeIndex):
        dates = index.date
        out, start = [], 0
        for i in range(1, n + 1):
            if i == n or dates[i] != dates[start]:
                out.append((dates[start], start, i - start))
                start = i
        return out
    return [(k, s, min(execute_h, n - s)) for k, s in enumerate(range(0, n, execute_h))]


def rolling(
    prices_plan: pd.Series | pd.DataFrame,
    prices_settle: pd.Series,
    battery: Battery,
    horizon_h: int = 48,
    execute_h: int = 24,
    soc0: float | None = None,
    terminal: Terminal = "free",
    solver: Literal["pyomo", "linprog"] = "pyomo",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Horizonte rodante día a día.

    `prices_plan` puede ser:
    - una Serie con el mismo índice que `prices_settle`: el plan del día D usa sus valores
      de D y de las `horizon_h − execute_h` horas siguientes (el último día se trunca);
    - un DataFrame con una fila por día (índice = fecha del día, en el orden de los días de
      `prices_settle`) y el vector del plan en las columnas, tal como se conocía a la
      compuerta (se ignoran los NaN del final; debe cubrir al menos las horas del día).

    El plan solo ve `prices_plan`. Se ejecutan las horas del día, se liquidan con
    `prices_settle` y el SoC del cierre ejecutado es el `soc0` del día siguiente.

    Devuelve (horario, diario). Horario: `price_plan`, `price_settle`, `charge_mw`,
    `discharge_mw`, `soc_mwh` (fin de hora), `margin_usd` (liquidado) y `margin_plan_usd`.
    Diario: `soc_start_mwh`, `soc_end_mwh`, `charge_mwh`, `discharge_mwh`, `cycles`,
    `margin_usd`, `margin_plan_usd`, `plan_objective_usd`, `horizon_h`.
    """
    if horizon_h < execute_h or execute_h < 1:
        raise ValueError("se requiere 1 ≤ execute_h ≤ horizon_h")
    solve = SOLVERS[solver]
    settle = prices_settle.astype(float)
    if not settle.index.is_monotonic_increasing or settle.index.has_duplicates:
        raise ValueError("prices_settle debe tener un índice creciente y sin duplicados")
    settle_v = settle.to_numpy()
    if not np.all(np.isfinite(settle_v)):
        raise ValueError("prices_settle tiene valores no finitos")
    blocks = _day_blocks(settle.index, execute_h)
    lookahead = horizon_h - execute_h

    if isinstance(prices_plan, pd.DataFrame):
        if len(prices_plan) != len(blocks):
            raise ValueError(f"prices_plan tiene {len(prices_plan)} filas y hay {len(blocks)} días")
        plan_rows = prices_plan.to_numpy(dtype=float)
        plan_series = None
    else:
        plan = prices_plan.astype(float)
        if not plan.index.equals(settle.index):
            raise ValueError("prices_plan y prices_settle deben tener el mismo índice")
        plan_series = plan.to_numpy()
        plan_rows = None

    n = len(settle_v)
    cols = {k: np.empty(n) for k in ("price_plan", "charge_mw", "discharge_mw", "soc_mwh")}
    daily = []
    s0 = battery.soc_min_mwh if soc0 is None else float(soc0)
    for k, (day, start, nh) in enumerate(blocks):
        if plan_series is not None:
            vec = plan_series[start : min(start + nh + lookahead, n)]
        else:
            row = plan_rows[k]
            row = row[: len(row) - int(np.argmax(~np.isnan(row[::-1])))]  # quita NaN finales
            vec = row[: nh + lookahead]
            if vec.size < nh:
                raise ValueError(f"el plan del día {day} cubre {vec.size} h < {nh}")
        sched = solve(vec, battery, soc0=s0, terminal=terminal)
        sl = slice(start, start + nh)
        c, d, s = sched.charge[:nh], sched.discharge[:nh], sched.soc[:nh]
        cols["price_plan"][sl] = vec[:nh]
        cols["charge_mw"][sl] = c
        cols["discharge_mw"][sl] = d
        cols["soc_mwh"][sl] = s
        daily.append(
            {
                "day": day,
                "soc_start_mwh": s0,
                "soc_end_mwh": float(s[-1]),
                "charge_mwh": float(c.sum()),
                "discharge_mwh": float(d.sum()),
                "cycles": float(d.sum()) / battery.energy_mwh,
                "margin_usd": margin(settle_v[sl], c, d, battery),
                "margin_plan_usd": margin(vec[:nh], c, d, battery),
                "plan_objective_usd": sched.objective,
                "horizon_h": int(vec.size),
            }
        )
        s0 = float(s[-1])  # se encadena el SoC ejecutado, no el planeado al final del horizonte

    hourly = pd.DataFrame(cols, index=settle.index)
    hourly.insert(1, "price_settle", settle_v)
    kappa = battery.wear_usd_per_mwh
    net = hourly["discharge_mw"] - hourly["charge_mw"]
    hourly["margin_usd"] = hourly["price_settle"] * net - kappa * hourly["discharge_mw"]
    hourly["margin_plan_usd"] = hourly["price_plan"] * net - kappa * hourly["discharge_mw"]
    return hourly, pd.DataFrame(daily).set_index("day")


# ---------------------------------------------------------------- demo


def synthetic_prices(n_days: int = 1, seed: int = 0) -> np.ndarray:
    """Precios sintéticos con curva de pato (USD/MWh, ≥ 0), solo para demos y tests."""
    rng = np.random.default_rng(seed)
    h = np.arange(24)
    base = 70 + 35 * np.cos(2 * np.pi * (h - 21) / 24) - 55 * np.exp(-((h - 13) ** 2) / 8)
    days = [
        np.clip(base * rng.uniform(0.7, 1.3) + rng.normal(0, 6, 24), 0, None) for _ in range(n_days)
    ]
    return np.concatenate(days)


def _demo() -> None:
    b = REFERENCE
    p = synthetic_prices(2, seed=1)
    sched = solve_horizon(p, b, soc0=0.0, terminal="free")
    df = sched.to_frame().iloc[:24]
    df.index.name = "hora"
    print(
        f"Batería {b.power_mw:g} MW / {b.energy_mwh:g} MWh, RTE {b.rte:.0%}, "
        f"κ = {b.wear_usd_per_mwh:g} USD/MWh; horizonte 48 h, se muestran las primeras 24"
    )
    print(df.round(2).to_string())
    m24 = margin(p[:24], df["charge_mw"], df["discharge_mw"], b)
    check = solve_numpy(p, b, soc0=0.0, terminal="free").objective
    print(
        f"\nMargen del día 1: {m24:,.2f} USD; objetivo 48 h: {sched.objective:,.2f} USD "
        f"(linprog: {check:,.2f})"
    )


def main(argv: Sequence[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--demo", action="store_true", help="resuelve un día sintético")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # consola de Windows (cp1252)
    if args.demo:
        _demo()
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
