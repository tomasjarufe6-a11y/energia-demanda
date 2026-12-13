# 02 — El pronóstico oficial por dentro

Investigación del tema 2 del PLAN (secciones B.1.1–B.1.5, B.4.1 y B.10). Fecha de consulta de todas las fuentes: **2026-12-13**, salvo que se indique otra.

Estados: **verificado** (lo leí en la fuente citada), **no verificado** (no encontré fuente primaria o es inferencia), **contradice el PLAN**.

Fuentes principales (abreviaturas usadas abajo):

- **[NT]** CNE, *Norma Técnica de Coordinación y Operación del SEN — Capítulo de Programación de la Operación*, marzo de 2025. https://www.cne.cl/wp-content/uploads/2025/04/2025.03-PROGRAMACION-DE-LA-OPERACION.pdf
- **[R-AAAA-MM]** Reporte mensual del pronóstico centralizado de demanda del mes AAAA-MM (las URL están en la sección 3.3).
- **[DIC]** Coordinador, *Diccionario de datos para la descarga de datos del portal web SIP* (B43-DIN-01, 02-11-2022). https://www.coordinador.cl/wp-content/uploads/2022/11/B43-DIN-04-Diccionario-de-Datos-Web-SIP.pdf
- **[API]** Coordinador, *Guía de usuario de la API SIP* (2022-11). https://www.coordinador.cl/wp-content/uploads/2023/08/CEN-Guia-Usuario-Api-SIP-2022-11.pdf
- **[GUIA]** Coordinador, *Guía rápida: proyecciones de demanda vía omnicanal* (v1.0, marzo de 2026; publicada el 15-04-2026). https://www.coordinador.cl/wp-content/uploads/2026/04/Guia_Rapida_Proceso_CLTX.pdf

---

## 1. Cómo y cuándo se emite el Pronóstico Centralizado de Demanda

### 1.1 Lo que dice la norma (NT, marzo de 2025)

| Hecho | Cita / artículo | Estado |
|---|---|---|
| Las distribuidoras envían una Proyección de Demanda de corto plazo en MWh, con horizonte de al menos 10 días corridos, que se actualiza **"diariamente, a más tardar a las 8:00 horas"**, separada en clientes libres y regulados | NT Art. 2-140 | **verificado** |
| Los clientes libres conectados al sistema de transmisión envían la suya **"los días hábiles, a más tardar a las 8:00 horas"**, desagregada por barra de consumo | NT Art. 2-141 | **verificado** |
| El Coordinador hace la Proyección Centralizada de corto plazo "considerando las proyecciones del consumo de Clientes Regulados y Clientes Libres", con horizonte de al menos 10 días, **"al menos, una vez al día y previo al inicio de la etapa PCP"** | NT Art. 2-144 | **verificado** |
| La etapa PCP (programa de corto plazo, es decir, el programa diario) debe **"iniciar su elaboración, a más tardar, a las 09:00 horas de cada día"** | NT Art. 2-41 | **verificado** |
| Horizonte de la PCP: al menos una semana, **"considerando su inicio a las 00:00 del día siguiente"**; resolución horaria los días 1 y 2 y 5 bloques diarios después | NT Art. 2-42 | **verificado** |
| Resultados y Base de Programación publicados **"a más tardar a las 18:00 horas"** del día de modelación; puede publicarse después si se justifica | NT Art. 2-47 | **verificado** |
| Existe una Programación Intradiaria (PID), que se corre **solo** ante eventos relevantes, con horizonte que cubre el resto del día y el día siguiente. Sus resultados reemplazan a los de la PCP mientras estén vigentes | NT Arts. 2-50 a 2-52 | **verificado** |
| La metodología de la Proyección Centralizada se define cada año en el Informe Anual (asignación a barras, clima, ubicación geográfica, historia, patrones de días hábiles y no hábiles, eventos recurrentes, proyecciones de los clientes) | NT Art. 2-143 | **verificado** (no encontré el Informe Anual con esa metodología: **no verificado** su contenido) |
| La proyección usada en cada etapa se publica dentro de la Base de Programación. Si hay "etapas intermedias", también se publican. Se debe mantener una base de datos de proyecciones y de al menos 10 años de consumos reales | NT Art. 2-150 | **verificado** |
| La NT se publicó en el Diario Oficial a comienzos de abril de 2025 (nota de la CNE del 03-04-2025) | https://www.cne.cl/prensa/prensa-2025/04-abril-2025/comision-nacional-de-energia-publico-capitulo-de-programacion-de-la-operacion-de-la-norma-de-coordinacion-y-operacion-del-sen/print/ | **verificado** (el número de la resolución exenta, 150 o 151, queda **no verificado**) |
| El Coordinador tenía un año para habilitar la recepción de proyecciones (Art. 3-12). La plataforma **Conecta CEN** (proceso "CLTX") recibe proyecciones de 240 filas horarias (10 días × 24 h) en MWh con al menos 3 decimales | NT Art. 3-12; [GUIA] | **verificado** |
| La CNE abrió en septiembre de 2026 un proceso para modificar la NT de Coordinación y Operación (comité consultivo, primera sesión el 24-09-2026). No dice qué capítulos cambiarán | https://www.cne.cl/prensa/prensa-2026/09-septiembre-2026/cne-designa-a-integrantes-del-comite-consultivo-especial-para-la-modificacion-de-la-norma-tecnica-de-coordinacion-y-operacion-del-sistema-electrico-nacional/print/ | **verificado** |

