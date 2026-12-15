"""Particiones del Proyecto C, fijadas el 2026-12-15 antes de descargar o mirar precios.

- Ajuste: 2018-01-01 → 2022-12-31 (entrenar pronósticos y fijar la regla simple).
- Validación: 2023-01-01 → 2024-12-31 (elegir todo; incluye el cambio a CMg cada 15 min
  del 2024-07-15, que llega agregado a horario).
- Prueba final: 2025-01-01 → 2025-12-31 (intocable; una mirada por versión, con `/prueba-final`).
- Vivo: desde 2026-01-01 (lo que no es prueba final se evalúa una vez, con su ficha).

Independiente de `energia.split` (Proyecto B). Nota: S4 usa pronósticos de demanda del
Proyecto B en 2025; generarlos no mira resultados de demanda, y C nunca usa demanda real de
2025 como variable, así que la prueba final de B no se toca.
"""

from __future__ import annotations

import os
from datetime import date

FIT_START = date(2018, 1, 1)
FIT_END = date(2022, 12, 31)
VAL_START = date(2023, 1, 1)
VAL_END = date(2024, 12, 31)
TEST_START = date(2025, 1, 1)
TEST_END = date(2025, 12, 31)

FINAL_TEST_PHRASE = "MIRO LA PRUEBA FINAL DE BATERIAS UNA SOLA VEZ"


class FinalTestLocked(RuntimeError):
    """Se intentó puntuar un día protegido sin el protocolo."""


def final_test_open() -> bool:
    return os.environ.get("BESS_FINAL_TEST") == FINAL_TEST_PHRASE


def dev_limit() -> date:
    """Último día que el desarrollo puede puntuar."""
    return TEST_END if final_test_open() else VAL_END


def segment(d: date) -> str:
    if d < FIT_START:
        return "pre"
    if d <= FIT_END:
        return "fit"
    if d <= VAL_END:
        return "validation"
    if d <= TEST_END:
        return "test"
    return "live"


def check_scored_day(d: date) -> None:
    """Falla si se intenta puntuar (liquidar contra precios reales) un día de la prueba final."""
    if segment(d) == "test" and not final_test_open():
        raise FinalTestLocked(f"{d} está en la prueba final de baterías (vía cerrada)")
