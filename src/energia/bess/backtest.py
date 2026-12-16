"""Backtest walk-forward día a día del Proyecto C (PLAN.md, C.3–C.5 y C.10).

Para cada día D entre `start` y `end`:
1. la estrategia recibe la historia **truncada** a lo disponible en `gate(D)` (CMg hasta el
   final de D−2); nunca la serie completa;
2. un pronosticador (`PriceForecaster`) entrega 48 h (D y D+1) y el LP (`optimizer`) arma el
   plan con el SoC ejecutado al cierre de D−1; una regla (`RuleStrategy`) entrega carga y
   descarga de D directamente;
3. se ejecutan las horas de D, se liquidan con los precios reales (`split.check_scored_day(D)`
   antes de liquidar) y el SoC ejecutado pasa al día siguiente.

El techo S0 es el LP único sobre todo el período con los precios reales (s inicial = 0,
energía final valorada en 0); el techo rodante 48/24 es `run(Oracle(prices), ...)`.

CLI: `uv run python -m energia.bess.backtest --synthetic` corre S0, S0r, S1a, S1b, S2 y S3
sobre un año sintético (2024, con 2023 de historia) e imprime la tabla de captura.
"""

from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Literal

import numpy as np
import pandas as pd

from energia.bess import split
from energia.bess.battery import REFERENCE, Battery
from energia.bess.contracts import day_index, gate
from energia.bess.optimizer import SOLVERS, Terminal, margin
from energia.bess.strategies import (
    LastAvailableDay,
    Oracle,
    SeasonalNaive,
    SimpleRule,
    available_at_gate,
)

Solver = Literal["pyomo", "linprog"]
Refit = Literal["once", "monthly"]
_CODE_FILES = (
    "backtest.py", "strategies.py", "optimizer.py", "battery.py", "contracts.py",
    # C01: todo lo que decide la corrida confirmatoria (revisión pre-apertura, B4)
    "split.py", "s4.py", "evaluation.py", "blocklen.py", "confirm.py",
    "forecast/features.py", "forecast/lear.py", "forecast/gbm.py", "forecast/dfl.py",
)


# ---------------------------------------------------------------- metadatos


def code_fingerprint() -> dict[str, str | None]:
    """SHA de git (solo lectura; None si no hay repo) y SHA-256 de los módulos usados."""
    here = Path(__file__).resolve().parent
    try:
        sha = (
            subprocess.run(
                ["git", "rev-parse", "HEAD"], cwd=here, capture_output=True, text=True, timeout=10
            ).stdout.strip()
            or None
        )
    except (OSError, subprocess.SubprocessError):
        sha = None
    h = hashlib.sha256()
    for name in _CODE_FILES:
        h.update((here / name).read_bytes())
    return {"git_sha": sha, "modules_sha256": h.hexdigest()}


# ---------------------------------------------------------------- resultados


@dataclass
class BacktestResult:
    """Márgenes diarios (netos de κ), ejecución horaria y metadatos para auditar."""

    name: str
    daily: pd.DataFrame
    hourly: pd.DataFrame
    meta: dict = field(default_factory=dict)

    @property
    def margins(self) -> pd.Series:
        return self.daily["margin_usd"].rename(self.name)


def _is_rule(strategy) -> bool:
    return hasattr(strategy, "actions")


def _days(start: date, end: date) -> list[date]:
    if end < start:
        raise ValueError("end < start")
    return [start + timedelta(days=i) for i in range((end - start).days + 1)]


def _real_day(prices: pd.Series, d: date) -> tuple[pd.DatetimeIndex, np.ndarray]:
    idx = day_index(d)
    p = prices.reindex(idx).to_numpy(float)
    if not np.all(np.isfinite(p)):
        raise ValueError(f"faltan precios reales de {d}")
    return idx, p


