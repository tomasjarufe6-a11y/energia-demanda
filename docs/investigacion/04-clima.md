# 04 — Clima para Chile: fuentes, compuerta de las 08:00 y diseño de puntos

Fecha de la investigación: 2026-12-13. Alcance: secciones B.4.2 y B.6 del `PLAN.md`.
Estados: **verificado** (comprobado en la fuente o con una consulta de prueba), **no verificado** (de memoria, de un resumen secundario o sin fuente primaria leída), **contradice el PLAN**.

Consultas de prueba hechas a la API pública (unas 12, todas pequeñas): Single Runs, Previous Runs, Historical Weather y los `meta.json` de modelos. Punto de prueba: Santiago (−33,45; −70,66).

---

## 0. Resumen en cinco líneas

1. **La única fuente que reproduce exactamente "la corrida que existía a las 08:00 de D−1" es la Single Runs API**, y para ECMWF IFS HRES 9 km solo existe **desde 2024-03-14**. El resto de los modelos (GFS, ICON, GEM, etc.) solo existe **desde abril de 2026**. **Contradice el PLAN** en parte: el PLAN dice "ECMWF desde marzo de 2024", lo que es correcto, pero da a entender que hay más modelos.
2. **La Historical Forecast API no sirve para la compuerta.** Une las primeras horas de cada corrida y por eso se parece a un análisis (casi una observación). Usarla en H2 filtra información. **Contradice el PLAN**, que la propone "para H2, desde ~2022".
3. **Previous Runs `previous_day1` también filtra** en la mayoría de las horas de D. La variable correcta y conservadora es **`previous_day2`**. Hay datos multimodelo con todas las variables **desde ~2024-02/03**. Para 2022–2023 solo existe **la temperatura de GFS**, con un hueco entre diciembre de 2023 y enero de 2024. **Contradice el PLAN**, que da "enero de 2024" y no advierte de la fuga de `day1`.
4. Open-Meteo aplica **un solo desfase UTC fijo a toda la respuesta** e ignora el cambio de hora. Siempre hay que pedir en GMT o en unixtime y convertir localmente (**verificado**).
5. Un portafolio público sin publicidad ni suscripciones encaja en la definición de uso no comercial de Open-Meteo, y la Single Runs API es gratis en ese uso. Los límites son 600 llamadas/min, 5.000/h, 10.000/día y 300.000/mes, con licencia CC BY 4.0.

---

## 1. Open-Meteo: API por API

### 1.1 Single Runs API (`single-runs-api.open-meteo.com/v1/forecast`)

| Aspecto | Hallazgo | Fuente | Estado |
|---|---|---|---|
| Qué es | Corridas individuales por hora de inicio, completas y sin modificar. Parámetro obligatorio `run=YYYY-MM-DDTHH:MM` (UTC, hora de inicialización). Cita: *"The complete forecast horizon of one specific run, unmodified."* | https://openmeteo.substack.com/p/single-runs-api (post del 2026-05-15); https://open-meteo.com/en/docs/single-runs-api | verificado |
| Cobertura de ECMWF IFS HRES 9 km (`models=ecmwf_ifs`) | *"Individual runs at 00, 06, 12 and 18 UTC are archived from March 14, 2024."* Desde el 2026-05-12 a las 06 UTC usa el ciclo IFS 50R1 (cambio de versión del modelo dentro del backtest). | mismas | verificado. Prueba: `run=2024-07-10T00:00` devuelve datos; `run=2023-07-10T00:00` devuelve *"The requested model run is not available"*. |
| Otros modelos | *"Most models are archived from 2nd of April 2026."* El post dice "Other Weather Models: April 2026". | mismas | verificado. Prueba: `gfs_seamless` con `run=2024-07-10` devuelve error. |
| Densidad del archivo | *"We archive at most one run per model every three hours."* | docs single-runs | verificado |
| Latencia | `run` es la hora de inicio, no la de publicación. *"typically 4–6 hours for global models"*: *"a 00 UTC run is generally accessible from about 04–06 UTC"*. | docs single-runs | verificado (texto) |
| Precio | *"No API key is needed for non-commercial use"*; *"For commercial use or more API calls, the 'API Professional' subscription starting at 99 Euro per month is required."* | post del 2026-05-15 | verificado |

