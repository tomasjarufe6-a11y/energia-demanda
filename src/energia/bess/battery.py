"""Parámetros físicos de una batería tomadora de precios (PLAN.md, C.3; informe 03).

Convenciones:
- La energía es la **útil**: `energy_mwh = power_mw × duration_h` y el SoC se mueve entre
  `soc_min_frac` y `soc_max_frac` de esa energía.
- La eficiencia de ida y vuelta es AC-AC en el punto de conexión y se reparte por igual:
  η_c = η_d = √rte.
- El desgaste `wear_usd_per_mwh` se cobra por MWh **descargado** (no por ciclo).
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Battery:
    """Batería de `power_mw` MW y `duration_h` horas a potencia nominal."""

    power_mw: float
    duration_h: float
    rte: float
    wear_usd_per_mwh: float
    soc_min_frac: float = 0.0
    soc_max_frac: float = 1.0

    def __post_init__(self) -> None:
        checks = {
            "power_mw > 0": self.power_mw > 0,
            "duration_h > 0": self.duration_h > 0,
            "0 < rte <= 1": 0 < self.rte <= 1,
            "wear_usd_per_mwh >= 0": self.wear_usd_per_mwh >= 0,
            "0 <= soc_min_frac < soc_max_frac <= 1": (
                0 <= self.soc_min_frac < self.soc_max_frac <= 1
            ),
        }
        values = (
            self.power_mw,
            self.duration_h,
            self.rte,
            self.wear_usd_per_mwh,
            self.soc_min_frac,
            self.soc_max_frac,
        )
        if not all(math.isfinite(v) for v in values):
            raise ValueError(f"Parámetros no finitos: {self}")
        failed = [name for name, ok in checks.items() if not ok]
        if failed:
            raise ValueError(f"Parámetros de batería fuera de rango ({', '.join(failed)}): {self}")

    @property
    def energy_mwh(self) -> float:
        """Energía útil nominal (MWh)."""
        return self.power_mw * self.duration_h

    @property
    def eta_charge(self) -> float:
        return math.sqrt(self.rte)

    @property
    def eta_discharge(self) -> float:
        return math.sqrt(self.rte)

    @property
    def soc_min_mwh(self) -> float:
        return self.soc_min_frac * self.energy_mwh

    @property
    def soc_max_mwh(self) -> float:
        return self.soc_max_frac * self.energy_mwh

    def scaled(self, factor: float) -> Battery:
        """Misma batería con la potencia (y la energía) multiplicadas por `factor`."""
        return Battery(
            power_mw=self.power_mw * factor,
            duration_h=self.duration_h,
            rte=self.rte,
            wear_usd_per_mwh=self.wear_usd_per_mwh,
            soc_min_frac=self.soc_min_frac,
            soc_max_frac=self.soc_max_frac,
        )


#: Batería de referencia del Proyecto C: 9 MW / 36 MWh, 85 %, 10 USD/MWh (PLAN.md, C.3).
REFERENCE = Battery(power_mw=9.0, duration_h=4.0, rte=0.85, wear_usd_per_mwh=10.0)
