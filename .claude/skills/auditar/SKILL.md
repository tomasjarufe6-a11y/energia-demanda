---
name: auditar
description: Auditoría independiente de fuga de datos de un resultado antes de aceptarlo. Úsala siempre que aparezca una métrica nueva o un resultado bueno.
argument-hint: [resultado o módulo]
context: fork
agent: auditor-leakage
---
Audita $ARGUMENTS. Lista de verificación:
1. `disponible_desde` ≤ compuerta (08:00 de D−1, America/Santiago); corre `uv run pytest tests/test_gate.py`.
2. Mutante de fuga con control de poder: alterar datos posteriores a la compuerta no cambia el
   pronóstico; alterar un dato justo antes sí.
3. Clima: corrida archivada publicada antes de la compuerta, no observación.
4. Datos provisorios en su versión vigente a la hora de la compuerta.
5. Particiones: ajuste < validación (2023–2024) < prueba (2025–2026); `dev_limit()` respetado.
6. Pesos de agregación, Kalman, ACI: actualizados solo con datos ya llegados.
7. Hora local ↔ UTC y días de cambio de hora.
8. Reproducción independiente de la cifra principal.
Devuelve hallazgos con archivo:línea y una prueba concreta para confirmar cada uno.
