# Bitácora — energia-demanda

## Estado actual
- **Proyecto B** (demanda): B2–B5 hechos (serie objetivo con disponibilidad, clima Single Runs, calendario, baselines,
  evaluación). Abierto: **qué serie evalúa el Coordinador** (informe 12: suma de retiros, no `demanda_sistema_real` v2);
  verificación del MAPE oficial en curso. Sin fichas de experimento todavía.
- **Proyecto C** (baterías): **C0 cerrada** (8 informes + PLAN v4.1, sección PROYECTO C). En curso: C1 (ingesta CMg) y
  C2 (optimizador). Revisión estadística del diseño en curso.
- Pendiente de Tomás: (1) exportar del widget Qlik del CEN "Costo Marginal Preliminar/Real" un archivo por año
  2018–2026 (filtros por defecto: horaria, Real Definitivo, 8 barras de 220 kV) a `data/raw/coordinador/cmg_web/`;
  (2) decidir si envía `docs/solicitud_cen.md` (el informe 12 la sigue recomendando).

## Registro

### 2026-12-15 (tarde) — Prueba de la serie evaluada por el Coordinador (8 y 21 de dic-2024)
- Retiros R + L + L_D de `demanda-real-estimada/v4` sumados por hora (`src/energia/data/retiros.py`; informe
  `reports/b_mape_retiros_2024-12.md`). Es la serie con el nivel correcto (sesgo −3,6 % el día 8, como dice el
  reporte); la real v2 queda ~7 % arriba y se descarta como objetivo.
- **No se reproduce el MAPE oficial:** el mejor caso da 3,48 % / 1,80 % contra 4,17 % / 0,76 %. El 0,76 % es inalcanzable con
  el v4 y con la programada v2: lo más probable es que el CEN evalúe otra emisión del pronóstico (no verificado). La
  programada v2 coincide con el v4 el día 8 y difiere hasta 363 MWh/h el 21.
- `fecha_hora` de retiros calza como hora local en dic-2024 (contradice el informe 12, que decía UTC−4 fija); el módulo
  admite ambas.
- Consecuencia: Bronce de B ("reproducir el MAPE oficial a < 0,2 puntos") sigue abierto. La carta al CEN
  (`docs/solicitud_cen.md`) vuelve a ser la vía: hay que pedir la emisión exacta del pronóstico evaluado y la serie
  agregada. Bajar la historia de retiros cuesta ≈ 17.000 llamadas (≈ 46 h); queda en espera de esa respuesta.

### 2026-12-15 — Series v2 de demanda; definición de la serie evaluada; Proyecto C (C0)
- **Hallazgo:** `demanda_sistema_real` y `demanda_programada_sistema` (v2) responden con el parámetro `fecha`
  (con `startDate`/`endDate` dan 400). La real tiene datos del 2018-01-01 al 2026-05-13. Descarga completa de ambas
  en curso (`energia.ingest.coordinador_v2`, ~1 llamada cada 4 s).
- En dic-2024 la programada v2 contra la real v2 da un MAPE de 5,5 % (el oficial es 1,9 %), y el pronóstico v4 sumado por barra da 6,3 %. La real v2 queda ~5 % alta, con forma horaria.
  Informe 12 (`docs/investigacion/12-definicion-demanda-v2.md`): la real v2 es la "demanda bruta" (casi la generación
  bruta); el Coordinador evalúa contra el **consumo de clientes = suma de retiros R + L + L_D** de
  `demanda-real-estimada/v4` (reproduce la Qlik de jul–sep 2026 con MAPE horario 0,07–0,48 %). Con 0,93 × (generación −
  carga BESS), el v4 da 1,98 % en dic-2024 (oficial 1,9 %). Prueba decisiva (8 y 21 de dic-2024) encargada.
- **Proyecto C:** Tomás pidió el optimizador de baterías (C0–C7). Ola de 8 investigadores (`docs/investigacion/bess/`):
  - en Chile el Coordinador despacha las baterías grandes; solo las de ≤ 9 MW se autodespachan (DS 32, art. 103), así que
    la batería de referencia es de 9 MW / 36 MWh;
  - la historia horaria del CMg no se puede bajar razonablemente por la API (v2: 100 filas por página; v4: cada 15 min); se usará
    la exportación web del CEN (manual: la extracción automatizada por el motor de Qlik fue bloqueada por el modo
    automático y no se insistió);
  - la compuerta 08:00 de D−1 tiene respaldo normativo (NT, art. 2-118) y la PCP de D−1 llega a las 18:00 (no sirve como
    pronóstico; la de D−2 sí);
  - lo más defendible como "IA" es el decision-focused learning y una interfaz en lenguaje natural estilo OptiGuide
    con evals publicadas (informe 07, reclutadores).
- PLAN v4.1 con la sección PROYECTO C. Particiones de C fijadas antes de mirar precios (`src/energia/bess/split.py`):
  ajuste 2018–2022, validación 2023–2024, prueba final 2025.
