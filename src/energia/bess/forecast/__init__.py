"""Pronosticadores de precios del Proyecto C (PLAN.md C.4: S4, S4g y S5).

- `features`: tabla de variables con `disponible_desde` por celda y compuerta 08:00 de D−1.
- `lear`: LEAR-asinh con ensamble de ventanas.
- `gbm`: LightGBM con la hora como variable.
- `dfl`: gemelas S4g (MSE) y S5 (MSE + λ·SPO+).
- `synthetic`: datos sintéticos para las pruebas.

Todos cumplen `energia.bess.contracts.PriceForecaster` (pronostican D y D+1 en la compuerta).
"""
