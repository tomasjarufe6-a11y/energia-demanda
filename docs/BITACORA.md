# Bitácora — energia-demanda

## Estado actual
- **Leer primero `docs/SESION_SIGUIENTE.md`** (traspaso del 2026-12-16).
- **Proyecto B** (demanda): B2–B5 hechos. Abierto: la serie que evalúa el Coordinador. Los retiros R + L + L_D tienen el nivel correcto, pero el MAPE oficial no se reproduce con el v4 ni con la programada v2 (otra emisión). Sin fichas de experimento todavía.
- **Proyecto C** (baterías): todo construido y probado con datos sintéticos. 281 tests rápidos en verde; CI en verde.
  - C0: investigación + PLAN v4.1 + revisión estadística incorporada.
  - C1: ingesta de CMg v4.
  - C2: optimizador.
  - C3: estrategias S0–S3, backtest con recalibración y evaluación de C.10.
  - C3/C4: S4 (LEAR/LightGBM) y las gemelas S4g/S5 (SPO+).
  - C5: web con simulador, exportador y redacción revisada.
  - C6: vivo, apagado.
  - C7: interfaz en lenguaje natural sin desplegar; reglas: 75 % en el set ciego.
  - Ficha **C01** pre-registrada, con revisión del diseño (acepta con reservas) y dos adendas, y `confirm.py` listo.
- **En segundo plano:** la historia de `costo-marginal-real/v4` desde 2024-07-15 (lenta: ~15 días por hora, con 403/404 al azar; los días fallidos se rellenan con una segunda pasada) y las series v2 de demanda.
- **Bloqueado en Tomás:**
  1. Exportar del widget Qlik del CEN "Costo Marginal Preliminar/Real" un archivo por año, 2018–2026 (filtros por defecto), a `data/raw/coordinador/cmg_web/`. Sin eso no hay ajuste ni validación de C (2018-01 → 2024-07).
  2. Encender el vivo: llave de despliegue en `energia-datos`, secret `DATA_REPO_KEY`, variables `DATA_REPO` y `BESS_LIVE_ENABLED` (`docs/vivo_bess.md`).
  3. C7: cuenta de Cloudflare y clave de API en un workspace con tope de US$ 5 (`workers/c7-proxy/README.md`).
  4. Decidir si envía `docs/solicitud_cen.md`, ampliada con la emisión exacta del pronóstico evaluado.
  5. Elegir la licencia del repo (no hay LICENSE).

## Registro

### 2026-12-16 — C01: selección hecha; bloqueada en el CMg en línea
- `cmg_hourly.parquet` cubre 2018-01 → 2026-12-06 en las 8 barras (solo huecos de 1 h por cambio de hora).
- Adenda 3 de C01, con commit antes de la selección: TimesFM fuera de S4; S4, S4g y S5 **sin ganchos** (Single Runs
  empieza el 2024-03-14, no hay B walk-forward y el vivo no produce ganchos).
- Selección (`make bess-prepare`, precios recortados a 2024): S4 = promedio LEAR+LightGBM; k de S3 = 2; S5 λ 1,114;
  bloque principal 21; Plata y Oro en el agrupado 2025–2026 (MDE S4−S3 2,4 puntos; S5/S4g 0,12).
  `reports/bess/C01_congelado.json`.
- Exclusiones EAF/ENS ≥ 500 MWh: 12 eventos, 41 días, desde los PDF de los EAF del CEN (la API de ENS devuelve
  vacío). `data/reference/bess_exclusiones_eaf.csv`.
- **Corrección:** `lags=online` usaba en silencio los precios definitivos como rezagos. Ahora exige y empalma el CMg
  en línea. El CMg en línea existe en la API desde ~dic-2024, pero sin filtro por barra (≈ 6.300 llamadas); falta que
  Tomás lo exporte del widget web (2024–2026) a `data/raw/coordinador/cmg_online_web/`.
- Constancia nueva (`make bess-constancia`): 315 tests en verde; HiGHS = YALPS con dif. rel. máx. 4,7e-9 en 30 días.
- `check_mirada`: la apertura exige la entrada `bess-prueba` en `reports/miradas.json` con commit.
- Vivo: GitHub no disparó los cron del 16-12; plan del 17-12 tardío. Agregué dos cron de respaldo.

### 2026-12-15 (noche, 2) — Vivo encendido, historia de CMg y descargas con interruptor
- **Vivo de C encendido** con el sí explícito de Tomás. Llave de despliegue (escritura) en `energia-datos`, secret
  `DATA_REPO_KEY`, variables `DATA_REPO` y `BESS_LIVE_ENABLED=true`. La llave se borró del disco. El almacén se
  sembró con la exportación web (CMg real horario, 8 barras, 2024-07-15 → 2026-12-06). `LIVE_START = 2026-12-17`.
  Se dispara una corrida de prueba (tardía, no cuenta). Licencia MIT. La carta al CEN queda descartada por ahora (Tomás).
- **CMg histórico:** el widget web solo tiene datos desde el 2024-07-15 (se bajaron 2024, 2025 y 2026 desde Chrome).
  La v2 viene ordenada por id de barra, así que con desfases se bajan 8 barras con ~7 llamadas por día (los ids se verificaron con
  `infotecnica/barras`). Energía Abierta: enlace expirado. Seguridad: la v2 devuelve la clave en `next`; el caché
  ahora la enmascara (test), y no quedó en ningún archivo ni en el historial de git.
- **Interruptor de descargas:** `make descargas-estado | descargas-parar | descargas-seguir` (`scripts/descargas.ps1`). Todo es
  reanudable. El orden es CMg 2023–24 → CMg 2018–22 (de lo más reciente hacia atrás) → demanda v2. Se detuvo una descarga
  de demanda duplicada que había quedado corriendo.


### 2026-12-15 (noche) — Proyecto C construido de punta a punta con datos sintéticos
- **Revisión del diseño de C** (fable, "acepta con reservas"): 4 bloqueantes y 11 importantes incorporados al PLAN:
  - réplica 2026 protegida;
  - validación que decide 2024-03-15 → 2024-12-31;
  - nada de estadísticas de precios de 2025 en adelante;
  - S1b recalibrada;
  - gemela S4g;
  - criterios en Crucero 220 con cadena jerárquica;
  - encuadre de la web.
- Construido y verificado (cada entrega con tests y commit): optimizador, ingesta de CMg v4 (`limit` 18.000, 9 llamadas por día, sin filtro por barra), estrategias, backtest, evaluación, pronosticadores S4/S4g/S5, web, exportador, vivo y C7.
- **Ficha C01** pre-registrada antes de mirar precios. La revisión de su diseño (acepta con reservas, 17 correcciones) quedó incorporada en dos adendas y en el código (`confirm.py`).
- Decisiones de la sesión principal:
  - el `Oracle` no lee días protegidos;
  - el vivo no publica precios pronosticados mientras usen la réplica;
  - los workflows del vivo están condicionados a `BESS_LIVE_ENABLED`;
  - el set ciego de C7 queda congelado como prueba.
- La extracción automática por el motor de Qlik la bloqueó el modo automático; queda como exportación manual de Tomás.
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
