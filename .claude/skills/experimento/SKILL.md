---
name: experimento
description: Crea una ficha de experimento en docs/experimentos/ ANTES de correr cualquier experimento (hipótesis, métrica, criterio, redacciones). Úsala siempre que se vaya a probar una variable, modelo o estrategia nueva, y otra vez al terminar.
argument-hint: [nombre]
---
1. Busca el mayor `NNN` en `docs/experimentos/` y crea `NNN+1-$ARGUMENTS.md` desde `_plantilla.md`.
2. Antes de ejecutar nada: hipótesis, qué espero, datos y período (nunca la prueba final),
   métrica principal, comparación, criterio de éxito numérico, potencia/MDE, redacción de TODOS
   los desenlaces y decisión en cada caso. Fecha y hora.
3. Revisión del diseño por `revisor-estadistico`; corregir; commit y **push** antes del código.
4. Al terminar: Resultado (con IC), Decisión, artefactos. No cambiar hipótesis ni criterio
   después de ver los números; si cambian, es otro experimento.
5. Auditoría (`auditor-leakage`) y revisión del resultado (`revisor-estadistico`).
