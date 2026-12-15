# Exportador de `/baterias/`

Escribe los JSON que lee la página (`web/public/data/bess/`) a partir de resultados del
backtest. El contrato es `web/src/lib/bess-contracts.ts` (manda sobre cualquier README).

```bash
uv run python -m energia.bess.export --synthetic                 # backtest sintético
uv run python -m energia.bess.export --synthetic --audit-report docs/auditoria/X.md
cd web && npm run build && npm test
```

Sin `--synthetic` falla: todavía no hay tubería con precios reales. La CLI borra y reescribe
solo lo suyo en la carpeta de salida (`index.json`, `days.json`, `cumulative.json`,
`questions.json`, `registry.json`, `grid/`, `prices/`).

## Piezas

| Módulo | Qué hace |
|---|---|
| `core.py` | `make_meta`, `check_days` (guarda de días protegidos), `day_matrix` (días × 24), redondeo |
| `grid.py` | `run_period` (= `runPeriod` de `bess-lp.ts`) y `compute_grid(s)` en paralelo |
| `files.py` | una función por archivo: `export_index`, `export_days`, `export_grid`, `export_prices`, `export_cumulative`, `export_questions`, `export_registry`; `write_bundle` |
| `__main__.py` | CLI y `synthetic_bundle` (2 barras × 2 años sintéticos; S3 como estrategia, S1b como regla, S0 como techo) |

## Reglas de publicación

1. **`meta.audited`** es `true` solo si se pasa `--audit-report` (o `audit_report=`) con la ruta
   de un archivo que existe; una ruta inexistente es un error. Sin ella, `false`.
2. **`meta.synthetic`** se propaga tal cual a todos los archivos (`write_bundle` exige la misma
   `meta` en todos).
3. **Titular y respuestas con frase** (`index.headline`, `questions[].answer`) solo con
   `audited: true` y `synthetic: false`; si no, la función falla en vez de publicarlos.
4. **Días protegidos:** cada función llama a `split.check_price_stats_day` por cada día que
   publica (días de la grilla, de los precios, del día en la vida, del acumulado y del
   registro). Con la vía de la prueba final cerrada, nada de 2025–2026 (salvo el vivo) sale.
5. **Nunca se publican CMg crudos completos** (ver la decisión de abajo).

## Decisión: qué precios salen y cuáles son derivados

La web usa precios horarios en dos lugares:

- **Un día en la vida** (`days.json`): el precio real y el pronóstico de los días que se
  muestran. Se publican **solo los días mostrados**: los saltos (típico, nublado si se conoce,
  mejor y peor) y los 5 días que más costaron (que la sección 4 abre en el día en la vida).
  Tope duro: `MAX_SHOWN_DAYS = 31`; `export_days` y `write_bundle` fallan si se excede.
- **El valor exacto del simulador** (`prices/{barra}_{período}.json`): el Worker de
  `bess-lp.ts` resuelve un LP por día de todo el período, así que necesita la serie completa.
  Por eso **`prices/` solo se escribe con datos sintéticos** (`export_prices` falla con
  `synthetic: false` y `write_bundle` rechaza cualquier `prices/` real). Con datos reales el
  simulador se queda con la **grilla precalculada** (su "≈"), que es un derivado: márgenes,
  techo y ciclos anualizados por MW, sin un solo precio horario. La web ya cae a la grilla
  cuando el archivo de precios no existe ("queda el aproximado de la grilla").

Todo lo demás es derivado y no reconstruye la serie: acumulados diarios por MW
(`cumulative.json`), gráficos chicos de las preguntas (promedios por hora, márgenes por
duración, barra y año) y el registro del vivo.

## La grilla y la convención del navegador

`grid.run_period` replica `runPeriod` de `web/src/lib/bess-lp.ts`: P = 1 MW, día a día, cada
día es un LP de 24 h resuelto con `optimizer.solve_numpy` que **empieza vacío y termina libre**
(`soc_convention: "start-empty-end-free"`). El margen de la estrategia planifica con el
pronóstico del día y liquida con el real; el techo planifica y liquida con el real; los ciclos
salen del plan de la estrategia. Se anualiza a 365 días y se redondea a 0,1. La grilla se
calcula con los mismos precios redondeados (0,01 USD/MWh) que se publican, y los días de 23 o
25 h se llevan a 24 valores con la regla de `strategies.daily_profiles`.

`tests/bess/test_export.py::test_grid_matches_browser_lp` corre `bess-lp.ts` (YALPS) en Node y
comprueba 5 combinaciones contra Python. **Límite conocido:** si el pronóstico de un día tiene
precios empatados (p. ej. varias horas en 0), el LP tiene varios planes óptimos con el mismo
valor planificado; HiGHS y YALPS pueden elegir distinto y el margen liquidado con el real
difiere (el techo y los ciclos no). El test usa pronósticos sin empates por eso.

Ojo: la grilla (y el Worker) usa días independientes de 24 h; `days.json` y `cumulative.json`
vienen del backtest (horizonte 48/24 con el SoC encadenado y S0 como LP único del período), así
que sus cifras no son idénticas a las de la grilla. Ambas son correctas en su convención.
