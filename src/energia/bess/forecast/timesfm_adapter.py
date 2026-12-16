"""TimesFM 2.5 (200M, Apache-2.0) zero-shot como `PriceForecaster` (informe bess/10).

Uso exploratorio: **no** es candidato de S4 salvo que el PLAN lo diga antes de correr la
selección (ver `docs/investigacion/bess/10-timesfm.md`). El repo no depende de TimesFM: la
importación es perezosa y solo ocurre al pronosticar con el modelo real.

Cómo pronostica en la compuerta de D (08:00 de D−1, CMg conocido hasta el final de D−2):
- contexto: las últimas `context_hours` horas de la serie horaria local hasta el final de D−2
  (huecos rellenados por interpolación lineal dentro de la ventana);
- horizonte: todas las horas de D−1, D y D+1 (71–73 h según los cambios de hora); se
  descartan las de D−1 y se devuelve `day_index(d, 2)`;
- `fit` no entrena nada (zero-shot): solo registra `until` para la guarda de compuerta.

Pesos: `google/timesfm-2.5-200m-pytorch` (Apache-2.0, 925 MB). **No** usar TimesFM 3.0:
sus pesos son "non-commercial, non-production use".

Instalación (en un entorno aparte): `uv pip install "timesfm[torch]==3.0.2"` con torch CPU.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any, Protocol

import numpy as np
import pandas as pd

from energia.bess.contracts import day_index
from energia.bess.forecast.features import _as_local, check_predict_gate, truncate_history

CHECKPOINT = "google/timesfm-2.5-200m-pytorch"
PATCH = 32
MAX_HORIZON = 128  # una sola parcela de salida: cubre las 71–73 h que hacen falta


class _Model(Protocol):
    def forecast(self, horizon: int, inputs: list[np.ndarray]) -> tuple[Any, Any]: ...


def load_timesfm(context_hours: int, checkpoint: str = CHECKPOINT) -> _Model:
    """Carga y compila TimesFM 2.5 en torch (CPU si no hay GPU). Importa `timesfm` aquí."""
    try:
        import timesfm  # noqa: PLC0415 (importación perezosa a propósito)
    except ImportError as e:  # pragma: no cover - depende del entorno
        raise ImportError(
            "TimesFM no está instalado; ver el docstring de energia.bess.forecast.timesfm_adapter"
        ) from e
    ctx = -(-context_hours // PATCH) * PATCH
    model = timesfm.TimesFM_2p5_200M_torch.from_pretrained(checkpoint, torch_compile=False)
    model.compile(
        timesfm.ForecastConfig(
            max_context=ctx,
            max_horizon=MAX_HORIZON,
            normalize_inputs=True,
            use_continuous_quantile_head=True,
            force_flip_invariance=True,
            infer_is_positive=True,
            fix_quantile_crossing=True,
        )
    )
    return model


class TimesFMForecaster:
    """TimesFM 2.5 zero-shot, univariado, para una barra (cumple `contracts.PriceForecaster`).

    `model` permite inyectar un objeto con `forecast(horizon, inputs)` (tests sin TimesFM).
    """

    name = "timesfm"

    def __init__(
        self,
        context_hours: int = 2048,
        *,
        checkpoint: str = CHECKPOINT,
        model: _Model | None = None,
        name: str = "timesfm",
    ) -> None:
        if context_hours < 7 * 24:
            raise ValueError("context_hours debe cubrir al menos una semana")
        self.context_hours = int(context_hours)
        self.checkpoint = checkpoint
        self.name = name
        self._model = model
        self.fitted_until: datetime | None = None

    def __repr__(self) -> str:
        return (
            f"TimesFMForecaster(context_hours={self.context_hours}, "
            f"checkpoint={self.checkpoint!r})"
        )

    @property
    def model(self) -> _Model:
        if self._model is None:
            self._model = load_timesfm(self.context_hours, self.checkpoint)
        return self._model

    def fit(self, history: pd.Series, until: datetime) -> None:
        """Zero-shot: no entrena. Solo fija la compuerta máxima que podrá pronosticar."""
        self.fitted_until = until

    def context(self, d: date, history: pd.Series) -> np.ndarray:
        """Contexto en la compuerta de `d`: horas locales hasta el final de D−2, sin huecos."""
        last = d - timedelta(days=2)
        h = truncate_history(history, last)
        first = last - timedelta(days=-(-self.context_hours // 23) + 1)
        idx = day_index(first, (last - first).days + 1)[-self.context_hours :]
        x = _as_local(h).reindex(idx)
        if x.notna().sum() < 7 * 24:
            raise ValueError(f"historia insuficiente en la compuerta de {d}")
        x = x.interpolate(limit_direction="both")
        return x.to_numpy(float)

    def predict(self, d: date, history: pd.Series) -> pd.Series:
        check_predict_gate(d, self.fitted_until)
        ctx = self.context(d, history)
        out_idx = day_index(d, 2)
        skip = len(day_index(d - timedelta(days=1)))
        horizon = skip + len(out_idx)
        point, _ = self.model.forecast(horizon=horizon, inputs=[ctx])
        vals = np.asarray(point, dtype=float)[0, skip:horizon]
        if vals.shape != (len(out_idx),) or not np.all(np.isfinite(vals)):
            raise ValueError(f"{self.name}: pronóstico inválido para {d}")
        return pd.Series(np.clip(vals, 0.0, None), index=out_idx, name="price_forecast")
