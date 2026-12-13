# CLAUDE.md

1. Lee `PLAN.md` (Proyecto B, secciones 0–1, B.0–B.12, 2, 3 y 3.1): es la fuente de verdad. Este repo es el Proyecto B (demanda eléctrica del SEN).
2. Lee `docs/BITACORA.md` para saber en qué fase voy y `docs/investigacion/SINTESIS.md` para las decisiones de la investigación inicial.
3. Reglas (sección 1 del plan): **compuerta 08:00 de D−1 (America/Santiago)**; toda variable con `disponible_desde` y `tests/test_gate.py`; clima del backtest = corrida archivada publicada antes de la compuerta, nunca la observación; validación walk-forward; prueba final (2025–2026) mirada una sola vez y solo con `/prueba-final`; baselines primero; ficha en `docs/experimentos/` antes de cada experimento; significancia por bootstrap de bloques y Diebold-Mariano; datos crudos fuera del repo.
4. Código en inglés; documentación, bitácora e interfaz en español y en primera persona.
5. Todo paso es un comando del `Makefile` (`make help`). Dependencias con `uv` (`uv sync --locked`).
6. Si algo del plan resulta falso al verificarlo, corrige el plan y anótalo en la bitácora.
7. Ningún número llega a la web, la bitácora o LinkedIn sin pasar por `auditor-leakage`.
8. La clave del Coordinador vive solo en la variable de entorno `COORDINADOR_KEY` (y en el secret de GitHub). Nunca en el repo.
9. Nunca agregar `Co-Authored-By` ni atribuciones de Claude en commits o PRs.
10. Pie de páginas: "Hecho por Tomás Jarufe · tjarufe@usm.cl". Al cerrar la sesión: `/bitacora`.
