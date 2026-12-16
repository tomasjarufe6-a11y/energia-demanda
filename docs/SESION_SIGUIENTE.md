# Próxima sesión — empezar aquí

Escrito el 2026-12-15, al cerrar. Abrir Claude Code **dentro de `D:\MPRED\energia-demanda`**: si se abre en
`D:\MPRED`, los agentes de `.claude/agents/` no cargan. Leer después `docs/BITACORA.md` (estado actual) y
`PLAN.md` (fuente de verdad, v4.1; el Proyecto C está al final).

## Dónde quedó todo

**Proyecto C (baterías): construido y probado con datos sintéticos; faltan los datos reales y correr.**
- Código en `src/energia/bess/`:
  - optimizador, estrategias, backtest y evaluación;
  - pronosticadores (`forecast/`): LEAR, LightGBM y las gemelas S4g/S5 con SPO+;
  - `confirm.py` (corrida confirmatoria), `live.py` y el exportador.
- Tests: ~300, más CI en verde.
- Ficha pre-registrada `docs/experimentos/C01-cadena-confirmatoria-baterias.md`, con revisión y dos adendas. **Antes de abrir la prueba, completar sus "Anotaciones previas".**
- **Vivo ENCENDIDO** en GitHub Actions:
  - `bess-plan` sella a diario a las 06:07 y 07:37 (hora de Chile); primer sello que cuenta: 2026-12-17;
  - `bess-settle` liquida a diario;
  - el almacén de datos está en el repo privado `energia-datos`;
  - para apagarlo: variable `BESS_LIVE_ENABLED=false`.
- Web en `web/` (Astro), rediseñada con taste-skill; **no publicada**: `pages.yml` es solo manual. Muestra datos sintéticos rotulados y "pendiente de auditoría".
- C7 (chat en lenguaje natural): hecho, sin desplegar. Las reglas aciertan el 75 % en el set ciego. Falta la cuenta de Cloudflare y la clave de API de Tomás (`workers/c7-proxy/README.md`).

**Datos de CMg (8 barras de 220 kV, horario):**
- 2018-01 → 2024-07-14: `data/interim/bess/cmg_def/AAAA-MM.parquet` (79 meses, completo). Viene de los archivos mensuales "Costo Marginal Definitivo" del CEN (`energia.ingest.cmg_def`; idéntico a la API v2).
- 2024-07-15 → 2026-12-06: exportación web en `data/raw/coordinador/cmg_web/cmg_2024|2025|2026.xlsx`.
- **Falta:** correr `make bess-data` para unir todo en `data/interim/bess/cmg_hourly.parquet` (con `cmg_def` integrado en `build_history`; el agente quedó a medio camino: revisar que `build_history` lea `cmg_def`) y `make bess-data-report`.
- Recordatorio (C.5.7): **de 2025 en adelante, solo integridad**; nada de promedios, spreads ni techo antes de abrir la prueba.

**Proyecto B (demanda):** B2–B5 hechos. No se reproduce el MAPE oficial: el CEN evalúa una emisión del pronóstico que no está en la API. Tomás descartó por ahora la carta al CEN. La propuesta es compararse contra el pronóstico v4 con la suma de retiros como serie real, declarada como aproximación; falta su ficha.

## Descargas (todas reanudables)
- `make descargas-estado` / `make descargas-parar` / `make descargas-seguir` (`scripts/descargas.ps1`).
- La única etapa pendiente es la **demanda v2** (Proyecto B): ~1.705 de ~3.270 días.
- El CMg ya no se baja por v2.

## Siguientes pasos, en orden
1. `make bess-data` → revisar que `cmg_hourly.parquet` cubra 2018-01 → 2026-12 sin huecos grandes; `make bess-data-report`; commit.
2. **TimesFM:** la evaluación quedó interrumpida. Hay un adaptador sin revisar en `src/energia/bess/forecast/timesfm_adapter.py` (su test se salta si no está instalado). Antes de correr la selección, decidir y **escribir en la ficha C01** si TimesFM entra como candidato de S4. La evidencia (informes bess/05 y 06) dice que los modelos fundacionales empatan y no ganan.
3. **Selección en la validación que decide (2024-03-15 → 2024-12-31):**
   - k de S3, S4 entre {LEAR, LightGBM, promedio} × {ganchos sí/no}, y λ y early stopping de S4g/S5;
   - Politis-White y potencia;
   - completar las "Anotaciones previas" de C01, más la lista de exclusiones EAF/ENS con criterio ciego a precios;
   - commit.
4. Congelar el SHA, auditar fugas (`auditor-leakage`, fable) y revisar (`revisor-estadistico`, fable).
5. Abrir la prueba final de C (2025) y la réplica (2026-01 → 2026-11) **una sola vez**: `BESS_FINAL_TEST="MIRO LA PRUEBA FINAL DE BATERIAS UNA SOLA VEZ" uv run python -m energia.bess.confirm run`. Después, la auditoría posterior y la ficha cerrada.
6. Exportar la web con cifras reales auditadas (`python -m energia.bess.export --audit-report …`), revisar el HTML con el auditor y publicar (`pages.yml`, manual).
7. Revisar cada mañana que el sello del vivo haya salido: `predictions/bess/AAAA-MM-DD.json`, sin `tardio`.
8. B: ficha con la serie de retiros contra el v4.
9. Verificación final (sección 8 de `D:\MPRED\SESION_ENERGIA.md`) con varios revisores en paralelo.

## Avisos
- `git push` con la cuenta activa de `gh` (barberiatst) falla: usar el token de tomasjarufe6-a11y (ver la memoria `git-push-cuenta`).
- Nunca poner a Claude como coautor en los commits.
- La extracción automática por el motor de Qlik la bloquea el modo automático. La web del CEN se baja con clics en Chrome (Tomás guarda los archivos).
