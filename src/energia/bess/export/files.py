"""Una función por archivo del contrato (`web/src/lib/bess-contracts.ts`).

Cada función recibe DataFrames y metadatos ya calculados, aplica las reglas de publicación y
devuelve el objeto JSON (un `dict`) listo para `write_bundle`. Nada se formatea: solo se redondea
a la precisión de `core`.
"""

from __future__ import annotations

import shutil
from collections.abc import Iterable, Mapping, Sequence
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from energia.bess.battery import Battery
from energia.bess.export.core import (
    PER_MW_DEC,
    POWER_DEC,
    PRICE_DEC,
    SOC_DEC,
    USD_DEC,
    PublicationError,
    as_date,
    check_days,
    publishable,
    rnd,
    rnd_list,
    write_json,
)
from energia.bess.strategies import daily_profiles

#: Máximo de días con precios horarios fuera de `prices/` (días mostrados en "un día en la vida").
MAX_SHOWN_DAYS = 31
JUMP_KEYS = ("typical", "cloudy", "best", "worst")
#: Archivos y carpetas que escribe el exportador (se limpian antes de escribir).
MANAGED = (
    "index.json",
    "days.json",
    "cumulative.json",
    "questions.json",
    "registry.json",
    "grid",
    "prices",
)


def battery_params(b: Battery) -> dict[str, float]:
    """`BatteryParams` del contrato."""
    return {
        "power_mw": float(b.power_mw),
        "duration_h": float(b.duration_h),
        "rte": float(b.rte),
        "wear_usd_mwh": float(b.wear_usd_per_mwh),
    }


# ---------------------------------------------------------------- index.json


