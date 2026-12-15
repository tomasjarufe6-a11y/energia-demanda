"""Particiones del Proyecto C, fijadas el 2026-12-15 antes de descargar o mirar precios.

Corregidas el mismo día por la revisión estadística (docs/investigacion/bess/REVISION.md, B2–B4):

- Ajuste: 2018-01-01 → 2022-12-31.
- Validación con clima perfecto: 2023-01-01 → 2024-03-14 (se reporta, no decide).
- Validación que decide: 2024-03-15 → 2024-12-31 (Single Runs y demanda de B fuera de muestra).
- Prueba final: 2025-01-01 → 2025-12-31 (confirmatoria; una mirada por versión).
- Réplica de régimen actual: 2026-01-01 → 2026-11-30 (igual de intocable; se abre en el mismo
  acto que la prueba, con la misma frase).
- Vivo: solo días con plan sellado por commit antes de la compuerta (desde LIVE_START).

`check_scored_day` protege liquidar estrategias; `check_price_stats_day` protege cualquier
estadística de precios (promedios, spreads, horas en cero, techo). Para días protegidos solo se
permiten chequeos de integridad, que no pasan por estas guardas.
"""

from __future__ import annotations

import os
from datetime import date

FIT_START = date(2018, 1, 1)
FIT_END = date(2022, 12, 31)
VAL_START = date(2023, 1, 1)
VAL_DECIDE_START = date(2024, 3, 15)
VAL_END = date(2024, 12, 31)
TEST_START = date(2025, 1, 1)
TEST_END = date(2025, 12, 31)
REPLICA_START = date(2026, 1, 1)
REPLICA_END = date(2026, 11, 30)
LIVE_START = date(2026, 12, 17)  # primer día que se puede sellar a tiempo (cron del 2026-12-16)

FINAL_TEST_PHRASE = "MIRO LA PRUEBA FINAL DE BATERIAS UNA SOLA VEZ"


class FinalTestLocked(RuntimeError):
    """Se intentó usar un día protegido sin el protocolo."""


def final_test_open() -> bool:
    return os.environ.get("BESS_FINAL_TEST") == FINAL_TEST_PHRASE


def dev_limit() -> date:
    """Último día (no vivo) que el desarrollo puede puntuar o resumir."""
    return REPLICA_END if final_test_open() else VAL_END


def segment(d: date) -> str:
    if d < FIT_START:
        return "pre"
    if d <= FIT_END:
        return "fit"
    if d < VAL_DECIDE_START:
        return "validation_perfect_weather"
    if d <= VAL_END:
        return "validation"
    if d <= TEST_END:
        return "test"
    if d <= REPLICA_END:
        return "replica"
    if d < LIVE_START:
        return "gap"
    return "live"


def _check(d: date, what: str) -> None:
    seg = segment(d)
    if seg == "live":
        return
    if d > dev_limit():
        raise FinalTestLocked(f"{d} está en el tramo '{seg}': {what} bloqueado (vía cerrada)")


def check_scored_day(d: date) -> None:
    """Falla si se intenta liquidar contra precios reales un día protegido."""
    _check(d, "liquidar")


def check_price_stats_day(d: date) -> None:
    """Falla si se intenta calcular estadísticas de precios de un día protegido."""
    _check(d, "estadísticas de precios")
