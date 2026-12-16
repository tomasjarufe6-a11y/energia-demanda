# Próxima sesión — empezar aquí

Escrito el 2026-12-15, al cerrar; pasos actualizados el 2026-12-16. Abrir Claude Code **dentro de `D:\MPRED\energia-demanda`**: si se abre en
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

## Siguientes pasos, en orden (actualizado 2026-12-16)
Hecho el 2026-12-16: datos unidos, adenda 3 (TimesFM fuera, sin ganchos), selección (`reports/bess/C01_congelado.json`),
exclusiones EAF, `check_mirada`, constancia HiGHS/YALPS y rezagos en línea de verdad. Ver la bitácora.

1. **Bloqueo (Tomás):** exportar del widget "Costo Marginal en Línea" del CEN (frecuencia horaria, 8 barras) los años
   2024, 2025 y 2026 a `data/raw/coordinador/cmg_online_web/`. Luego `make bess-online` (debe cubrir ≥ 99 % de
   2024-11-27 → 2026-11-30; si no, anotar en la ficha y usar la regla del ruido con `noise_sd` medido en 2024-12).
2. Completar las "Anotaciones previas" de C01 (11 líneas) con lo que imprimió `bess-prepare`
   (`reports/bess/prepare_log.txt`), más:
   - SHA del código: los dos, el de la selección (0e3c35c) y el de la apertura;
   - SHA de B: "ninguno (S4 sin ganchos, adenda 3)";
   - exclusiones: **las 41 fechas una por una** (la corrida las compara con el CSV; un rango falla) y la fuente;
   - rezagos: "en línea" (debe calzar con `--lags online`);
   - sha256 de `reports/bess/C01_congelado.json`;
   - la línea de SE/MDE debe contener "Plata pooled, Oro pooled".
   Actualizar `test_real_ficha_annotations_are_read_and_still_empty` (dejará de estar vacía). Commit.
3. Las revisiones pre-apertura ya se hicieron (2026-12-16): estadística "acepta con reservas" (adenda 4) y auditoría
   de fugas "no apto todavía" sin fuga (adenda 5, todo corregido salvo el CMg en línea). Antes de abrir, pedir una
   segunda pasada corta del auditor sobre el SHA final.
4. Registrar la mirada `bess-prueba` en `reports/miradas.json`, commit y push; luego `make bess-constancia` en ese
   HEAD (la constancia no se commitea antes de correr: su SHA debe ser HEAD).
5. Abrir una sola vez:
   `BESS_FINAL_TEST="MIRO LA PRUEBA FINAL DE BATERIAS UNA SOLA VEZ" uv run python scripts/bess_prices_dev.py --apertura`
   y luego `... uv run python -m energia.bess.confirm run --prices data/interim/bess/crucero_full.parquet --column cmg
   --lags online --online-prices data/interim/bess/crucero_online.parquet`. Después, auditoría posterior y ficha cerrada.
6. Exportar la web con cifras auditadas y publicar (`pages.yml`, manual).
7. Revisar cada mañana el sello del vivo (`predictions/bess/AAAA-MM-DD.json`, sin `tardio`). Primer sello que cuenta:
   2026-12-18.
8. B: ficha con la serie de retiros contra el v4.
9. Verificación final (sección 8 de `D:\MPRED\SESION_ENERGIA.md`).

## Avisos
- `git push` con la cuenta activa de `gh` (barberiatst) falla: usar el token de tomasjarufe6-a11y (ver la memoria `git-push-cuenta`).
- Nunca poner a Claude como coautor en los commits.
- La extracción automática por el motor de Qlik la bloquea el modo automático. La web del CEN se baja con clics en Chrome (Tomás guarda los archivos).