**Hora de emisión del oficial: no verificada.** Ninguna fuente pública que encontré da una hora exacta. La norma solo la acota entre la recepción de las proyecciones de los clientes (08:00) y el inicio de la PCP (09:00 como máximo). La compuerta de las **08:00** del PLAN queda igual o un poco antes que el oficial, que además usa las proyecciones que recibe a las 08:00. Sigue siendo correcta y conservadora.

### 1.2 Lo que dicen los reportes

- **Cita textual [R-2026-06], p. 2:** *"Pronóstico o Proyección centralizada de demanda eléctrica agregada: Corresponde a la estimación anticipada del consumo del sistema. Se elabora un día antes del día a programar y considera un vector horario para los 7 días (168 horas) siguientes a modelar. Esta proyección se basa principalmente en modelos y algoritmos que consideran factores como la información histórica de demanda, distintos tipos de clientes, caracterización por tipos de días, estaciones del año y condiciones meteorológicas, tales como temperatura, precipitaciones, etc."* — **verificado**
- **Cita textual [R-2026-06], p. 2:** *"en el reporte se consideran los pronósticos utilizados en la programación de la operación a corto plazo, los cuales tienen una frecuencia diaria y poseen un horizonte de 168 horas al futuro. Para efectos de este documento, solo se evalúan las primeras 24 horas, ya que el programa posee una frecuencia de actualización diaria."* — **verificado**. Como la PCP parte a las 00:00 del día siguiente (NT Art. 2-42), las "primeras 24 horas" son las 24 horas del día D, pronosticadas en D−1.
- **Reportes con el formato antiguo (2020 a septiembre de 2024), nota al pie:** *"Fuente de datos: real (plataforma Opreal), programado (Programación Diaria del Sistema Eléctrico Nacional)"* y *"BIAS: desviación entre el valor real y el programado"* ([R-2020-12], [R-2023-12], [R-2024-06], [R-2024-09]). — **verificado**. La serie evaluada siempre fue la demanda del **programa diario (PCP)**, no una corrida intermedia.
- **Convención horaria:** horas 1 a 24. *"Bloque madrugada (1): ... entre las 00:00 y 07:59 hrs, representado por las horas 1 hasta la 8"* [R-2026-06]. La hora h cubre el intervalo (h−1, h]. — **verificado**

### 1.3 ¿La API `demanda_programada_sistema` es el pronóstico de D−1?

