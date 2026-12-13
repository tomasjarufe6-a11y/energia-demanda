"""Particiones temporales y guarda central de la prueba final.

Esquema A de `docs/investigacion/SINTESIS.md` (fijado el 2026-12-13, antes de descargar demanda):

| Tramo                | Días locales              | Uso                                              |
|----------------------|---------------------------|--------------------------------------------------|
| Ajuste               | 2018-01-01 → 2024-03-13   | Entrenar y prototipar ("clima perfecto")         |
| Validación-selección | 2024-03-14 → 2025-03-31   | Walk-forward con clima Single Runs; se elige todo |
| Ensayo general       | 2025-04-01 → 2025-09-30   | Una mirada por candidato (pseudo-prueba)         |
| Embargo              | 2025-10-01 → 2025-11-30   | Quiebre de definición (SAE): no se puntúa         |
| Prueba final         | 2025-12-01 → 2026-11-30   | Intocable; una mirada por versión                |

Toda carga y predicción de desarrollo pasa por `dev_limit()`. El ensayo general se abre con
`ENERGIA_REHEARSAL` y la prueba final con `ENERGIA_FINAL_TEST`, cada una con su frase.
El embargo puede recorrerse para asentar estados en línea, pero nunca se puntúa.
"""

from __future__ import annotations

import os
from datetime import date

FIT_START = date(2018, 1, 1)
FIT_END = date(2024, 3, 13)
VAL_START = date(2024, 3, 14)
VAL_END = date(2025, 3, 31)
REHEARSAL_START = date(2025, 4, 1)
REHEARSAL_END = date(2025, 9, 30)
EMBARGO_START = date(2025, 10, 1)
EMBARGO_END = date(2025, 11, 30)
TEST_START = date(2025, 12, 1)
TEST_END = date(2026, 11, 30)

FINAL_TEST_PHRASE = "MIRO LA PRUEBA FINAL UNA SOLA VEZ"
REHEARSAL_PHRASE = "ENSAYO GENERAL UNA MIRADA"


class FinalTestLocked(RuntimeError):
    """Se intentó usar datos protegidos sin el protocolo."""


def final_test_open() -> bool:
    return os.environ.get("ENERGIA_FINAL_TEST") == FINAL_TEST_PHRASE


def rehearsal_open() -> bool:
    return os.environ.get("ENERGIA_REHEARSAL") == REHEARSAL_PHRASE or final_test_open()


def dev_limit() -> date:
    """Último día local que el desarrollo puede usar como objetivo de evaluación."""
    if final_test_open():
        return TEST_END
    if rehearsal_open():
        return REHEARSAL_END
    return VAL_END


def segment(d: date) -> str:
    """Tramo al que pertenece el día local `d`."""
    if d < FIT_START:
        return "pre"
    if d <= FIT_END:
        return "fit"
    if d <= VAL_END:
        return "validation"
    if d <= REHEARSAL_END:
        return "rehearsal"
    if d <= EMBARGO_END:
        return "embargo"
    if d <= TEST_END:
        return "test"
    return "live"


def check_target_day(d: date) -> None:
    """Falla si `d` es un día objetivo protegido y su vía está cerrada."""
    seg = segment(d)
    if seg == "embargo":
        raise FinalTestLocked(f"{d} está en el embargo: no se puntúa")
    if d > dev_limit() and seg != "live":
        raise FinalTestLocked(f"{d} está en el tramo '{seg}' (vía cerrada)")
