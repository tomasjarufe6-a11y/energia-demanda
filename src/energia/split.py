"""Particiones temporales y guarda central de la prueba final (PLAN B.8).

- Ajuste inicial: hasta 2022-12-31.
- Validación walk-forward: 2023-01-01 a 2024-12-31.
- Prueba final intocable: 2025-01-01 a 2026-12-31 (días locales).

Toda carga y predicción de desarrollo pasa por `dev_limit()`. Solo el comando de prueba final
la abre, con la variable `ENERGIA_FINAL_TEST` igual a la frase de confirmación.
"""

from __future__ import annotations

import os
from datetime import date

FIT_END = date(2022, 12, 31)
VAL_START = date(2023, 1, 1)
VAL_END = date(2024, 12, 31)
TEST_START = date(2025, 1, 1)
TEST_END = date(2026, 12, 31)

FINAL_TEST_PHRASE = "MIRO LA PRUEBA FINAL UNA SOLA VEZ"


class FinalTestLocked(RuntimeError):
    """Se intentó usar datos de la prueba final sin el protocolo."""


def final_test_open() -> bool:
    return os.environ.get("ENERGIA_FINAL_TEST") == FINAL_TEST_PHRASE


def dev_limit() -> date:
    """Último día local que el desarrollo puede usar como objetivo de evaluación."""
    return TEST_END if final_test_open() else VAL_END


def check_target_day(d: date) -> None:
    """Falla si `d` es un día objetivo de la prueba final y la vía está cerrada."""
    if d > dev_limit():
        raise FinalTestLocked(f"{d} está en la prueba final (vía cerrada)")