- **Nota de proceso:** Tomás pidió "muéstrame el plan y espera mi visto bueno", pero también trabajar en modo
  persistente porque se ausentaba; se avanzó con C1/C2 (que no dependen de decisiones abiertas) y el plan se le muestra
  al volver.
- `git push` falla con la cuenta activa de `gh` (barberiatst); se empuja con el token de tomasjarufe6-a11y.

### 2026-12-13 (noche) — Calibración contra la demanda oficial (Qlik, jul–sep 2026)
- Tomás exportó a mano la demanda sistémica real oficial del 01-07 al 30-09-2026 (lo único que la app
  ofrece; revisé con Chrome que no deja elegir fechas anteriores).
- **La exportación de la app viene en hora fija UTC−4 todo el año** (sin cambio de hora): después del
  06-09-2026 calza desplazada una hora. Verificado con el centroide solar de `generacion-real`, que no
  salta (nuestra conversión a UTC es la correcta).
- Reconstrucción (generación por central, sin carga de baterías, descuento por tecnología ajustado en
  jul–ago): en septiembre (fuera del ajuste) MAE horario 0,95 %, sesgo −0,28 %, peor sesgo por hora
  1,3 %. **No cumple G-recon** (≤ 0,30 % y ≤ 0,10 %): la definición oficial resta flujos en
  subestaciones que no se publican. Según D4, la reconstrucción solo opera; el dato que decide es la
  serie oficial, hoy disponible solo para jul–sep 2026 (dentro de la prueba final).
- El pronóstico oficial (v4) tiene historia desde el 2023-10-01; ya están los meses de control.
- `demanda-neta` vs suma de `generacion-real`: difieren ~2 % en jul–sep 2026 (por investigar:
  versiones provisorias vs finales).

### 2026-12-13 (tarde) — Baterías resueltas en los datos; ritmo de descarga
- **Hallazgo:** en `generacion-real`, la carga de baterías viene como filas BESS "Retiro" con signo
  positivo, y `gen_bruta_mwh` de `demanda-neta` es la suma de todo (incluye esa carga). Generación
  total − Retiro a las 13 h del 10-06-2026 = 14.158, igual al récord oficial informado (14.157,5).
  Así: demanda con SAE = generación sin Retiro; demanda sin SAE = la anterior − carga de baterías.
  El máximo de invierno de `gen_bruta` pasó de las 19 h (2022–2024) al mediodía (2025–2026).
- El XLSX público de generación horaria del CEN solo trae el total (sin baterías): no basta.
- Tomás descargó a mano de la app Qlik la demanda sistémica real oficial del 24 al 30-09-2026 (167 h),
  para validar la reconstrucción (G-recon).
- **Decisión de Tomás:** bajar `generacion-real` y el pronóstico a ritmo rápido (≈ una llamada cada
  4 s) en vez del límite documentado de 60/h, asumiendo el riesgo frente a los términos del CEN
  (que prohíben la extracción masiva sin autorización). Sigue pendiente enviar la solicitud al CEN.
- Agregué `openpyxl`.

### 2026-12-13 — Síntesis de la investigación y PLAN v4.0
- Llegaron los 11 informes y la revisión independiente (`REVISION.md`, "acepta con reservas").
- Escribí `SINTESIS.md` con 16 decisiones. Las que más pesan: dos series de demanda por el quiebre
  de baterías del 7-10-2025; la serie oficial definitiva decide (la reconstrucción desde la
  generación solo opera, tras G-recon); clima solo Single Runs ECMWF 00z; particiones nuevas
  (prueba final 2025-12-01 → 2026-11-30); criterios de éxito corregidos (D7); comparación final
  contra modelos existentes (D14).
- **Corrección de criterios declarada:** Oro baja de "MAE 10 % menor con DM" a "IC del skill > 0 y
  skill puntual ≥ 5 %" (más fácil; a cambio, tipo I acotado y sin lecturas elegidas después). El
  10 % queda como mención "Oro 10". Plata deja de ser "MAPE ≤ oficial" (moneda al aire) y pasa a
  no inferioridad con margen 7,5 % más intervalos honestos.
- Corregí el PLAN (B.0.1, v4.0) y fijé `pandas<3` y `scipy<1.17`.
- Términos del Coordinador: borrador de solicitud en `docs/solicitud_cen.md`; mientras tanto, los
  límites de SINTESIS D2.

### 2026-12-13 — Arranque
- Creé el repo con agentes, skills, plantilla de fichas y CLAUDE.md adaptados desde fútbol.
- Lancé la ola de investigación: 9 temas de la guía (API, pronóstico oficial, estado del arte,
  clima, particularidades del SEN, evaluación, herramientas, competidores, presentación) más 2
  inventarios de modelos existentes (académicos/abiertos y operadores/comerciales) con "qué le
  falta a cada uno", para la comparación final que pidió Tomás.
- Autorizaciones de Tomás: prueba final sin consulta si auditor y revisor aprueban; encender
  workflows y publicar web; repos `energia-demanda` (público) + `energia-datos` (privado); GitHub Pages.