### 1.2 Previous Runs API (`previous-runs-api.open-meteo.com/v1/forecast`)

**Cómo se arma `previous_dayN`.** La documentación dice: *"Requesting temperature_2m_previous_day1 returns the value predicted 24 hours before valid time"*. El blog original precisa que no es "la corrida de hace 24 h": *"it doesn't entail retrieving a single weather model run from 24 hours ago"*; *"the initial 24 hours of each weather model run are disregarded"*. En un modelo de 3 h se usan los pasos 24, 25 y 26 de cada corrida (https://openmeteo.substack.com/p/weather-forecasts-from-previous-model-runs, 2024-04-19). **Verificado (texto).**

Por lo tanto, en un modelo de 6 h, `previous_day1` en la hora válida *t* viene de una corrida iniciada en [t−29 h, t−24 h], y `previous_day2` de una iniciada en [t−53 h, t−48 h].

**Análisis contra la compuerta** (emisión a las 08:00 de Santiago de D−1, o sea 11 UTC en verano y 12 UTC en invierno; objetivo: las horas locales de D, de 03/04 UTC de D a 03/04 UTC de D+1):

- La última corrida global publicada antes de las 11 UTC es la **00z de D−1**. La 06z no llega a tiempo (sección 1.6).
- **`previous_day1`**: para *t* = D 12 UTC (09:00 local en invierno) usa una corrida iniciada entre las 07 y las 12 UTC de D−1, es decir, la 12z de D−1. **Esa corrida no existía a las 08:00 de D−1, así que hay fuga.** Solo las primeras ~3–8 horas locales de D quedan limpias. **No usar.** (Derivado de la definición: verificado; no lo dice la documentación de forma explícita.)
- **`previous_day2`**: la corrida usada es como máximo de t−48 h. Para la última hora de D (03/04 UTC de D+1) eso da la 00z de D−1, así que **nunca usa una corrida posterior a la compuerta**. Es conservadora: usa una corrida ~12–24 h más vieja que la que realmente se tenía en las primeras horas de D. Por eso el backtest sale **levemente pesimista**, no optimista.

**Cobertura real, medida en Santiago:**

| Período | Qué hay en `previous_day2` | Estado |
|---|---|---|
| 2021-03-24 a 2023-12 | **Solo `temperature_2m` de `gfs_seamless`**. Humedad, nubosidad, radiación y viento vienen en `null`. Sin datos de ECMWF, ICON ni GEM. | verificado (consulta del 2022-06-01 y conteo de nulos 2021-03..2024-03) |
| ~2023-12-24 a ~2024-01-20 | **Hueco de GFS**: 48 h nulas en dic-2023 y 444–468 h nulas en ene-2024. | verificado |
| Desde ~2024-02 | GFS, `ecmwf_ifs025`, `icon_global` y `gem_global` con temperatura. La humedad de `ecmwf_ifs025` aparece recién entre el 2024-02-20 y el 2024-03-05. | verificado (consultas del 2024-02-20 y 2024-03-05) |
| HRES 9 km (`ecmwf_ifs`) | No aparece en Previous Runs (todo `null` en 2022 y 2024). | verificado |

La documentación dice *"Most models are archived from January 2024"* y *"GFS 2 m temperature: available from March 2021"*. Coincide con lo medido, salvo el hueco (https://open-meteo.com/en/docs/previous-runs-api).

### 1.3 Historical Forecast API (`historical-forecast-api.open-meteo.com`)

- Construcción: *"Each run's first few hours are stitched into a continuous hourly timeseries"*. Además: *"Closely tracks actual conditions because each run is initialised from real measurements."* **Verificado** (https://open-meteo.com/en/docs/historical-forecast-api).
- Advertencia de la misma fuente: *"Not suitable for long time series due to model version changes over time"*. Para medir el desempeño a plazos fijos remite a Previous Runs, y para reproducir una corrida, a Single Runs.
- Inicio por modelo: IFS HRES 9 km desde 2017-01-01, IFS 0,4° desde 2022-11-07, IFS 0,25° desde 2024-02-03, ICON desde 2022-11-24, GFS desde 2021-03-23, GEM desde 2022-11-23 y ARPEGE World desde 2024-01-02. **Verificado (texto).**
- **Sesgo:** son plazos de 0–6 h. A efectos prácticos es "clima casi observado". Usarla como pronóstico de D−1 **subestima el error meteorológico y es una fuga**. Solo sirve como **techo ("oráculo")** en H2, nunca como resultado oficial. **Contradice el PLAN** (fila 17).

### 1.4 Historical Weather (`archive-api.open-meteo.com/v1/archive`)

- Modelos: ERA5 (0,25°, desde 1940, actualización diaria con 5 días de retraso), ERA5-Land (0,1°, desde 1950, 5 días de retraso), análisis ECMWF IFS (9 km, desde 2017, sin retraso), ERA5-Ensemble y "IFS Assimilation Long-Window" (desde 2024, 2 días de retraso). **Verificado** (https://open-meteo.com/en/docs/historical-weather-api).
- Uso correcto en el proyecto: **observado** para entrenar respuestas físicas, para los rezagos de temperatura de días ya cerrados y como "verdad" para medir el error del pronóstico meteorológico. Nunca como pronóstico.
- **Zona horaria:** la documentación dice que el desfase es *"fixed throughout the response, including across daylight saving time transitions"* y recomienda `timeformat=unixtime`. **Verificado con prueba:** del 6 al 7 de abril de 2024 (cambio de hora en Chile) la respuesta trajo 48 filas regulares con `utc_offset_seconds=-10800`. En Single Runs, una corrida de julio de 2024 llegó etiquetada GMT-3, aunque Chile estaba en UTC−4 ese mes (fecha del cambio de hora en Chile según tzdata: no verificada aquí). **Regla: pedir siempre en GMT y convertir con `zoneinfo`.**

### 1.5 Ensemble API y Forecast API

- Ensemble: ECMWF IFS 0,25° (51 miembros, 3-horario), GFS Ensemble 0,25° (31 miembros), ICON-EPS (40), GEM (21), AIFS (51), etc. *"You can retrieve up to three days of historical data."* Las medias y dispersiones tienen "longer retention" sin plazo indicado. **Verificado** (https://open-meteo.com/en/docs/ensemble-api).
  ⇒ **No hay histórico de conjuntos para el backtest.** La "dispersión entre modelos" de B.6 debe calcularse en el backtest con la dispersión multimodelo de Previous Runs (desde 2024-02) y, en vivo, además guardar diariamente la media y la desviación del conjunto.
- Forecast API (en vivo): `past_days` 0–92 (**verificado**, https://open-meteo.com/en/docs). Sirve para operar, pero el `best_match` mezcla modelos y cambia en el tiempo. Hay que fijar los modelos explícitamente.

### 1.6 Latencia real y la regla de "última corrida antes de las 08:00"

- Metadatos de Open-Meteo consultados el 2026-12-13 (`api.open-meteo.com/data/<modelo>/static/meta.json`):
  - `ecmwf_ifs025`: corrida 06z disponible a las **13:04 UTC** (+7 h).
  - `ncep_gfs013`: corrida 06z disponible a las **11:24 UTC** (+5,4 h).
  - **Verificado** para ese día; es una sola muestra, no una distribución.
- Calendario de ECMWF: la corrida 00z de "Set I" (ex HRES) se disemina entre las **05:45 y las 07:34 UTC**, y los datos abiertos salen ~1 h después (https://confluence.ecmwf.int/display/DAC/Dissemination+schedule; **no verificado** en la página primaria, solo por el resumen del buscador).
- **Conclusión:** a las 11 UTC (verano) la 06z de GFS **aún no está**; a las 12 UTC (invierno) está por pocos minutos, y la 06z de ECMWF nunca. **Regla operativa reproducible: usar siempre la corrida 00z de D−1 para todos los modelos.** Es la misma regla en el backtest y en vivo, y no depende de minutos de latencia. El "no verificado" es solo la distribución histórica de latencias. Para medirla, en vivo hay que guardar `last_run_availability_time` en cada ejecución.

---

## 2. Términos y límites de Open-Meteo

| Tema | Cita / hallazgo | Fuente | Estado |
|---|---|---|---|
| Uso gratis | *"The free API is for non-commercial use."* | https://open-meteo.com/en/pricing | verificado |
| Qué es no comercial | Ejemplos: *"Private or non-profit websites or apps that do not have subscriptions or advertising"*; también contenido educativo e investigación pública. Comercial: *"Websites or apps that have subscriptions or display advertisements."* | https://open-meteo.com/en/terms | verificado |
| ¿Un portafolio en GitHub con Actions diarias? | No se menciona de forma explícita. Un repositorio público sin publicidad ni suscripción encaja en "non-profit websites or apps". **Riesgo:** si el proyecto pasa a usarse en un trabajo o consultoría pagada, deja de serlo. | interpretación | no verificado (no hay cláusula explícita) |
| Límites | 600/min, 5.000/h, 10.000/día y 300.000/mes; *"Limits apply per IP address"*. *"Until it is available, monthly limits are not enforced."* | terms + pricing | verificado |
| Conteo de llamadas | *"Requests for data covering more than 10 weather variables or extending over a period of more than 2 weeks for a single location are considered multiple API calls"* (fraccional: 2 semanas × 15 variables = 1,5 llamadas). | pricing | verificado. Que cada modelo o punto adicional cuente aparte: no verificado. |
| Single Runs, Previous Runs e Historical Forecast | Incluidas en el plan gratis (y en Professional/Enterprise, no en Standard). | pricing | verificado |
| Licencia de datos | *"You accept to the CC-BY 4.0 licence"*. La página `/en/license` no cargó, así que la redacción exacta de la atribución no quedó leída. Práctica habitual: "Weather data by Open-Meteo.com" con enlace, más el crédito a los proveedores (ECMWF, NOAA, DWD, ECCC) cuando corresponda. | terms | CC BY 4.0: verificado; redacción: no verificado |
| GitHub Actions | Los runners comparten IP. El límite por IP puede chocar con otros usuarios del mismo runner. La carga diaria del proyecto (~20–60 llamadas) es despreciable. | inferencia | no verificado |
| Código | El servidor es AGPL-3.0 (opción de autoalojar). | https://github.com/open-meteo/open-meteo/blob/main/LICENSE | verificado |

**Presupuesto del backtest (estimado):**
- Previous Runs: 18 puntos × 4 modelos × ~70 bloques de 2 semanas (2024-02→2026-12) × ≤10 variables ≈ **5.000 llamadas**.
- GFS de temperatura 2022–2023: ≈ 900 llamadas.
- Single Runs ECMWF (1 llamada por corrida y punto): 18 × ~1.000 días ≈ **18.000 llamadas**, o sea ~2–3 días respetando las 10.000/día.
- Factible gratis, cacheando todo en Parquet y sin repetir descargas.

---

## 3. Alternativas: ERA5/Copernicus y DMC

### 3.1 ERA5 en Copernicus CDS
- Es el mismo ERA5 que sirve Open-Meteo (0,25°, horario, desde 1940; ERA5T preliminar con ~5 días de retraso). Requiere una cuenta CDS gratuita y aceptar la licencia de Copernicus (atribución obligatoria). **No verificado** en la página primaria de CDS en esta sesión; el retraso de 5 días está **verificado** vía Open-Meteo.
- Valor añadido para este proyecto: casi nulo frente a Open-Meteo, salvo para auditar que Open-Meteo no alteró ERA5. **Es observación, no pronóstico.**
- Los pronósticos archivados de ECMWF (MARS) exigen una licencia y no son gratuitos para uso general (**no verificado**). Por eso Single Runs es la vía práctica.

### 3.2 DMC — `climatologia.meteochile.gob.cl`
| Aspecto | Hallazgo | Fuente | Estado |
|---|---|---|---|
| Acceso | Cuenta de usuario (v3.8.0, 31-07-2023). Al confirmar la cuenta *"se enviarán los datos de conexión a las web-services"* (v3.11.0). Las URL llevan `?usuario=<correo>&token=<apiKey_personal>`. | https://climatologia.meteochile.gob.cl/application/index/acercaDe ; https://climatologia.meteochile.gob.cl/application/documentacion/getDocumento/2 | verificado |
| Términos | Datos *"de acceso y uso público"*, citando a la Dirección Meteorológica de Chile. No nombra una licencia CC. Hay una "Carta de Compromiso" que no se leyó. | acercaDe | verificado / carta: no verificado |
| Estaciones automáticas (EMA) | `getDatosRecientesEma/{codigoNacional}`: datos minutales de las últimas 12 h. Con `/{año}/{mes}` entrega el histórico **cada 15 minutos**: temperatura a 1,5/2/10/30 m, punto de rocío, humedad, radiación global, presión, lluvia y viento, con el tiempo en UTC. Antigüedad del archivo: no indicada. | getDocumento/2 | verificado (texto); antigüedad: no verificado |
| Otros servicios | Metadatos de estaciones, temperatura diaria histórica, SACLIM (temperatura/precipitación/presión), estado de la red EMA, olas de calor y frío (JSON), BUFR SYNOP/CLIMAT. | acercaDe | verificado |
| WRF-DMC | v3.14.0 (01-02-2026): *"servicio web WRF para algunos parámetros"*, ampliado en v3.15.0 (01-09-2026). **Solo existe desde 2026**, así que no sirve para el backtest 2022–2025, y no hay constancia de un archivo de corridas pasadas. | acercaDe | verificado (existencia); archivo histórico: no verificado |
| Límites | v3.13.0: "control de recursos por usuario", sin cifras. | acercaDe | verificado |

**Uso recomendado de la DMC:**
- Verdad de estaciones para validar la temperatura de ERA5/IFS en Santiago (Quinta Normal 330020, Pudahuel, Tobalaba), Concepción, Temuco y Antofagasta.
- Calibrar el sesgo de los modelos en celdas costeras.
- Etiquetar olas de calor y de frío con el JSON oficial.
- No usarla como fuente de pronóstico para el backtest.

---

## 4. Puntos, pesos y variables

### 4.1 Qué dice la evidencia chilena (escasa)
- No se encontró ninguna tesis o paper chileno publicado sobre pronóstico **horario de corto plazo** del SEN con temperatura. Lo hallado es de largo plazo o de perfiles:
  - Weber, U. de Chile, 2015, largo plazo para Chilectra: https://repositorio.uchile.cl/handle/2250/137859
  - Perfiles horarios por macrozona, U. de Chile, 2019: https://repositorio.uchile.cl/handle/2250/170131
  - **No verificado** que no existan; la búsqueda fue acotada.
- Barría (2014, U. de Chile, tesis de magíster): la demanda urbana de Santiago es sensible al día de la semana, las horas de luz y la temperatura. Con cambio climático sube en verano y baja en invierno (más aire acondicionado, menos calefacción). El resumen no da umbrales (https://repositorio.uchile.cl/handle/2250/117021). **Verificado (resumen).**
- Estudio GIZ/E2BIZ para el Ministerio de Energía (dic-2022/abr-2023): relación demanda-temperatura en "U" asimétrica con umbrales T1 < T2 (fig. 3, p. 21). La demanda eléctrica residencial de la RM tiene su máximo en junio–julio (fig. 37, p. 79): **la calefacción domina sobre el aire acondicionado en el centro-sur** (https://energia.gob.cl/sites/default/files/documentos/202304_estudioadaptaciondemandacc_foliado.pdf). **Verificado.**
- IEA, *National Climate Resilience Assessment for Chile*: el calentamiento reduce la punta de invierno y sube la de verano (https://www.iea.org/reports/national-climate-resilience-assessment-for-chile). **No verificado** (solo el resumen del buscador).
- Elasticidad de la demanda residencial a la temperatura de ~0,5 en Argentina, Brasil, Chile y Colombia (Galindo et al., 2021, https://rches.utem.cl/wp-content/uploads/sites/8/2021/11/revista-chilena-economia-y-sociedad-vol15-n2-2021-Galindo-Caballera-Cruz.pdf). **No verificado** (solo el resumen del buscador).
- **Ninguna fuente leída da umbrales numéricos para Chile.** Coincide con el PLAN ("no asumir 18 °C"): hay que estimarlos con *piecewise*/splines sobre datos propios.

### 4.2 Implicancias para los pesos
- La demanda del SEN tiene una gran fracción de clientes libres (minería del norte, industria) poco sensible al clima. La señal térmica está en el consumo **regulado y comercial** del centro-sur. Coincide con el PLAN: **pesos según los retiros regulados por barra, no según la población.** La fracción libre/regulada exacta queda **no verificada** aquí (ver el tema del Coordinador).
- La población sirve como respaldo y control de cordura. Censo 2024: RM ≈ 41–42 % de ~18,5 millones; luego Valparaíso, Biobío, Maule, Araucanía y O'Higgins (**no verificado** en esta sesión).
- Recomendación práctica:
  - (a) Variables por zona agregadas con pesos de los retiros regulados del año anterior (sin fuga: pesos fijados con datos ya disponibles).
  - (b) Además, la **temperatura de Santiago sola** como variable de referencia, porque es la que más pesa y la que usa el "vanilla benchmark".
  - (c) Para no inflar la dimensión, el modelo final debe recibir 3 macrozonas ponderadas (Norte, Centro, Sur) más Santiago, no 18 series.

### 4.3 Lista de puntos recomendada (lat, lon)

Usar `cell_selection=land` (por defecto en Open-Meteo, **no verificado**) para que las ciudades costeras no caigan en una celda de mar con 0,25°.

| Zona | Punto | Lat | Lon | Macrozona |
|---|---|---|---|---|
| Arica | Arica | −18,48 | −70,31 | Norte |
| Iquique | Iquique | −20,22 | −70,14 | Norte |
| Antofagasta | Antofagasta | −23,65 | −70,40 | Norte |
| Calama | Calama | −22,46 | −68,93 | Norte |
| Copiapó | Copiapó | −27,37 | −70,33 | Norte |
| La Serena–Coquimbo | La Serena | −29,90 | −71,25 | Centro |
| Valparaíso–Viña | Viña del Mar | −33,02 | −71,55 | Centro |
| Santiago centro | Quinta Normal | −33,44 | −70,68 | Centro |
| Santiago oriente | Las Condes | −33,41 | −70,57 | Centro |
| Santiago sur-poniente | Maipú/La Florida (promedio de 2) | −33,51 / −33,52 | −70,76 / −70,60 | Centro |
| Rancagua | Rancagua | −34,17 | −70,74 | Centro |
| Talca | Talca | −35,43 | −71,66 | Sur |
| Chillán | Chillán | −36,61 | −72,10 | Sur |
| Concepción | Concepción | −36,83 | −73,05 | Sur |
| Temuco | Temuco | −38,74 | −72,60 | Sur |
| Valdivia | Valdivia | −39,81 | −73,25 | Sur |
| Osorno | Osorno | −40,57 | −73,14 | Sur |
| Puerto Montt | Puerto Montt | −41,47 | −72,94 | Sur |

Coordenadas: centros urbanos aproximados (**no verificado** contra un geocodificador en esta sesión). Son 18 puntos o 19 series. Una consulta de Open-Meteo acepta varias coordenadas separadas por comas.

### 4.4 Variables

- **Núcleo**, disponible en todos los modelos desde ~2024-02 y validado para ECMWF:
  - `temperature_2m`
  - `apparent_temperature`
  - `dew_point_2m` / `relative_humidity_2m`
  - `cloud_cover`
  - `shortwave_radiation`: para la solar distribuida y las baterías (H3)
  - `wind_speed_10m`: enfriamiento por viento en el sur
  - `precipitation`: temporales; en el centro, la lluvia reduce el uso diurno y sube la iluminación
- **Derivadas** (B.6): grados-hora de calefacción y enfriamiento con umbral estimado por macrozona; temperatura suavizada (EWMA 24/48/72 h, usando el **observado** para las horas ya cerradas y el pronóstico para las futuras); máxima y mínima de D y su delta respecto de D−7.
- **2022–2023:** solo existe `temperature_2m` de GFS como pronóstico real.

---

## 5. Recomendación concreta: API, modelos y período

| Uso | Período | API | Modelos | Variable |
|---|---|---|---|---|
| **Backtest oficial H2, principal** | 2024-03-14 → hoy | **Single Runs**, `run = D−1 00:00 UTC` | `ecmwf_ifs` (HRES 9 km) | horas de D extraídas de la corrida, plazos 27–52 h |
| Backtest multimodelo y dispersión | ~2024-03 → hoy | **Previous Runs** | `ecmwf_ifs025`, `gfs_seamless`, `icon_global`, `gem_global` | `*_previous_day2` (nunca `day1`) |
| Backtest extendido (solo temperatura) | 2022-01 → 2024-02 | Previous Runs | `gfs_seamless` | `temperature_2m_previous_day2`; marcar el hueco dic-23/ene-24 |
| Entrenamiento de la respuesta física y rezagos observados | 2015 → hoy | Historical Weather | ERA5 (consistente en el tiempo) + análisis IFS para los últimos días | observado |
| Techo "oráculo" (informativo) | 2022 → hoy | Historical Weather o Historical Forecast | — | **etiquetar como fuga** |
| **En vivo** (08:00 de Santiago) | diario | **Single Runs** con `run = hoy 00z`; respaldo: Forecast API con modelos fijos | igual que el backtest | guardar copia cruda + `last_run_availability_time` |
| Validación | — | DMC EMA (token) | — | estaciones |

Notas de diseño:
1. Entrenar con pronósticos de los mismos plazos con los que se predice. Con ERA5 para entrenar y pronóstico para predecir hay un sesgo de "pronóstico más suave". Alternativa: entrenar el modelo de demanda con pronósticos de Previous Runs/Single Runs (2024+). Ver el plan de 2022–2023 en "Qué cambia".
2. En vivo, usar Single Runs y no la Forecast API: así el dato es **idéntico** al del backtest. Se puede re-descargar después para auditar, y elimina el riesgo de que `best_match` cambie el modelo.
3. Todo en GMT o unixtime; la conversión a America/Santiago se hace en el código.

---

## Qué cambia en el plan

1. **Fila 17 de B.4.2:** quitar la Historical Forecast API como fuente para H2; es casi observada (primeras horas de cada corrida) y filtra. Queda solo como "techo oráculo" etiquetado.
2. **Previous Runs:** especificar **`previous_day2`**, no `previous_day1` (que usa la 12z de D−1, posterior a la compuerta). Cobertura real: multimodelo desde ~2024-02/03; antes, solo la temperatura de GFS (desde 2021-03, con un hueco entre dic-2023 y ene-2024).
3. **Single Runs:** fuente principal del backtest y de la operación, con ECMWF IFS HRES desde el 2024-03-14 y la **corrida 00z de D−1 como regla fija**: la 06z no está publicada a las 11–12 UTC. Los demás modelos solo desde abril de 2026. Anotar el cambio a IFS 50R1 del 2026-05-12.
4. **Período del backtest H2:** el resultado oficial "con clima pronosticado" cubre **2024-03 → 2026**. 2022–2023 se reporta aparte, como "solo temperatura de GFS" o con clima observado más ruido calibrado con los errores 2024–2026, y se etiqueta como aproximación.
5. **Zona horaria:** añadir a B.5 la regla "Open-Meteo siempre en GMT/unixtime", porque la API fija un solo desfase e ignora el cambio de hora (verificado).
6. **Dispersión del clima (B.6):** el Ensemble API no tiene histórico (3 días). En el backtest se usa la dispersión multimodelo de Previous Runs, y en vivo se guarda también la media y la dispersión del conjunto desde el primer día.
7. **Fila 19 (DMC):** el servicio WRF-DMC existe recién desde febrero de 2026 y no sirve para el backtest. La DMC queda como validación con estaciones EMA (histórico cada 15 min con token) y etiquetas de olas de calor y frío.
8. **Licencia y límites:** documentar en el README la atribución CC BY 4.0 a Open-Meteo y los proveedores, el uso no comercial y los límites (10.000/día). Cachear las descargas. Si el proyecto se monetiza, pasar a API Professional (desde 99 €/mes).
9. **Puntos:** se mantienen las 12 zonas del PLAN, ampliadas a 18 puntos (Santiago con 3 puntos; se agregan Calama, Chillán y Osorno). Se agregan por macrozona Norte/Centro/Sur con pesos de los retiros regulados del año anterior, más Santiago sola como variable de referencia.
10. **Medir la latencia en vivo:** guardar `last_run_availability_time` de `meta.json` en cada ejecución para documentar que la 00z siempre estaba disponible a las 08:00.