def plan_day(
    strategy,
    prices_real: pd.Series,
    d: date,
    battery: Battery,
    soc0: float,
    *,
    solver: Solver = "linprog",
    terminal: Terminal = "free",
    history_prices: pd.Series | None = None,
) -> dict:
    """Plan del día `d` con la información de `gate(d)`.

    Devuelve `forecast` (Serie de 48 h o None en las reglas), `charge` y `discharge` de las
    horas de D y `plan_objective` (None en las reglas). No liquida. `history_prices` (si se
    da) es la versión de los precios que ve la estrategia (p. ej. con ruido de revisión); la
    liquidación siempre usa `prices_real`.
    """
    src = prices_real if history_prices is None else history_prices
    history = available_at_gate(src, d).copy()  # guarda de fuga: solo hasta D−2
    nh = len(day_index(d))
    if _is_rule(strategy):
        c, dis = strategy.actions(d, history, soc0, battery)
        return {"forecast": None, "charge": c, "discharge": dis, "plan_objective": None}
    fc = strategy.predict(d, history)
    expected = day_index(d, 2)
    if not fc.index.equals(expected[: len(fc)]) or len(fc) < nh:
        raise ValueError(f"{strategy.name}: el pronóstico de {d} no sigue day_index(d, 2)")
    vec = fc.to_numpy(float)
    if not np.all(np.isfinite(vec)):
        raise ValueError(f"{strategy.name}: pronóstico no finito para {d}")
    sched = SOLVERS[solver](vec, battery, soc0=soc0, terminal=terminal)
    return {
        "forecast": fc,
        "charge": sched.charge[:nh],
        "discharge": sched.discharge[:nh],
        "plan_objective": sched.objective,
    }


def run(
    strategy,
    prices_real: pd.Series,
    battery: Battery,
    start: date,
    end: date,
    *,
    soc0: float | None = None,
    solver: Solver = "linprog",
    terminal: Terminal = "free",
    refit: Refit = "once",
    history_prices: pd.Series | None = None,
) -> BacktestResult:
    """Walk-forward día a día (ver el docstring del módulo). Todas parten con s = s_min.

    `refit`: "once" ajusta una vez, en la compuerta de `start`; "monthly" además vuelve a
    ajustar el día 1 de cada mes con lo disponible en la compuerta de ese día (precios hasta
    el día 1 − 2), con los hiperparámetros que la estrategia ya trae (ficha C01, adenda;
    obligatorio en la corrida confirmatoria). Las fechas de ajuste quedan en `meta["fits"]`.
    `history_prices`: versión de los precios que ve la estrategia (por omisión, la real).
    """
    if refit not in ("once", "monthly"):
        raise ValueError(f"refit desconocido: {refit!r}")
    prices_real = prices_real.astype(float).sort_index()
    if prices_real.index.tz is None:
        raise ValueError("prices_real debe tener índice tz-aware (America/Santiago)")
    src = prices_real if history_prices is None else history_prices.astype(float).sort_index()
    days = _days(start, end)
    for d in days:  # antes de tocar nada: ningún día protegido
        split.check_scored_day(d)
    fits: list[str] = []

    def _fit(d: date) -> None:
        strategy.fit(available_at_gate(src, d).copy(), gate(d))
        fits.append(d.isoformat())

    _fit(start)
    s = battery.soc_min_mwh if soc0 is None else float(soc0)
    b = battery
    hourly, daily = [], []
    for d in days:
        if refit == "monthly" and d.day == 1 and d != start:
            _fit(d)
        plan = plan_day(
            strategy, prices_real, d, b, s, solver=solver, terminal=terminal,
            history_prices=history_prices if history_prices is None else src,
        )
        c, dis = plan["charge"], plan["discharge"]
        # SoC ejecutado hora a hora (la misma física que el LP)
        soc = s + np.cumsum(b.eta_charge * c - dis / b.eta_discharge)
        if soc.min() < b.soc_min_mwh - 1e-6 or soc.max() > b.soc_max_mwh + 1e-6:
            raise RuntimeError(f"{strategy.name}: SoC fuera de límites el {d}")
        soc = np.clip(soc, b.soc_min_mwh, b.soc_max_mwh)
        split.check_scored_day(d)
        idx, p = _real_day(prices_real, d)
        fc = plan["forecast"]
        p_plan = fc.to_numpy(float)[: len(idx)] if fc is not None else np.full(len(idx), np.nan)
        hourly.append(
            pd.DataFrame(
                {
                    "price_plan": p_plan,
                    "price_settle": p,
                    "charge_mw": c,
                    "discharge_mw": dis,
                    "soc_mwh": soc,
                },
                index=idx,
            )
        )
        daily.append(
            {
                "day": d,
                "soc_start_mwh": s,
                "soc_end_mwh": float(soc[-1]),
                "charge_mwh": float(c.sum()),
                "discharge_mwh": float(dis.sum()),
                "cycles": float(dis.sum()) / b.energy_mwh,
                "margin_usd": margin(p, c, dis, b),
                "margin_plan_usd": margin(p_plan, c, dis, b) if fc is not None else np.nan,
                "plan_objective_usd": plan["plan_objective"],
            }
        )
        s = float(soc[-1])
    h = pd.concat(hourly)
    h["margin_usd"] = h["price_settle"] * (h["discharge_mw"] - h["charge_mw"]) - (
        b.wear_usd_per_mwh * h["discharge_mw"]
    )
    meta = {
        "strategy": strategy.name,
        "params": repr(strategy) if not isinstance(strategy, Oracle) else "Oracle(perfect)",
        "battery": asdict(b),
        "start": start.isoformat(),
        "end": end.isoformat(),
        "solver": solver if not _is_rule(strategy) else "rule",
        "terminal": terminal,
        "horizon_h": 48,
        "execute_h": 24,
        "soc0_mwh": battery.soc_min_mwh if soc0 is None else float(soc0),
        "refit": refit,
        "fits": fits,
        "history_version": "real" if history_prices is None else "provided",
        **code_fingerprint(),
    }
    return BacktestResult(strategy.name, pd.DataFrame(daily).set_index("day"), h, meta)


