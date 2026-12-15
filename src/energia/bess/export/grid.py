"""Grilla del simulador con la convención del navegador (`web/src/lib/bess-lp.ts`).

Por MW (P = 1), día a día: cada día es un LP de 24 h (`optimizer.solve_numpy`) que empieza
vacío (s0 = 0) y termina libre. El margen de "mi estrategia" planifica con el pronóstico del
día y se liquida con el real; el techo planifica y liquida con el real. Los ciclos salen del plan
de la estrategia (o del techo si no hay pronóstico). Es `runPeriod` de `bess-lp.ts` en Python,
para que el "≈" de la grilla y el exacto del Worker coincidan.
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass

import numpy as np

from energia.bess.battery import Battery
from energia.bess.optimizer import margin, solve_numpy

#: Ejes del contrato (8 duraciones × 6 eficiencias × 6 desgastes).
AXES: dict[str, list[float]] = {
    "duration_h": [1, 2, 3, 4, 5, 6, 7, 8],
    "rte": [0.7, 0.75, 0.8, 0.85, 0.9, 0.95],
    "wear_usd_mwh": [0, 5, 10, 15, 20, 30],
}


@dataclass(frozen=True)
class PeriodResult:
    """Totales del período por MW (USD y ciclos), como `YearResult` de `bess-lp.ts`."""

    margin: float | None
    ceiling: float
    cycles: float
    days: int


def per_year(total: float, days: int) -> float:
    """`perYear` de `bess-lp.ts`: total del período a base de 365 días."""
    return total * 365.0 / days if days > 0 else 0.0


def run_period(
    real: np.ndarray,
    forecast: np.ndarray | None,
    duration_h: float,
    rte: float,
    wear_usd_mwh: float,
) -> PeriodResult:
    """`runPeriod` de `bess-lp.ts`: `real` y `forecast` son matrices (días × 24)."""
    b = Battery(power_mw=1.0, duration_h=duration_h, rte=rte, wear_usd_per_mwh=wear_usd_mwh)
    real = np.asarray(real, dtype=float)
    fc = None if forecast is None else np.asarray(forecast, dtype=float)
    if real.ndim != 2 or real.shape[1] != 24 or (fc is not None and fc.shape != real.shape):
        raise ValueError("real y forecast deben ser matrices (días × 24) del mismo tamaño")
    m = ceil = dis = 0.0
    for d in range(real.shape[0]):
        r = real[d]
        best = solve_numpy(r, b, soc0=0.0, terminal="free")
        ceil += margin(r, best.charge, best.discharge, b)
        if fc is not None:
            plan = solve_numpy(fc[d], b, soc0=0.0, terminal="free")
            m += margin(r, plan.charge, plan.discharge, b)
            dis += float(plan.discharge.sum())
        else:
            dis += float(best.discharge.sum())
    return PeriodResult(
        margin=m if fc is not None else None,
        ceiling=ceil,
        cycles=dis / duration_h,
        days=real.shape[0],
    )


def _cell(args) -> tuple[float | None, float, float]:
    real, fc, dur, rte, wear = args
    r = run_period(real, fc, dur, rte, wear)
    return (
        None if r.margin is None else per_year(r.margin, r.days),
        per_year(r.ceiling, r.days),
        per_year(r.cycles, r.days),
    )


def _slab(args) -> list[tuple[float | None, float, float]]:
    real, fc, dur, rtes, wears = args
    return [_cell((real, fc, dur, rte, w)) for rte in rtes for w in wears]


def compute_grid(
    real: np.ndarray,
    forecast: np.ndarray | None,
    axes: dict[str, Sequence[float]] | None = None,
    workers: int | None = None,
) -> dict[str, list[float | None]]:
    """Margen, techo y ciclos anualizados por MW en el orden plano del contrato:
    i = (iDur·nRte + iRte)·nWear + iWear. Sin redondear (eso lo hace el exportador)."""
    return compute_grids({"_": (real, forecast)}, axes, workers)["_"]


def compute_grids(
    series: dict[str, tuple[np.ndarray, np.ndarray | None]],
    axes: dict[str, Sequence[float]] | None = None,
    workers: int | None = None,
) -> dict[str, dict[str, list[float | None]]]:
    """`compute_grid` para varias barras y períodos a la vez (un solo grupo de procesos)."""
    ax = axes or AXES
    durs, rtes, wears = list(ax["duration_h"]), list(ax["rte"]), list(ax["wear_usd_mwh"])
    keys = list(series)
    jobs = [(series[k][0], series[k][1], d, rtes, wears) for k in keys for d in durs]
    n = workers if workers is not None else min(len(jobs), os.cpu_count() or 1)
    if n <= 1:
        slabs = [_slab(j) for j in jobs]
    else:
        with ProcessPoolExecutor(max_workers=n) as ex:
            slabs = list(ex.map(_slab, jobs))
    out = {}
    for i, k in enumerate(keys):
        cells = [c for s in slabs[i * len(durs) : (i + 1) * len(durs)] for c in s]
        out[k] = {
            "margin": [c[0] for c in cells],
            "ceiling": [c[1] for c in cells],
            "cycles": [c[2] for c in cells],
        }
    return out
