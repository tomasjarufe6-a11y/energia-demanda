---
name: prueba-final
description: Compuerta para evaluar un modelo declarado en la prueba final (2025–2026). Una sola mirada por versión.
disable-model-invocation: true
argument-hint: [modelo]
---
Tomás autorizó (2026-12-13) correrla sin consultarlo si `auditor-leakage` y `revisor-estadistico`
aprueban el modelo declarado (nombre + commit). Antes de evaluar $ARGUMENTS:
1. Ficha cerrada con hipótesis, criterios B.10 congelados y redacciones de todos los desenlaces.
2. Auditoría previa aprobada, sin hallazgos abiertos; ensayo general hecho.
3. Fase A: predicciones con código congelado, solo controles estructurales; manifiesto con SHA; push.
4. Fase B: preflight (SHA, árbol limpio, HEAD = remoto) → registrar la mirada en
   `reports/miradas.json` → commit + push (si falla, deshacer; no se leyó nada) → evaluar una vez
   → informe antes que JSON.
5. Auditoría posterior. No ajustar nada después de ver el resultado; si hay incumplimiento,
   corrida correctiva pre-declarada y sin reclamo.