def ceiling_global(
    prices_real: pd.Series,
    battery: Battery,
    start: date,
    end: date,
    *,
    solver: Solver = "linprog",
    name: str = "S0",
) -> BacktestResult:
    """S0: LP único sobre todo el período con precios reales (s0 = s_min, valor final 0)."""
    days = _days(start, end)
    for d in days:
        split.check_scored_day(d)
    idx = day_index(start, len(days))
    p = prices_real.astype(float).reindex(idx).to_numpy(float)
    if not np.all(np.isfinite(p)):
        raise ValueError("faltan precios reales en el período")
    sched = SOLVERS[solver](p, battery, soc0=battery.soc_min_mwh, terminal=0.0)
    b = battery
    h = pd.DataFrame(
        {
            "price_plan": p,
            "price_settle": p,
            "charge_mw": sched.charge,
            "discharge_mw": sched.discharge,
            "soc_mwh": sched.soc,
        },
        index=idx,
    )
    h["margin_usd"] = p * (sched.discharge - sched.charge) - b.wear_usd_per_mwh * sched.discharge
    g = h.groupby(idx.date)
    daily = pd.DataFrame(
        {
            "soc_end_mwh": g["soc_mwh"].last(),
            "charge_mwh": g["charge_mw"].sum(),
            "discharge_mwh": g["discharge_mw"].sum(),
            "margin_usd": g["margin_usd"].sum(),
        }
    )
    daily["soc_start_mwh"] = daily["soc_end_mwh"].shift(1).fillna(b.soc_min_mwh)
    daily["cycles"] = daily["discharge_mwh"] / b.energy_mwh
    daily.index.name = "day"
    meta = {
        "strategy": name,
        "params": "LP único, s0 = s_min, valor final 0",
        "battery": asdict(b),
        "start": start.isoformat(),
        "end": end.isoformat(),
        "solver": solver,
        "objective_usd": sched.objective,
        **code_fingerprint(),
    }
    return BacktestResult(name, daily, h, meta)


def margins_table(results: Sequence[BacktestResult]) -> pd.DataFrame:
    """Márgenes diarios lado a lado (una columna por estrategia)."""
    return pd.concat([r.margins for r in results], axis=1)


# ---------------------------------------------------------------- datos sintéticos