def export_index(
    meta: dict[str, Any],
    *,
    buses: Sequence[Mapping[str, str]],
    periods: Sequence[Mapping[str, str]],
    default_bus: str,
    default_period: str,
    defaults: Mapping[str, float],
    headline: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """`BessIndex`. El titular solo se publica con `meta` auditado y no sintético."""
    if headline is not None and not publishable(meta):
        raise PublicationError("el titular exige audited = true y synthetic = false")
    bus_ids = [b["id"] for b in buses]
    per_ids = [p["id"] for p in periods]
    if default_bus not in bus_ids or default_period not in per_ids:
        raise ValueError("default_bus o default_period no están en las listas")
    pers = []
    for p in periods:
        start, end = as_date(p["start"]), as_date(p["end"])
        check_days([start, end])
        pers.append({"id": p["id"], "label": p["label"], "start": str(start), "end": str(end)})
    keys = ("power_mw", "duration_h", "rte", "wear_usd_mwh")
    keys += ("capex_usd_kwh", "om_frac_year", "life_years")
    return {
        "meta": meta,
        "buses": [{"id": b["id"], "name": b["name"]} for b in buses],
        "periods": pers,
        "default_bus": default_bus,
        "default_period": default_period,
        "defaults": {k: float(defaults[k]) for k in keys},
        "headline": None if headline is None else dict(headline),
    }


# ---------------------------------------------------------------- days.json


def pick_jumps(
    daily_margin: pd.Series,
    cloudy: Iterable[date] = (),
    *,
    synthetic: bool = False,
) -> dict[str, dict[str, str]]:
    """Saltos del día en la vida: típico (margen mediano), mejor, peor y, si se dan días
    nublados, el nublado más cercano a la mediana."""
    s = daily_margin.dropna().sort_values(kind="mergesort")
    if s.empty:
        return {}
    pre = "Sintético: " if synthetic else ""
    med = s.iloc[len(s) // 2]

    def jump(d, why: str) -> dict[str, str]:
        return {"date": str(as_date(d)), "why": pre + why}

    out = {
        "typical": jump(s.index[len(s) // 2], "el día con el margen mediano del período."),
        "best": jump(s.index[-1], "el día de mayor margen del período."),
        "worst": jump(s.index[0], "el día de menor margen del período."),
    }
    cl = {as_date(d) for d in cloudy}
    cand = s[[as_date(d) in cl for d in s.index]]
    if not cand.empty:
        d = (cand - med).abs().sort_values(kind="mergesort").index[0]
        out["cloudy"] = jump(d, "un día nublado de margen cercano al mediano.")
    return {k: out[k] for k in JUMP_KEYS if k in out}


def _day_rows(hourly: pd.DataFrame, d: date) -> pd.DataFrame:
    rows = hourly[hourly.index.date == d]
    if rows.empty:
        raise ValueError(f"no hay horas de {d} en el backtest")
    return rows


def _as24(rows: pd.DataFrame, col: str, d: date) -> np.ndarray:
    days, mat = daily_profiles(rows[col].astype(float), d, d)
    if not days:
        raise ValueError(f"{col} vacío el {d}")
    return mat[0]


def export_days(
    meta: dict[str, Any],
    *,
    bus: str,
    period: str,
    hourly: pd.DataFrame,
    ceiling_daily: pd.Series,
    battery: Battery,
    strategy: str,
    jumps: Mapping[str, Mapping[str, str]],
    extra_dates: Iterable[date] = (),
) -> dict[str, Any]:
    """`BessDays` solo con los días mostrados: los saltos y `extra_dates` (p. ej. los días que
    más costaron). `hourly` es `BacktestResult.hourly` de la estrategia (columnas `price_plan`,
    `price_settle`, `charge_mw`, `discharge_mw`, `soc_mwh`); `ceiling_daily`, el margen diario
    del techo en USD (índice = fecha)."""
    bad = set(jumps) - set(JUMP_KEYS)
    if bad:
        raise ValueError(f"saltos desconocidos: {sorted(bad)}")
    dates = sorted({as_date(j["date"]) for j in jumps.values()} | {as_date(d) for d in extra_dates})
    if len(dates) > MAX_SHOWN_DAYS:
        raise PublicationError(
            f"days.json mostraría {len(dates)} días (> {MAX_SHOWN_DAYS}): no se publica la serie"
        )
    check_days(dates)
    ceil = {as_date(k): float(v) for k, v in ceiling_daily.items()}
    kappa = battery.wear_usd_per_mwh
    e = battery.energy_mwh
    out = []
    for d in dates:
        rows = _day_rows(hourly, d)
        p = rows["price_settle"].to_numpy(float)
        c = rows["charge_mw"].to_numpy(float)
        dis = rows["discharge_mw"].to_numpy(float)
        bought, sold, wear = float(p @ c), float(p @ dis), kappa * float(dis.sum())
        has_fc = rows["price_plan"].notna().all()
        out.append(
            {
                "date": str(d),
                "price": rnd_list(_as24(rows, "price_settle", d), PRICE_DEC),
                "forecast": rnd_list(_as24(rows, "price_plan", d), PRICE_DEC) if has_fc else None,
                "charge": rnd_list(_as24(rows, "charge_mw", d), POWER_DEC),
                "discharge": rnd_list(_as24(rows, "discharge_mw", d), POWER_DEC),
                "soc": rnd_list(np.clip(_as24(rows, "soc_mwh", d) / e, 0, 1), SOC_DEC),
                "bought_usd": rnd(bought, USD_DEC),
                "sold_usd": rnd(sold, USD_DEC),
                "wear_usd": rnd(wear, USD_DEC),
                "margin_usd": rnd(sold - bought - wear, USD_DEC),
                "ceiling_usd": rnd(ceil[d], USD_DEC),
            }
        )
    return {
        "meta": meta,
        "bus": bus,
        "period": period,
        "battery": battery_params(battery),
        "strategy": strategy,
        "days": out,
        "jumps": {k: {"date": str(as_date(v["date"])), "why": v["why"]} for k, v in jumps.items()},
    }


# ---------------------------------------------------------------- grid/{bus}_{period}.json


def export_grid(
    meta: dict[str, Any],
    *,
    bus: str,
    period: str,
    days: Sequence[date],
    axes: Mapping[str, Sequence[float]],
    grid: Mapping[str, Sequence[float | None]],
) -> dict[str, Any]:
    """`BessGrid` a partir de `grid.compute_grid` (días del período en `days`)."""
    check_days(days)
    n = len(axes["duration_h"]) * len(axes["rte"]) * len(axes["wear_usd_mwh"])
    for k in ("margin", "ceiling", "cycles"):
        if len(grid[k]) != n:
            raise ValueError(f"grid[{k!r}] tiene {len(grid[k])} valores y se esperan {n}")
        if any(v is None for v in grid[k]):
            raise ValueError(f"grid[{k!r}] tiene huecos (¿falta el pronóstico?)")
    return {
        "meta": meta,
        "bus": bus,
        "period": period,
        "soc_convention": "start-empty-end-free",
        "axes": {k: [float(x) for x in axes[k]] for k in ("duration_h", "rte", "wear_usd_mwh")},
        "margin": rnd_list(grid["margin"], PER_MW_DEC),
        "ceiling": rnd_list(grid["ceiling"], PER_MW_DEC),
        "cycles": rnd_list(grid["cycles"], PER_MW_DEC),
    }


# ---------------------------------------------------------------- prices/{bus}_{period}.json


def export_prices(
    meta: dict[str, Any],
    *,
    bus: str,
    period: str,
    days: Sequence[date],
    real: np.ndarray,
    forecast: np.ndarray | None,
) -> dict[str, Any]:
    """`BessPrices` (serie horaria completa del período para el Worker).

    Solo con datos sintéticos: con CMg reales nunca se publica la serie completa (ver el README
    del exportador). `real` y `forecast` son matrices (días × 24) de `core.day_matrix`.
    """
    if not meta["synthetic"]:
        raise PublicationError("prices/ con la serie completa solo se publica con synthetic = true")
    check_days(days)
    real = np.asarray(real, float)
    if real.shape != (len(days), 24):
        raise ValueError("real debe ser (días × 24)")
    if forecast is not None and np.asarray(forecast).shape != real.shape:
        raise ValueError("forecast debe tener la forma de real")
    return {
        "meta": meta,
        "bus": bus,
        "period": period,
        "start": str(as_date(days[0])),
        "real": rnd_list(real.ravel(), PRICE_DEC),
        "forecast": None if forecast is None else rnd_list(np.ravel(forecast), PRICE_DEC),
    }


# ---------------------------------------------------------------- cumulative.json


def export_cumulative(
    meta: dict[str, Any],
    *,
    bus: str,
    period: str,
    margins: pd.DataFrame,
    ceiling: str,
    strategy: str,
    rule: str,
    power_mw: float,
    n_costly: int = 5,
    notes: Mapping[date, str] | None = None,
) -> dict[str, Any]:
    """`BessCumulative`: acumulados diarios por MW de techo, estrategia y regla.

    `margins` tiene un renglón por día (índice = fecha) y márgenes diarios en USD de la batería
    (se dividen por `power_mw`). `costly_days` son los `n_costly` días de mayor techo − estrategia.
    """
    m = margins.sort_index()
    dates = check_days(m.index)
    per_mw = m[[ceiling, strategy, rule]].astype(float) / power_mw
    if not np.all(np.isfinite(per_mw.to_numpy())):
        raise ValueError("márgenes no finitos")
    cum = per_mw.cumsum()
    cost = (per_mw[ceiling] - per_mw[strategy]).sort_values(ascending=False, kind="mergesort")
    notes = {as_date(k): v for k, v in (notes or {}).items()}
    return {
        "meta": meta,
        "bus": bus,
        "period": period,
        "dates": [str(d) for d in dates],
        "ceiling": rnd_list(cum[ceiling], PER_MW_DEC),
        "strategy": rnd_list(cum[strategy], PER_MW_DEC),
        "rule": rnd_list(cum[rule], PER_MW_DEC),
        "costly_days": [
            {
                "date": str(as_date(d)),
                "cost_usd_mw": rnd(v, PER_MW_DEC),
                "note": notes.get(as_date(d)),
            }
            for d, v in cost.head(n_costly).items()
        ],
    }


# ---------------------------------------------------------------- questions.json


def mini_chart(
    kind: str, unit: str, categories: Sequence[str], series: Mapping[str, Sequence[float | None]]
) -> dict[str, Any]:
    if kind not in ("bar", "line"):
        raise ValueError("type debe ser 'bar' o 'line'")
    out = []
    for name, vals in series.items():
        if len(vals) != len(categories):
            raise ValueError(f"la serie {name!r} no tiene un valor por categoría")
        out.append({"name": name, "values": [None if v is None else rnd(v, 2) for v in vals]})
    return {"type": kind, "unit": unit, "categories": list(categories), "series": out}


def export_questions(
    meta: dict[str, Any], questions: Sequence[Mapping[str, Any]]
) -> dict[str, Any]:
    """`BessQuestions`. Una respuesta con frase exige `meta` auditado y no sintético."""
    out = []
    for q in questions:
        if q.get("answer") is not None and not publishable(meta):
            raise PublicationError(f"la respuesta de {q['id']!r} exige audited y no synthetic")
        out.append(
            {
                "id": str(q["id"]),
                "question": str(q["question"]),
                "answer": q.get("answer"),
                "chart": q.get("chart"),
                "params": q.get("params"),
                "predict": q.get("predict"),
            }
        )
    return {"meta": meta, "questions": out}


# ---------------------------------------------------------------- registry.json


def export_registry(
    meta: dict[str, Any],
    *,
    live_since: date | None,
    entries: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """`BessRegistry`: planes sellados del vivo (vacío mientras no empiece)."""
    check_days([as_date(e["date"]) for e in entries])
    keys = (
        "date",
        "planned_at",
        "commit",
        "commit_url",
        "charge_hours",
        "discharge_hours",
        "status",
        "margin_usd",
        "ceiling_usd",
    )
    rows = []
    for e in entries:
        if e["status"] not in ("pending", "provisional", "final"):
            raise ValueError(f"status inválido: {e['status']!r}")
        r = {k: e.get(k) for k in keys}
        r["date"] = str(as_date(e["date"]))
        for k in ("margin_usd", "ceiling_usd"):
            r[k] = None if r[k] is None else rnd(r[k], USD_DEC)
        rows.append(r)
    return {
        "meta": meta,
        "live_since": None if live_since is None else str(as_date(live_since)),
        "entries": rows,
    }


# ---------------------------------------------------------------- escritura


def check_bundle(files: Mapping[str, Mapping[str, Any]]) -> None:
    """Última guarda antes de escribir: misma `meta` en todo, y sin series crudas completas
    cuando los datos no son sintéticos (ni `prices/` ni más de `MAX_SHOWN_DAYS` días)."""
    metas = {repr(sorted(f["meta"].items())) for f in files.values()}
    if len(metas) != 1:
        raise PublicationError("los archivos no comparten la misma meta")
    meta = next(iter(files.values()))["meta"]
    if not meta["synthetic"]:
        raw = [k for k in files if k.startswith("prices/")]
        if raw:
            raise PublicationError(f"series completas de CMg reales: {raw}")
    days = files.get("days.json")
    if days is not None and len(days["days"]) > MAX_SHOWN_DAYS:
        raise PublicationError("days.json trae más días de los que se muestran")


def write_bundle(out_dir: Path, files: Mapping[str, Mapping[str, Any]]) -> list[Path]:
    """Borra lo que escribe el exportador en `out_dir` y escribe `files` (ruta → objeto)."""
    check_bundle(files)
    out_dir = Path(out_dir)
    for name in MANAGED:
        p = out_dir / name
        if p.is_dir():
            shutil.rmtree(p)
        elif p.exists():
            p.unlink()
    return [write_json(out_dir, rel, obj) for rel, obj in files.items()]
