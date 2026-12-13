---
name: evaluar
description: Corre el protocolo estándar de evaluación (B.8 del plan) sobre uno o más modelos y entrega siempre la misma tabla con IC.
argument-hint: [modelos]
---
1. Ejecuta `uv run python -m energia.evaluation.run --models $ARGUMENTS` (validación 2023–2024
   por defecto; nunca la prueba final sin `/prueba-final`).
2. Tabla estándar: MAPE (fórmula oficial), MAE MWh/h, RMSE, sesgo, métricas de la norma (÷ demanda
   máxima), skill vs. ingenuo y vs. oficial con IC 95 % por bootstrap de bloques (semana; mes como
   robustez) y Diebold-Mariano con pérdida diaria.
3. Desgloses: hora, bloque, tipo de día, mes, control de punta, días de choque térmico.
4. Si un modelo independiente supera al oficial por > 20 % de MAE: detente y corre `/auditar`.