def synthetic_series(start: date, end: date, seed: int = 0) -> pd.Series:
    """Precios horarios sintéticos (USD/MWh ≥ 0) en hora local, con curva de pato, fin de
    semana, nivel diario AR(1) y ruido. Solo para tests y la demo; no son precios reales."""
    rng = np.random.default_rng(seed)
    days = _days(start, end)
    idx = day_index(start, len(days))
    level = np.empty(len(days))
    x = 0.0
    for i in range(len(days)):
        x = 0.8 * x + rng.normal(0, 0.12)
        level[i] = np.exp(x)
    pos = {d: i for i, d in enumerate(days)}
    di = np.array([pos[d] for d in idx.date])
    h = idx.hour.to_numpy()
    wd = idx.weekday.to_numpy()
    doy = idx.dayofyear.to_numpy()
    solar = 55 + 20 * np.cos(2 * np.pi * (doy - 355) / 365.25)  # más hondo en verano austral
    base = 70 + 35 * np.cos(2 * np.pi * (h - 21) / 24) - solar * np.exp(-((h - 13) ** 2) / 8)
    weekend = np.where(wd == 6, 0.8, np.where(wd == 5, 0.9, 1.0))
    p = base * weekend * level[di] + rng.normal(0, 6, len(idx))
    return pd.Series(np.clip(p, 0, None), index=idx, name="cmg_usd_mwh")


def _synthetic_demo(seed: int, k: int, B: int) -> None:
    from energia.bess.evaluation import (
        capture_table,
        low_ceiling_days,
        top_days_share,
    )

    b = REFERENCE
    prices = synthetic_series(date(2023, 1, 1), date(2025, 1, 1), seed=seed)
    start, end = date(2024, 1, 1), date(2024, 12, 31)
    results = [
        ceiling_global(prices, b, start, end),
        run(Oracle(prices), prices, b, start, end),
        run(SimpleRule.frozen(date(2023, 1, 1), date(2023, 12, 30)), prices, b, start, end),
        run(SimpleRule.monthly(), prices, b, start, end),
        run(LastAvailableDay(), prices, b, start, end),
        run(SeasonalNaive(k=k), prices, b, start, end),
    ]
    m = margins_table(results)
    names = [r.name for r in results]
    tab = capture_table(m, names, baseline="S1b", power_mw=b.power_mw, B=B, seed=0)
    print(
        f"Año sintético {start}→{end} (semilla {seed}); batería {b.power_mw:g} MW / "
        f"{b.energy_mwh:g} MWh, RTE {b.rte:.0%}, κ = {b.wear_usd_per_mwh:g} USD/MWh; "
        f"IC 95 % bootstrap circular pareado, bloques de 7 días, B = {B}"
    )
    out = pd.DataFrame(
        {
            "USD/MW-año": tab["margin_usd_mw_year"].map("{:,.0f}".format),
            "captura": tab["capture"].map("{:.1%}".format),
            "IC captura": [
                f"[{lo:.1%}, {hi:.1%}]"
                for lo, hi in zip(tab["capture_lo"], tab["capture_hi"], strict=True)
            ],
            "dif. vs S1b (pts)": [
                "" if pd.isna(v) else f"{100 * v:+.1f} [{100 * lo:+.1f}, {100 * hi:+.1f}]"
                for v, lo, hi in zip(tab["diff"], tab["diff_lo"], tab["diff_hi"], strict=True)
            ],
        }
    )
    print(out.to_string())
    print(
        f"\nDías con techo < 1 USD/MW: {low_ceiling_days(m, b.power_mw)}; "
        f"10 mejores días = {top_days_share(m):.1%} del techo; "
        f"techo rodante / LP único = {m['S0r'].sum() / m['S0'].sum():.4f}"
    )


def main(argv: Sequence[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--synthetic", action="store_true", help="corre sobre un año sintético")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--k", type=int, default=4, help="semanas de S3")
    ap.add_argument("--B", type=int, default=10_000, help="réplicas del bootstrap")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if args.synthetic:
        _synthetic_demo(args.seed, args.k, args.B)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
