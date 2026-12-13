"""Backtest walk-forward día a día con compuerta (08:00 de D−1).

Para cada día objetivo D de [start, end]:
1. `split.check_target_day(D)` (guardas del ensayo y de la prueba final);
2. corte de todas las fuentes en `gate(D)` (nada con `disponible_desde` > compuerta);
3. `model.update(d, observado)` con cada día que se volvió observable (D−2) — modelos en línea;
4. `model.fit(History)` si toca según el calendario de reentreno (`refit`);
5. `build_features([D], corte, as_of=gate(D))` con comprobación de compuerta celda a celda;
6. `model.predict(D, features)` → una predicción por hora local (23/24/25).

Las predicciones se guardan en parquet junto a un JSON con el SHA-256 del CSV canónico
(`canonical_csv`), que es lo que se congela y se compara entre corridas.

Uso:
    uv run python -m energia.backtest --model naive_weekly --start 2024-03-15 --end 2025-03-31
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from energia.data.sources import Sources
from energia.features.build import FeatureMatrix, build_features
from energia.split import check_target_day, dev_limit
from energia.timeutil import TZ_LOCAL, gate

log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[2]
PREDICTIONS_DIR = ROOT / "data" / "interim" / "predictions"  # fuera de git
REFIT_CHOICES = ("never", "daily", "weekly", "monthly")
CANONICAL_COLUMNS = ["ts_utc", "date_local", "hour_index", "model", "yhat"]
MIN_HISTORY_DAYS = 28  # el CLI exige demanda desde start − 28 días


class DataNotReady(RuntimeError):
    """Faltan datos para correr el backtest pedido."""


# --------------------------------------------------------------------------- interfaz
@dataclass
class History:
    """Lo que el modelo puede ver al ajustarse: fuentes cortadas en `as_of` = gate(D)."""

    sources: Sources
    as_of: pd.Timestamp
    target_day: date
    allow_observed_weather: bool = False
    max_days: int | None = None
    _cache: dict[str, Any] = field(default_factory=dict, repr=False)

    def observed_days(self) -> list[date]:
        """Días locales con demanda observada a `as_of` (todos ≤ D−2 por D10)."""
        t = self.sources.target
        if t is None or not len(t):
            return []
        days = sorted(set(t["ts_utc"].dt.tz_convert(TZ_LOCAL).dt.date))
        if self.max_days is not None:
            days = days[-self.max_days:]
        return days

    def training_set(self) -> tuple[FeatureMatrix, np.ndarray]:
        """(features, y) de todos los días observados, construidos con lo sabido a `as_of`."""
        if "train" not in self._cache:
            days = self.observed_days()
            if not days:
                raise DataNotReady("no hay historia observada para ajustar el modelo")
            fm = build_features(days, self.sources, as_of=self.as_of,
                                allow_observed_weather=self.allow_observed_weather)
            y = (fm.X[["ts_utc"]]
                 .merge(self.sources.target[["ts_utc", "y"]], on="ts_utc", how="left")["y"]
                 .to_numpy())
            self._cache["train"] = (fm, y)
        return self._cache["train"]


class Model:
    """Interfaz común. `predict` devuelve un arreglo con una predicción por fila de features."""

    name = "base"
    requires_fit = False
    needs_weather = False

    def fit(self, history: History) -> None:  # noqa: B027 (por defecto no ajusta)
        """Ajusta con la historia disponible en la compuerta."""

    def predict(self, day: date, features: FeatureMatrix) -> np.ndarray:
        raise NotImplementedError

    def update(self, day: date, observed: pd.DataFrame) -> None:  # noqa: B027
        """Recibe el día `day` recién observado (modelos en línea)."""

    def params(self) -> dict[str, Any]:
        return {}


# --------------------------------------------------------------------------- calendario
def _needs_refit(refit: str | int, day: date, last_fit: date | None) -> bool:
    if last_fit is None:
        return True
    if refit == "never":
        return False
    if refit == "daily":
        return True
    if refit == "weekly":
        return (day - last_fit).days >= 7
    if refit == "monthly":
        return (day.year, day.month) != (last_fit.year, last_fit.month)
    if isinstance(refit, int):
        return (day - last_fit).days >= refit
    raise ValueError(f"refit desconocido: {refit!r}")


def daterange(start: date, end: date) -> list[date]:
    return [start + timedelta(days=k) for k in range((end - start).days + 1)]


# --------------------------------------------------------------------------- salida
def canonical_csv(pred: pd.DataFrame) -> bytes:
    """CSV canónico de las predicciones: orden, columnas y formato fijos."""
    df = pred[CANONICAL_COLUMNS].sort_values(["ts_utc", "model"]).reset_index(drop=True)
    out = pd.DataFrame({
        "ts_utc": pd.DatetimeIndex(df["ts_utc"]).tz_convert("UTC").strftime("%Y-%m-%dT%H:%MZ"),
        "date_local": [str(d) for d in df["date_local"]],
        "hour_index": df["hour_index"].astype(int),
        "model": df["model"].astype(str),
        "yhat": [("" if not np.isfinite(v) else f"{v:.6f}") for v in df["yhat"].astype(float)],
    })
    return out.to_csv(index=False, lineterminator="\n").encode("utf-8")


def predictions_sha256(pred: pd.DataFrame) -> str:
    return hashlib.sha256(canonical_csv(pred)).hexdigest()


@dataclass
class BacktestResult:
    predictions: pd.DataFrame
    sha256: str
    path: Path | None = None


def save_predictions(pred: pd.DataFrame, path: Path, meta: dict[str, Any]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    pred.to_parquet(path, index=False)
    sha = predictions_sha256(pred)
    info = {**meta, "sha256_csv_canonico": sha, "filas": int(len(pred))}
    path.with_suffix(".json").write_text(json.dumps(info, indent=2, ensure_ascii=False,
                                                    default=str), encoding="utf-8")
    return sha


# --------------------------------------------------------------------------- bucle
def run_backtest(model: Model, sources: Sources, start: date, end: date, *,
                 refit: str | int = "monthly", train_weather: str = "singleruns",
                 max_train_days: int | None = None,
                 out_path: Path | None = None) -> BacktestResult:
    """Walk-forward día a día (ver el docstring del módulo)."""
    if train_weather not in ("singleruns", "era5"):
        raise ValueError("train_weather debe ser 'singleruns' o 'era5'")
    days = daterange(start, end)
    for d in days:  # guardas antes de hacer nada
        check_target_day(d)
    rows = []
    last_fit: date | None = None
    for i, D in enumerate(days):
        g = gate(D)
        cut = sources.cut(g)
        if i > 0:
            newly = D - timedelta(days=2)
            obs = cut.target[cut.target["ts_utc"].dt.tz_convert(TZ_LOCAL).dt.date == newly]
            model.update(newly, obs)
        if model.requires_fit and _needs_refit(refit, D, last_fit):
            model.fit(History(cut, g, D, allow_observed_weather=train_weather == "era5",
                              max_days=max_train_days))
            last_fit = D
        fm = build_features([D], cut, as_of=g)
        yhat = np.asarray(model.predict(D, fm), dtype=float)
        if yhat.shape != (len(fm.X),):
            raise ValueError(f"{model.name}: {yhat.shape} predicciones para {len(fm.X)} horas")
        rows.append(pd.DataFrame({
            "ts_utc": fm.X["ts_utc"].to_numpy(),
            "date_local": D,
            "hour_local": fm.X["hour_local"].to_numpy(),
            "hour_index": fm.X["hour_index"].to_numpy(),
            "model": model.name,
            "yhat": yhat,
            "gate_utc": g,
            "max_avail_utc": fm.avail.max(axis=1).to_numpy(),
            "weather_run_utc": fm.meta["weather_run_utc"].to_numpy(),
            "weather_source": fm.meta["weather_source"].to_numpy(),
            "fit_day": last_fit,
        }))
    pred = pd.concat(rows, ignore_index=True)
    pred["ts_utc"] = pd.DatetimeIndex(pred["ts_utc"]).tz_convert("UTC")
    meta = {"modelo": model.name, "parametros": model.params(), "inicio": start, "fin": end,
            "refit": refit, "clima_entrenamiento": train_weather}
    if out_path is not None:
        sha = save_predictions(pred, out_path, meta)
    else:
        sha = predictions_sha256(pred)
    return BacktestResult(pred, sha, out_path)


# --------------------------------------------------------------------------- CLI
def model_registry() -> dict[str, Callable[[], Model]]:
    from energia.models import baselines

    return baselines.REGISTRY


def check_data(sources: Sources, model: Model, start: date, end: date) -> None:
    """Falla con un mensaje claro si los datos no cubren el backtest pedido."""
    t = sources.target
    if t is None or not len(t):
        raise DataNotReady("la serie objetivo está vacía")
    ld = t["ts_utc"].dt.tz_convert(TZ_LOCAL).dt.date
    first, last = ld.min(), ld.max()
    need_first = start - timedelta(days=MIN_HISTORY_DAYS)
    need_last = end - timedelta(days=2)
    problems = []
    if first > need_first:
        problems.append(f"la demanda empieza el {first}; hace falta desde el {need_first}")
    if last < need_last:
        problems.append(f"la demanda termina el {last}; hace falta hasta el {need_last}")
    if model.needs_weather:
        w = sources.weather
        if w is None or not len(w):
            problems.append("no hay Single Runs (data/interim/clima/singleruns_ecmwf_ifs.parquet)")
        else:
            runs = set(pd.DatetimeIndex(w["run_utc"]).tz_convert("UTC"))
            missing = [d for d in daterange(start, end)
                       if pd.Timestamp(d - timedelta(days=1)).tz_localize("UTC") not in runs]
            if missing:
                problems.append(f"faltan {len(missing)} corridas 00z de D−1 (primera: "
                                f"{missing[0]})")
    if problems:
        raise DataNotReady("datos insuficientes para el backtest:\n  - " + "\n  - ".join(problems))


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    reg = model_registry()
    ap = argparse.ArgumentParser(prog="energia.backtest")
    ap.add_argument("--model", required=True, choices=sorted(reg))
    ap.add_argument("--start", type=date.fromisoformat, required=True)
    ap.add_argument("--end", type=date.fromisoformat, required=True)
    ap.add_argument("--refit", default="monthly",
                    help="never | daily | weekly | monthly | N (días)")
    ap.add_argument("--target", default="gen_bruta")
    ap.add_argument("--train-weather", default="singleruns", choices=("singleruns", "era5"))
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args(argv)
    refit: str | int = int(args.refit) if args.refit.isdigit() else args.refit

    from energia.data.target import TargetUnavailable, load_target
    from energia.data.weather import load_era5, load_singleruns
    from energia.split import FinalTestLocked

    model = reg[args.model]()
    try:
        for d in daterange(args.start, args.end):
            check_target_day(d)
        target = load_target(args.target)
        sources = Sources(target=target, weather=load_singleruns(),
                          weather_train=load_era5() if args.train_weather == "era5" else None)
        check_data(sources, model, args.start, args.end)
    except (TargetUnavailable, DataNotReady, FinalTestLocked) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        print(f"(límite de desarrollo vigente: {dev_limit()})", file=sys.stderr)
        return 2
    out = args.out or PREDICTIONS_DIR / f"{model.name}_{args.start}_{args.end}.parquet"
    res = run_backtest(model, sources, args.start, args.end, refit=refit,
                       train_weather=args.train_weather, out_path=out)
    print(f"{len(res.predictions)} predicciones -> {res.path}")
    print(f"sha256 (CSV canónico): {res.sha256}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