- [API] §5.18: los datos de demanda programada *"se extraen desde OPReal"*. Hay tres tablas: `demanda_programada_barra`, `demanda_programada_llaves` y `demanda_programada_sistema`, con los campos `fecha`, `hora` y `demanda [MWh]`. La guía describe esta última como *"El agregado global horario de la generación programada"*, lo que parece una errata (dice "generación" en una tabla de demanda). — **verificado**
- [DIC] §5.2.1.1: *"Demanda Programada ... Fuente de origen: Datos procesados desde Pronóstico centralizado de demanda."* El gráfico web se titula "Demanda Programada (PCP)" (https://www.coordinador.cl/operacion/graficos/operacion-programada/demanda-programada/). — **verificado**
- La API entrega **un solo valor por fecha y hora**, sin marca de emisión ni número de versión. **No se puede saber desde la documentación** si una reprogramación (PID) o una PCP posterior sobrescribe el valor de D. Por la definición de los reportes ("primeras 24 horas" de la PCP), lo esperable es que cada día D guarde la PCP hecha en D−1, pero esto queda **no verificado**. La prueba del PLAN (reproducir un MAPE mensual publicado) sigue siendo la forma correcta de confirmarlo.
- Las horas 25–168 del vector (D+1 a D+6) **no** aparecen en la API documentada. Solo existiría la Base de Programación de cada día (NT Art. 2-150). — **no verificado** que esté disponible de forma masiva.

---

## 2. Fórmula exacta del MAPE de los reportes

**Cita textual [R-2026-06], p. 2** (el mismo texto aparece en [R-2024-12], [R-2025-10] y [R-2025-12]):

> *"La fórmula aplicada para los cálculos de porcentaje de desviación relativa realizados en el reporte es la siguiente:*
> *Error Porcentual Absoluto = |Demanda Real SEN − Demanda Pronosticada SEN| / Demanda Real SEN \* 100*
> *donde, Demanda Real SEN: valor estimado de demanda agregada del SEN en MWh/h. Demanda Pronosticada SEN: valor estimado o proyectado de la demanda agregada del SEN en MWh/h.*
> *Posteriormente, se utiliza la información para calcular el MAPE promedio por hora, día y tipo de día.*
> *Por otro lado, el BIAS calculado en este reporte se define como: BIAS = Demanda Real SEN − Demanda Pronosticada SEN"*

- **Denominador:** la demanda real de cada hora. Es un error porcentual absoluto **horario** sobre la demanda agregada del sistema. — **verificado**
- **Agregación mensual:** el reporte no la escribe como fórmula; la llama "MAPE promedio mensual". **Comprobación propia con [R-2026-06]:** el promedio de los 30 MAPE diarios del gráfico da 69,5/30 = 2,32 %, el promedio de los 24 MAPE horarios da 55,7/24 = 2,32 %, y el reporte informa 2,3 %. Es consistente con **MAPE mensual = promedio simple de todos los errores horarios del mes (24 × número de días)**. Promediar los MAPE diarios da casi lo mismo; solo cambia en los días de cambio de hora, que tienen 23 o 25 horas. — **verificado** (aritmética mía con los números publicados)
- **Redondeo:** el MAPE mensual se publica con **un decimal**; la peor hora y el peor día, con dos. — **verificado**
- **Signo del BIAS:** BIAS = real − pronóstico, así que un valor positivo significa que el oficial **subestimó**. En [R-2021-12], [R-2022-06] y [R-2022-12] la nota del histograma dice "Programado – Real", al revés que el resto. — **verificado** (es una errata o un cambio temporal de convención)

**Índices de la norma (distintos de los reportes), NT Art. 2-145, Tabla 7:**

- Error agregado horario: EA_i = (Σ_c d_est(i,c) − Σ_c d_real(i,c)) / DMAX
- RMSE = √( Σ EA_i² / (n·Δ) ); MAE = Σ |EA_i| / (n·Δ); BIAS = Σ EA_i / (n·Δ)
- DMAX es la *"demanda máxima horaria en MW del periodo a analizar"*, n el número de horas evaluadas y Δ el número de datos por hora. Los valores se miden con al menos 3 decimales.
- Están normalizados por la **demanda máxima del período, no por la demanda de cada hora**, y el BIAS tiene signo **estimado − real**, opuesto al de los reportes. — **verificado**
- La NT obliga a incluir estos índices en el **Informe Mensual** y a publicar los datos para calcularlos (Arts. 2-146 y 2-160). **No encontré** ese informe con RMSE/MAE/BIAS del pronóstico centralizado. — **no verificado**

Para los clientes (Art. 2-142, Tabla 6) se usan los mismos tres índices, normalizados por el consumo máximo horario del cliente, y el Coordinador debe publicar un ranking de calidad por MAE. — **verificado**

---

## 3. Reportes mensuales 2020–2026

### 3.1 Índice y patrones de URL

- Página índice: https://www.coordinador.cl/mercados/documentos/pronostico-centralizado-de-generacion-y-demanda-2/pronostico-centralizado-de-demanda/reportes-mensuales-de-desempeno/ — tiene una subcarpeta por año: `.../reportes-mensuales-de-desempeno/AAAA-reportes-mensuales-de-desempeno`. — **verificado**
- El patrón del nombre de archivo cambia de un año a otro (no conviene construir URL; hay que leerlas del índice). Todos están bajo `https://www.coordinador.cl/wp-content/uploads/<año>/<mes de subida>/`:
  - 2020–2021: `Reporte-demanda-<Mes>-<AAAA>.pdf`
  - 2022: `reporte-de-demanda-<Mes>-2022(-n).pdf` o `Reporte-de-desempeno-<Mes>-2022.pdf`
  - 2023: `reporte-de-desempeno-<Mes>-2023(_v2).pdf` (el de diciembre de 2023 quedó en la carpeta `2023/01/`, aunque se publicó el 10-01-2024)
  - 2024 (enero–septiembre): `Reporte-de-desempeno-<Mes>-2024.pdf` / `reporte-de-desempeno-<Mes>2024.pdf`
  - Octubre de 2024 a abril de 2025: `Reporte_mensual_demanda_AAAAMM.pdf`
  - Mayo de 2025 en adelante: `Reporte_mensual_demanda_<Mmm>.pdf` (Ene, Feb, mar2, Apr, May, jun, Jul, Ago, Sep, Oct, Nov, Dic)
- **Existen 78 reportes**: los 12 meses de 2020 a 2025 y enero a junio de 2026. **El último publicado es junio de 2026** (publicado el 14-07-2026). Probé las URL esperables de julio a noviembre de 2026 y todas dieron 404, así que hay un atraso de unos 5 meses. — **verificado** (índice y pruebas del 13-12-2026)

### 3.2 Formato

- **Hasta septiembre de 2024:** una sola página, una ficha con una tabla de 13 meses de MAPE, gráficos del MAPE diario, horario y por día de la semana, un histograma y una tabla de BIAS mínimo, máximo y promedio de los últimos 6 meses. No hay texto sobre el peor día ni sus causas.
- **Desde octubre de 2024:** unas 9 páginas exportadas de Power BI, con introducción y fórmulas, histograma, MAPE horario, cajas por bloque (madrugada 1–8, diurno 9–18, nocturno 19–24), MAPE diario, MAPE por día de la semana, perfiles por tipo de día y un anexo con la **tabla de los últimos 13 meses** y la máxima demanda semanal. El texto nombra la peor hora y el peor y mejor día, con su causa.
- Los PDF **tienen capa de texto**: `pdftotext` extrae las tablas de 13 meses y las etiquetas de las barras sin necesidad de OCR. — **verificado**
- **Consecuencia:** leyendo un reporte cada 12 meses ya se obtiene la serie mensual completa. Leí 15 reportes; están en la tabla 3.4.

### 3.3 Reportes leídos (URL)

| Reporte | URL |
|---|---|
| R-2020-01 | https://www.coordinador.cl/wp-content/uploads/2020/07/Reporte-demanda-Enero-2020.pdf |
| R-2020-12 | https://www.coordinador.cl/wp-content/uploads/2021/01/Reporte-demanda-Diciembre-2020.pdf |
| R-2021-06 | https://www.coordinador.cl/wp-content/uploads/2021/08/Reporte-demanda-Junio-2021.pdf |
| R-2021-12 | https://www.coordinador.cl/wp-content/uploads/2022/01/Reporte-demanda-Diciembre-2021.pdf |
| R-2022-06 | https://www.coordinador.cl/wp-content/uploads/2022/08/reporte-de-demanda-Junio-2022.pdf |
| R-2022-12 | https://www.coordinador.cl/wp-content/uploads/2023/01/reporte-de-desempeno-Diciembre-2022.pdf |
| R-2023-06 | https://www.coordinador.cl/wp-content/uploads/2023/07/reporte-de-desempeno-Junio-2023_v2.pdf |
| R-2023-12 | https://www.coordinador.cl/wp-content/uploads/2023/01/reporte-de-desempeno-Diciembre-2023_v2.pdf |
| R-2024-06 | https://www.coordinador.cl/wp-content/uploads/2024/07/Reporte-de-desempeno-Junio-2024.pdf |
| R-2024-09 | https://www.coordinador.cl/wp-content/uploads/2024/10/Reporte-de-desempeno-Septiembre-2024.pdf |
| R-2024-10 | https://www.coordinador.cl/wp-content/uploads/2025/02/Reporte_mensual_demanda_202410.pdf |
| R-2024-12 | https://www.coordinador.cl/wp-content/uploads/2025/03/Reporte_mensual_demanda_202412.pdf |
| R-2025-10 | https://www.coordinador.cl/wp-content/uploads/2025/11/Reporte_mensual_demanda_Oct.pdf |
| R-2025-11 | https://www.coordinador.cl/wp-content/uploads/2026/01/Reporte_mensual_demanda_Nov.pdf |
| R-2025-12 | https://www.coordinador.cl/wp-content/uploads/2026/01/Reporte_mensual_demanda_Dic.pdf |
| R-2026-01 | https://www.coordinador.cl/wp-content/uploads/2026/02/Reporte_mensual_demanda_Ene.pdf |
| R-2026-03 | https://www.coordinador.cl/wp-content/uploads/2026/04/Reporte_mensual_demanda_mar2.pdf |
| R-2026-05 | https://www.coordinador.cl/wp-content/uploads/2026/06/Reporte_mensual_demanda_May.pdf |
| R-2026-06 | https://www.coordinador.cl/wp-content/uploads/2026/07/Reporte_mensual_demanda_jun.pdf |

Las URL de los otros 59 reportes están en las páginas índice de cada año (por ejemplo, `.../2025-reportes-mensuales-de-desempeno`).

### 3.4 MAPE mensual oficial, enero de 2020 a junio de 2026 (%)

Cada valor sale de las tablas de 13 meses de los reportes. Todos los meses aparecen en **al menos dos reportes** con el mismo valor, salvo enero a mayo de 2020 y junio de 2026 (una sola fuente). — **verificado**

| Año | Ene | Feb | Mar | Abr | May | Jun | Jul | Ago | Sep | Oct | Nov | Dic | Promedio simple |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2020 | 2,0 | 2,0 | 2,3 | 2,2 | 2,2 | 2,7 | 3,4 | 2,2 | 2,3 | 1,6 | 1,3 | 1,5 | 2,14 (el reporte informa **2,1** anual) |
| 2021 | 3,0 | 2,2 | 2,6 | 2,0 | 1,7 | 2,2 | 1,9 | 2,8 | 3,5 | 1,7 | 2,5 | 2,0 | 2,34 |
| 2022 | 2,6 | 1,8 | 2,0 | 2,8 | 2,6 | 2,3 | 2,5 | 2,3 | 2,4 | 1,7 | 1,6 | 1,6 | 2,18 |
| 2023 | 1,8 | 1,6 | 1,6 | 2,6 | 2,1 | 2,8 | 2,5 | 2,3 | 2,7 | 2,1 | 1,7 | 2,0 | 2,15 |
| 2024 | 2,4 | 1,7 | 1,7 | 2,0 | 2,0 | 2,7 | 2,8 | 3,8 | 2,5 | 2,1 | 1,6 | 1,9 | 2,27 |
| 2025 | 1,9 | 2,1 | 2,4 | 2,0 | 2,2 | 2,5 | 3,1 | 3,3 | 3,1 | **4,3** | 2,6 | 2,4 | 2,66 |
| 2026 | 2,5 | 2,4 | 1,8 | 2,2 | 2,8 | 2,3 | — | — | — | — | — | — | 2,33 (6 meses) |

Fuentes de cada fila: 2020 → [R-2020-12] y [R-2021-06]; 2021 → [R-2021-06], [R-2021-12] y [R-2022-06]; 2022 → [R-2022-06], [R-2022-12] y [R-2023-06]; 2023 → [R-2023-06], [R-2023-12] y [R-2024-06]; 2024 → [R-2024-06], [R-2024-12] y [R-2025-10]; 2025 → [R-2025-10], [R-2025-12] y [R-2026-06]; 2026 → [R-2026-06]. Los promedios simples de la última columna son cálculo mío.

Lectura:
- Rango 2020–2026: **1,3 % (noviembre de 2020) a 4,3 % (octubre de 2025)**. Sin octubre de 2025, el máximo es 3,8 % (agosto de 2024), y hay otros meses altos: 3,5 % (septiembre de 2021) y 3,4 % (julio de 2020). — **contradice el PLAN** (B.0 y B.1.5 dicen "1,9 % a 3,8 %").
- El promedio anual simple estuvo entre 2,1 % y 2,3 % en 2020–2024 y subió a 2,66 % en 2025 (con octubre incluido). "Ronda 2,5 %" (B.10) **sobrestima** al oficial de 2020–2024: la vara real está más cerca de **2,2–2,3 %**. — **contradice el PLAN**
- Los valores de B.1.5 que pude contrastar coinciden: diciembre de 2024 1,9 (diciembre de 2023: 2,0), enero de 2026 2,5 (enero de 2025: 1,9), mayo de 2026 2,8 (mayo de 2025: 2,2), junio de 2025 2,5 (junio de 2024: 2,7), junio de 2026 2,3, julio de 2025 3,1 (julio de 2024: 2,8), agosto de 2025 3,3 (agosto de 2024: 3,8) y septiembre de 2025 3,1 (septiembre de 2024: 2,5). — **verificado**

### 3.5 Peor hora y peor y mejor día (solo reportes con el formato nuevo que leí)

| Mes | MAPE | Peor hora (MAPE) | Peor día (MAPE) y causa declarada | Mejor día | Fuente |
|---|---|---|---|---|---|
| Oct 2024 | 2,1 | 12 h (2,58 %) | Mié 9 (4,28 %): sobreestimó todo el día por cambios abruptos de temperatura | Jue 17 (0,89 %) | [R-2024-10] |
| Dic 2024 | 1,9 | 15 h (2,28 %) | Dom 8 (4,17 %): subestimó por variaciones abruptas de temperatura | Sáb 21 (0,76 %) | [R-2024-12] |
| Oct 2025 | **4,3** | 17 h (6,09 %) | Sáb 4 (7,88 %): diferencia entre la **antigua y la nueva formulación de la demanda real** (sin carga de almacenamiento, desde el 7 de octubre) más una **falla de medición de flujo en S/E Charrúa 500 kV** | Jue 30 (2,26 %) | [R-2025-10] |
| Nov 2025 | 2,6 | 3 h (3,45 %) | Dom 16 (5,34 %): la mínima cayó a 9 °C tras las lluvias del día 15. La madrugada se subestimó entre el 14 y el 26 (demanda mínima unos 300 MW más alta) | Mar 11 (1,00 %) | [R-2025-11] |
| Dic 2025 | 2,4 | 19 h (3,83 %) | Lun 8 (8,59 %): feriado (8 de diciembre) que se comportó "más a la de un día irrenunciable"; subestimó | Sáb 20 (0,80 %) | [R-2025-12] |
| Ene 2026 | 2,5 | 12 h (3,46 %) | Lun 5 (5,04 %): sobreestimó con una máxima de 22 °C | Jue 22 (0,85 %) | [R-2026-01] |
| Mar 2026 | 1,8 | 12 h (2,30 %) | Mar 17 (3,92 %): la máxima promedio bajó de 30,8 a 26,6 °C en **Quinta Normal ("estación meteorológica ... utilizada de referencia")** | Jue 19 (1,05 %) | [R-2026-03] |
| May 2026 | 2,8 | 24 h (3,22 %) | Jue 21 (8,37 %): feriado con la máxima y la media más bajas de mayo en dos décadas | — | [R-2026-05] |
| Jun 2026 | 2,3 | 12 h (2,87 %) | Mié 10 (4,76 %): máxima de 9 °C, unos +1.000 MW de consumo; subestimó | Sáb 20 (0,74 %) | [R-2026-06] |

Todo lo anterior está **verificado** en el texto de cada reporte. Los reportes con el formato antiguo (2020 a septiembre de 2024) solo muestran la peor hora y el peor día en gráficos, sin la causa. Completar `mape_oficial.csv` para esos meses exige leer las etiquetas de las barras con `pdftotext`; es factible, pero no lo hice. No volví a verificar las filas de B.1.5 de marzo de 2025 (24 h, 3,07 %), junio de 2025 (5,83 %, limitación de transmisión), julio, agosto y septiembre de 2025.

### 3.6 Erratas encontradas

1. **"de noviembre" en el mejor día** de meses que no son noviembre: diciembre de 2025 ("sábado 20 de noviembre"), enero de 2026 ("jueves 22 de noviembre"), marzo de 2026 ("jueves 19 de noviembre") y junio de 2026 ("sábado 20 de noviembre"). Es texto heredado de una plantilla. — **verificado**
2. [R-2026-06], anexo: *"el MAPE promedio mensual correspondiente a junio del año pasado es menor al registrado en el mismo mes de este año"*, pero la tabla da 2,5 (2025) y 2,3 (2026). Es al revés. — **verificado**
3. [R-2026-06]: el histograma tiene el filtro de fechas "01-03-2026 – 30-06-2026" y el gráfico del bloque nocturno "01-01-2026 – 30-06-2026". Sin embargo, el histograma suma 720 horas, es decir, solo junio. El rótulo está mal. — **verificado**
4. El signo del BIAS se invierte en las notas de 2021-12, 2022-06 y 2022-12 ("Programado – Real"). — **verificado**
5. [API] describe `demanda_programada_sistema` como "agregado global horario de la generación programada". — **verificado**
6. El PDF de diciembre de 2023 está en la carpeta de subida `2023/01/`. — **verificado**
7. **El valor de octubre de 2025 (4,3 %) mezcla dos definiciones de demanda real y una falla de medición.** Los reportes posteriores lo siguen mostrando sin recalcular. No sirve como referencia del desempeño del modelo. — **verificado**

---

## 4. Cambios de metodología, clientes, baterías y solar

- **Baterías: sí aparecen en los reportes.** El PLAN dice (B.1.4) que no se mencionan "ni una sola vez", y eso **contradice el PLAN**. [R-2025-10], p. 3: *"se corrige la formulación del dato real de consumo quitando la carga de Sistemas de Almacenamiento Eléctrico (SAE) para efectos de la programación"*. P. 4: *"La desviación en el horario solar es debido a una estimación errónea de la demanda agregada real, producto de la consideración de los retiros registrados de SAE, tanto desde la red como desde la componente de generación de centrales con almacenamiento"*. Bloque diurno: *"una fuerte incidencia del consumo del SEN asociado a la carga de BESS en el horario solar el cual ha incrementado vertiginosamente a lo largo del año 2025"*. La nueva formulación rige **desde el 7 de octubre de 2025** y se aplicó plenamente desde el día 8. — **verificado**
  - **Respuesta a la "pregunta crítica" de B.1.4:** **hasta el 6 de octubre de 2025, la "demanda real" de los reportes incluía la carga de las baterías como consumo; desde el 7 de octubre de 2025 se excluye.** — **verificado** para la serie de los reportes. **No verificado** si `demanda_sistema_real` de la API cambió de la misma forma ni si se recalculó hacia atrás. Tiene que comprobarse con los datos (por ejemplo, un salto en el nivel del mediodía alrededor del 7 de octubre de 2025).
  - [R-2025-10] también reporta un desfase de sincronía de 9 y 4 horas en las mediciones de respaldo de S/E Ancoa, corregido a comienzos de noviembre de 2025. Es otro **artefacto de medición** que hay que limpiar en octubre de 2025. — **verificado**
- **Solar distribuido / net billing:** no lo encontré mencionado en los reportes que leí. Los bloques horarios se definen según la inyección solar centralizada ("comienzo/fin de inyección de centrales solares"). — **verificado** que no aparece en esos 15 reportes; **no verificado** en los otros 63.
- **Ajustes al modelo:** [R-2026-05]: *"Se incluye ese registro como data representativa histórica y se evalúan mejoras en el modelo para representar días atípicos"*. [R-2025-10] habla de una nueva "formulación" de la demanda real, no del modelo. No encontré un anuncio formal de cambio de metodología en 2024–2026 ni el Informe Anual que la NT exige (Art. 2-143). — **verificado** que existe la mención; **no verificado** que haya cambios de modelo documentados.
- **Proyecciones de los clientes:** la NT las exige (Arts. 2-140 y 2-141) y Conecta CEN las recibe desde 2026 [GUIA]. Que se usen para el pronóstico centralizado está en el texto normativo (Arts. 2-143 g y 2-144). Los reportes no mencionan cuánto pesan. **No encontré publicadas** las proyecciones de los clientes ni el ranking por MAE que la NT ordena publicar (Art. 2-146). — **no verificado**
- **Clima de referencia:** [R-2026-03] nombra a **Quinta Normal** como "estación meteorológica ... utilizada de referencia". — **verificado**. Para el PLAN es una señal útil: el oficial podría depender mucho de Santiago.
- **Pronóstico Centralizado de Generación (ERNC):** existe. La NT lo regula (Arts. 2-73 a 2-75: uso en la programación, base de datos con la fecha y hora de cada pronóstico, estudio externo cada 4 años). El Coordinador tiene una sección con carpetas de 2019 a 2025 y una "Descripción pronóstico centralizado": https://www.coordinador.cl/mercados/documentos/pronostico-centralizado-de-generacion-y-demanda-2/pronostico-centralizado-de-generacion — **verificado** (no leí su contenido; no es el foco).
- **Demanda real sujeta a revisión:** [R-2026-06] y [R-2025-12]: *"estos datos están sujetos a ajustes futuros según el balance físico final elaborado por el equipo de Transferencias"*. — **verificado**

---

## Qué cambia en el plan

1. **B.0, B.1.5 y la tabla de §0.1 — rango de la vara:** cambiar "1,9 % a 3,8 %" por **"1,3 % a 4,3 % (2020–2026); 1,6–3,8 % sin octubre de 2025, que es un artefacto"**. Agregar la tabla completa de la sección 3.4 a `data/reference/mape_oficial.csv`; ya cubre 78 meses.
2. **B.10 y B.1.5, punto 1 — "el oficial ronda 2,5 % anual":** cambiar a **"~2,2 % en 2020–2024 y 2,66 % en 2025"**. Los criterios Plata y Oro deben compararse año contra año, no contra 2,5 %.
3. **B.1.4, punto 2 (baterías):** borrar "los reportes no mencionan baterías ni una sola vez". Escribir: *"Hasta el 6-10-2025 la demanda real de los reportes incluía la carga de los SAE; desde el 7-10-2025 se excluye (R-2025-10)."* Agregar a B.5 dos tareas: (a) detectar el quiebre del 7-10-2025 en `demanda_sistema_real` y decidir si se reconstruye la serie histórica sin carga de baterías (por ejemplo, restando los retiros de SAE si se pueden obtener); (b) marcar octubre de 2025 (falla en Charrúa y desfase en Ancoa) como período contaminado para entrenar y evaluar.
4. **B.1.5, punto 3:** la hipótesis "peor hora al mediodía por baterías" tiene ahora una fuente parcial: el propio oficial atribuye el error solar de octubre de 2025 a la carga de las baterías. Hay que citarla y separar lo que es hipótesis propia.
5. **B.8 — MAPE "con la misma fórmula del reporte":** fijarla así: `MAPE_mes = mean_h(|real_h − pron_h| / real_h) × 100` sobre todas las horas del mes; denominador = real horario; horas 1–24 con la hora h = (h−1, h]; redondeo a un decimal para comparar; BIAS = real − pronóstico. Informar además MAE, RMSE y BIAS normalizados por la demanda máxima del período (NT Art. 2-145), con el signo **estimado − real**.
6. **B.10, Bronce:** el umbral de 0,2 puntos es exigente porque la demanda real se revisa (balance físico) y el oficial redondea a un decimal. Sugiero exigirlo solo en meses "limpios" (excluir octubre de 2025 y comparar antes y después del 7-10-2025 por separado) y aceptar una diferencia de 0,1–0,2 como coincidencia.
7. **B.4.1, pregunta 1 (`demanda_programada_sistema`):** dejar escrito que la documentación **no** resuelve si una PID sobrescribe la PCP; la reproducción del MAPE es la prueba. Usar como meses de control, además de diciembre de 2024 (1,9) y agosto de 2025 (3,3), uno antiguo (por ejemplo, noviembre de 2020: 1,3) y uno posterior al cambio de formulación (por ejemplo, marzo de 2026: 1,8).
8. **B.1.2, compuerta:** se mantiene a las **08:00**. Agregar que la hora exacta de emisión del oficial **no es pública**: la norma solo la sitúa después de las 08:00 (proyecciones de los clientes) y antes de las 09:00 (inicio de la PCP).
9. **B.1.5, punto 6, y tarea B3:** el último reporte sigue siendo **junio de 2026**; no existen julio a noviembre de 2026 (404 al 13-12-2026). La tarea B3 se acorta: con la tabla de 13 meses en texto basta leer un reporte por año para los MAPE. Leer los 78 solo hace falta para la peor hora y el peor día. En los reportes anteriores a octubre de 2024 la causa del peor día no viene escrita.
10. **B.6, clima:** dar prioridad a **Quinta Normal** como estación de referencia, porque es la que el oficial declara usar.
11. **B.4.1, fila 14:** reemplazar "PDF por año" por los patrones de URL de la sección 3.1 y anotar que los PDF tienen texto extraíble (`pdftotext`, sin OCR).
12. **§0.1 (indicadores oficiales):** precisar que los índices de la NT se normalizan por la **demanda máxima del período** y que la NT obliga a publicarlos en el Informe Mensual. Queda pendiente encontrar ese informe y las proyecciones de los clientes (Art. 2-146), que podrían ser una fuente de datos.
