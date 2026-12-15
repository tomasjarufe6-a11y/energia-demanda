"""CLI del exportador: `uv run python -m energia.bess.export --synthetic`.

Con `--synthetic` corre un backtest sintético (`backtest.synthetic_series`: dos barras, dos
años, S3 como "mi estrategia", S1b como regla simple y S0 como techo) y escribe todos los JSON
de `/baterias/` con `synthetic: true`. Sin `--synthetic` todavía no hay tubería real: falla.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np

from energia.bess.backtest import ceiling_global, code_fingerprint, run, synthetic_series
from energia.bess.battery import REFERENCE, Battery
from energia.bess.export.core import day_matrix, make_meta
from energia.bess.export.files import (
    export_cumulative,
    export_days,
    export_grid,
    export_index,
    export_prices,
    export_questions,
    export_registry,
    mini_chart,
    pick_jumps,
    write_bundle,
)
from energia.bess.export.grid import AXES, compute_grids, per_year, run_period
from energia.bess.strategies import SeasonalNaive, SimpleRule

ROOT = Path(__file__).resolve().parents[4]
DEFAULT_OUT = ROOT / "web" / "public" / "data" / "bess"
DEFAULTS = {
    "power_mw": REFERENCE.power_mw,
    "duration_h": REFERENCE.duration_h,
    "rte": REFERENCE.rte,
    "wear_usd_mwh": REFERENCE.wear_usd_per_mwh,
    "capex_usd_kwh": 180.0,
    "om_frac_year": 0.02,
    "life_years": 20.0,
}


@dataclass(frozen=True)
class SynthBus:
    id: str
    name: str
    seed: int
    scale: float


@dataclass(frozen=True)
class SynthPeriod:
    id: str
    label: str
    start: date
    end: date


SYNTH_BUSES = (
    SynthBus("sint-norte", "Barra sintética norte", 11, 1.0),
    SynthBus("sint-centro", "Barra sintética centro", 12, 0.8),
)
SYNTH_PERIODS = (
    SynthPeriod("anio-1", "Año sintético 1", date(2023, 1, 1), date(2023, 12, 31)),
    SynthPeriod("anio-2", "Año sintético 2", date(2024, 1, 1), date(2024, 12, 31)),
)


def synthetic_bundle(
    meta: dict[str, Any],
    *,
    buses: Sequence[SynthBus] = SYNTH_BUSES,
    periods: Sequence[SynthPeriod] = SYNTH_PERIODS,
    axes: dict[str, list[float]] | None = None,
    battery: Battery = REFERENCE,
    history_start: date = date(2022, 1, 1),
    workers: int | None = None,
) -> dict[str, dict[str, Any]]:
    """Todos los archivos (ruta relativa → objeto) desde un backtest sintético."""
    if not meta["synthetic"]:
        raise ValueError("synthetic_bundle exige meta.synthetic = true")
    ax = axes or AXES
    last = max(p.end for p in periods)
    files: dict[str, dict[str, Any]] = {}
    runs: dict[tuple[str, str], dict[str, Any]] = {}
    for bus in buses:
        prices = synthetic_series(history_start, last, seed=bus.seed) * bus.scale
        for per in periods:
            s3 = run(SeasonalNaive(k=4), prices, battery, per.start, per.end)
            rule = run(SimpleRule.monthly(), prices, battery, per.start, per.end)
            s0 = ceiling_global(prices, battery, per.start, per.end)
            days, real = day_matrix(prices, per.start, per.end)
            _, fc = day_matrix(s3.hourly["price_plan"], per.start, per.end)
            runs[(bus.id, per.id)] = {
                "s3": s3,
                "rule": rule,
                "s0": s0,
                "days": days,
                "real": real,
                "fc": fc,
            }
            print(f"backtest {bus.id} {per.id}: {len(days)} días", flush=True)

    # Los precios publicados (redondeados) son los mismos con los que se calcula la grilla.
    for key, r in runs.items():
        r["prices"] = export_prices(
            meta, bus=key[0], period=key[1], days=r["days"], real=r["real"], forecast=r["fc"]
        )
    mats = {
        f"{b}_{p}": (
            np.array(r["prices"]["real"]).reshape(-1, 24),
            np.array(r["prices"]["forecast"]).reshape(-1, 24),
        )
        for (b, p), r in runs.items()
    }
    grids = compute_grids(mats, ax, workers)
    for (b, p), r in runs.items():
        files[f"prices/{b}_{p}.json"] = r["prices"]
        files[f"grid/{b}_{p}.json"] = export_grid(
            meta, bus=b, period=p, days=r["days"], axes=ax, grid=grids[f"{b}_{p}"]
        )

    # Barra y período por defecto: día en la vida, acumulado y preguntas.
    bus0, per0 = buses[0], periods[-1]
    r0 = runs[(bus0.id, per0.id)]
    s3, rule, s0 = r0["s3"], r0["rule"], r0["s0"]
    margins = s0.daily[["margin_usd"]].rename(columns={"margin_usd": "S0"})
    margins["S3"] = s3.daily["margin_usd"]
    margins["S1b"] = rule.daily["margin_usd"]
    cumulative = export_cumulative(
        meta,
        bus=bus0.id,
        period=per0.id,
        margins=margins,
        ceiling="S0",
        strategy="S3",
        rule="S1b",
        power_mw=battery.power_mw,
    )
    files["cumulative.json"] = cumulative
    jumps = pick_jumps(s3.daily["margin_usd"], synthetic=True)
    files["days.json"] = export_days(
        meta,
        bus=bus0.id,
        period=per0.id,
        hourly=s3.hourly,
        ceiling_daily=s0.daily["margin_usd"],
        battery=battery,
        strategy="S3",
        jumps=jumps,
        extra_dates=[date.fromisoformat(c["date"]) for c in cumulative["costly_days"]],
    )

    def grid_at(b: str, p: str, dur: float) -> float:
        """Margen por MW-año de la grilla en (dur, rte y κ de referencia); interpola si falta."""
        g = files[f"grid/{b}_{p}.json"]
        try:
            i = ax["duration_h"].index(dur)
            j = ax["rte"].index(battery.rte)
            k = ax["wear_usd_mwh"].index(battery.wear_usd_per_mwh)
        except ValueError:
            real, fc = mats[f"{b}_{p}"]
            res = run_period(real, fc, dur, battery.rte, battery.wear_usd_per_mwh)
            return per_year(res.margin or 0.0, res.days)
        return g["margin"][(i * len(ax["rte"]) + j) * len(ax["wear_usd_mwh"]) + k]

    hourly = s3.hourly
    charge_by_hour = hourly.groupby(hourly.index.hour)["charge_mw"].mean()
    questions = [
        {
            "id": "hora-carga",
            "question": "¿A qué hora se carga la batería?",
            "predict": {
                "prompt": "Antes de mirar: ¿a qué hora crees que carga más?",
                "options": ["De madrugada", "Al mediodía", "En la tarde"],
            },
            "chart": mini_chart(
                "bar",
                "MW",
                [str(h) for h in range(24)],
                {"Carga media": [float(charge_by_hour.get(h, 0.0)) for h in range(24)]},
            ),
        },
        {
            "id": "duracion",
            "question": "¿Conviene una batería de 2 o de 4 horas?",
            "params": {"duration_h": 2},
            "chart": mini_chart(
                "bar",
                "US$/MW-año",
                [f"{h:g} h" for h in ax["duration_h"]],
                {"Margen": [grid_at(bus0.id, per0.id, h) for h in ax["duration_h"]]},
            ),
        },
        {
            "id": "barra",
            "question": "¿En qué barra rinde más?",
            "params": {"bus": buses[-1].id},
            "chart": mini_chart(
                "bar",
                "US$/MW-año",
                [b.name for b in buses],
                {"Margen": [grid_at(b.id, per0.id, battery.duration_h) for b in buses]},
            ),
        },
        {
            "id": "anios",
            "question": "¿Cómo cambió el margen año a año?",
            "params": {"period": periods[0].id},
            "chart": mini_chart(
                "bar",
                "US$/MW-año",
                [p.label for p in periods],
                {"Margen": [grid_at(bus0.id, p.id, battery.duration_h) for p in periods]},
            ),
        },
    ]
    files["questions.json"] = export_questions(meta, questions)
    files["registry.json"] = export_registry(meta, live_since=None, entries=[])
    files["index.json"] = export_index(
        meta,
        buses=[{"id": b.id, "name": b.name} for b in buses],
        periods=[
            {"id": p.id, "label": p.label, "start": str(p.start), "end": str(p.end)}
            for p in periods
        ],
        default_bus=bus0.id,
        default_period=per0.id,
        defaults=DEFAULTS,
        headline=None,
    )
    return files


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--synthetic", action="store_true", help="backtest sintético")
    ap.add_argument("--audit-report", type=Path, default=None, help="informe de auditoría")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help="carpeta de salida")
    ap.add_argument("--workers", type=int, default=None, help="procesos para la grilla")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not args.synthetic:
        ap.error("todavía no hay backtest real que exportar: usa --synthetic")
    meta = make_meta(
        synthetic=True,
        audit_report=args.audit_report,
        source_commit=code_fingerprint()["git_sha"],
    )
    files = synthetic_bundle(meta, workers=args.workers)
    paths = write_bundle(args.out, files)
    print(f"{len(paths)} archivos en {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
