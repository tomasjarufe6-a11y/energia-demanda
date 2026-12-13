"""Conjunto de fuentes del backtest y su corte por `disponible_desde`."""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import pandas as pd

from energia.data.weather import validate_forecast_weather, validate_observed_weather


@dataclass(frozen=True)
class Sources:
    """Todo lo que un modelo puede ver.

    - `target`: serie objetivo (`ts_utc, y, disponible_desde`).
    - `weather`: Single Runs (pronóstico archivado); el único clima del día objetivo.
    - `weather_train`: clima observado (ERA5), opcional, solo para filas de historia.
    - `points`: `clima_puntos.csv` (punto, macrozona, peso_poblacion).
    """

    target: pd.DataFrame
    weather: pd.DataFrame | None = None
    weather_train: pd.DataFrame | None = None
    points: pd.DataFrame | None = None
    _validated: bool = field(default=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._validated:
            return
        if self.weather is not None:
            object.__setattr__(self, "weather", validate_forecast_weather(self.weather))
        if self.weather_train is not None:
            object.__setattr__(self, "weather_train",
                               validate_observed_weather(self.weather_train))
        object.__setattr__(self, "_validated", True)

    def cut(self, as_of: pd.Timestamp) -> Sources:
        """Copia sin ninguna fila con `disponible_desde` > `as_of`."""
        as_of = pd.Timestamp(as_of)

        def _cut(df: pd.DataFrame | None) -> pd.DataFrame | None:
            if df is None:
                return None
            return df[df["disponible_desde"] <= as_of].reset_index(drop=True)

        return replace(self, target=_cut(self.target), weather=_cut(self.weather),
                       weather_train=_cut(self.weather_train), _validated=True)

    def max_available(self) -> pd.Timestamp | None:
        """Mayor `disponible_desde` presente (para comprobar cortes)."""
        vals = [df["disponible_desde"].max() for df in
                (self.target, self.weather, self.weather_train) if df is not None and len(df)]
        return max(vals) if vals else None
