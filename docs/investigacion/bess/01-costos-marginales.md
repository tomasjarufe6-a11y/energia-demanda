# 01 — Costos marginales: dónde, con qué resolución, qué barras y desde cuándo

Proyecto C (optimizador de baterías). Fecha de consulta de todas las fuentes web y de las llamadas: **2026-12-15**.

Método:
- **22 llamadas** reales a `https://sipub.api.coordinador.cl`, más **4 reintentos automáticos** por respuestas 403. En total, 26 solicitudes, separadas por al menos 6 s y con la clave enmascarada.
- Lectura de la guía oficial del SIP v2.0, de la Norma Técnica de Programación de la Operación (marzo de 2025), de una presentación del CEN de agosto de 2024 y de páginas web del CEN, de Energía Abierta y de prensa.
- Las respuestas crudas quedaron en el scratchpad de la sesión, fuera del repo, y no se commitean.

Estados de cada afirmación:
- **verificado**: lo medí con una llamada o lo leí en una fuente primaria.
- **no verificado**: es una inferencia o viene de una fuente secundaria.
- **contradice el plan**: choca con lo que el repo o el plan daban por cierto.

## Resumen

1. **El CMg real existe en dos regímenes que no se pueden mezclar sin más:**
   - **Horario hasta el 2024-07-14**, en el recurso v2 `costos_marginales_reales`. Tiene datos en 2018 y 2022.
   - **Cada 15 minutos desde el 2024-07-15**, en `costo-marginal-real/v4`. Son unas 1.656 barras × 96 cuartos, cerca de 159.000 filas por día.
2. **El CMg programado histórico existe**, en el recurso v2 `costo_marginal_programado`:
   - Es horario, en USD/MWh, y cubre unas 218–277 "llaves" de barra.
   - Tiene datos desde 2018-01-02 hasta al menos 2025-12-15. Está vacío en 2026-05-12 y 2026-12-16, así que se congeló como el resto de v2.
   - Las rutas nuevas `costo-marginal-programado/v3|v4` no funcionan.
   - Por norma, la PCP se publica **a más tardar a las 18:00 de D−1**, o sea, **después de las 08:00**.
3. **El filtro por barra no funciona en v2.** El parámetro `barra` se ignora, así que cada llamada trae el día completo de todas las barras. Por eso el costo en llamadas depende de las filas por día, no de cuántas barras se quieran.
4. **El CMg sí toca 0.** No encontré norma que fije un piso. En las 5.000 filas medidas el mínimo es 0,0 y no hay negativos. En noviembre de 2026 el CMg ≤ 5 USD/MWh ocurre más del 60 % del tiempo en el norte y el centro.

## 1. Recursos de la API

### 1.1 Tabla de recursos

| Recurso | Ruta exacta y parámetros | Campos | Resolución y unidades | Cobertura medida | Filas/día | Estado |
|---|---|---|---|---|---|---|
| CMg real (régimen antiguo) | `GET /api/v2/recursos/costos_marginales_reales/?fecha=AAAA-MM-DD&limit=N&offset=M&user_key=…` | `fecha`, `hora` (1–24), `costo_en_dolares` [USD/MWh], `costo_en_pesos` [CLP/kWh], `barra` (id numérico de Infotécnica), `barra_referencia` (519 = Quillota 220) | Horaria | 2018-01-02: 23.640 filas (985 barras). 2022-01-02: 28.680 filas (1.195 barras). **Vacío** el 2025-01-15, 2025-06-15, 2026-05-12 y 2026-11-20 | 23.640–28.680 | **verificado** (llamadas 2026-12-15) |
| CMg real (régimen nuevo, definitivo) | `GET /costo-marginal-real/v4/findByDate?startDate=D&endDate=D&page=P&limit=N&user_key=…` (página desde 0) | `id_info`, `barra_info`, `barra_transf`, `fecha`, `hra` (0–23), `min` (0/15/30/45), `cmg_clp_kwh_`, `cmg_usd_mwh_`, `version`, `fecha_hora`, `fecha_minuto` | **15 minutos**. Unidades: USD/MWh y CLP/kWh | 2026-11-25 con `version = "REAL-DEF"` y `totalPages = 32` con `limit = 5000`, o sea, 155.001–160.000 filas. Las 5.000 filas de la página 0 son la hora 0: 1.656 barras × 3 cuartos y parte del cuarto `min = 45` | ≈ 159.000 | **verificado** |
| CMg en línea | `GET /costo-marginal-online/v4/findByDate?…` (misma forma) | Los mismos campos, con `version = "EN LINEA"` | 15 minutos | 2026-12-14, consultado el 2026-12-15: `totalPages = 53.056` con `limit = 3`, o sea, unas 159.168 filas | ≈ 159.000 | **verificado** |
| CMg programado (histórico) | `GET /api/v2/recursos/costo_marginal_programado/?fecha=AAAA-MM-DD&limit=N&user_key=…` | `llave_id`, `fecha`, `hora` (1–24), `costo` [USD/MWh] | Horaria | 2018-01-02: 6.648 filas (277 llaves). 2025-06-15: 5.232. 2025-12-15: 5.784. **Vacío** el 2026-05-12 y el 2026-12-16 | 5.200–6.650 | **verificado** |
| Llaves del programado | `GET /api/v2/recursos/costo_marginal_llaves/?llave_id=K` | `llave_id`, `llave_nombre_natural`, `barra` | — | `8803` corresponde a `prog-sen-cmg-ajahuel110` y a la barra 454 (A. Jahuel 110 en v4) | — | **verificado**. Sin `llave_id` responde **400**, así que no se puede listar todo de una vez |
| CMg programado (ruta nueva) | `/costo-marginal-programado/v3/findAll` | — | — | Responde **500** | — | **verificado** (no funciona) |
| CMg programado (rutas por fecha) | `/costo-marginal-programado/v3/findByDate` y `/costo-marginal-programado/v4/findByDate` | — | — | Responden **404** | — | **verificado** (no existen) |
| CMg real v3 (documentado) | `/costos-marginales-reales/v3/findByDate` (campos `cmg_mills_kwh_`, `version` "REAL-DEF", `tipo` "DEFINITIVO") | — | — | No lo probé | — | **no verificado** |
| CMg proyectado (mensual, largo plazo) | `/costo-marginal-proyectado/v3/findAll`; v2 `costos_marginales_esperados` (`mes`, `nombre_barra`, `cmg_proyectado`) | — | Mensual, por escenario | No lo probé | — | **no verificado**. No sirve para operar una batería día a día |

Fuente de la documentación: [Guía SIP v2.0](https://www.coordinador.cl/wp-content/uploads/2023/11/Uso_Api_SIP__Sistema_Informacion_Publica_-v2.0.pdf):
- pp. 13–14: ejemplo de `costos_marginales_reales` con `fecha=2018-01-31` y `count 23976`.
- pp. 30–32: programado y llaves.
- pp. 32–35: reales v2 y v3, programado v3 y proyectado.

### 1.2 Detalles de los recursos

- **Ids de barra comunes a v2 y v4.** En v2 la columna `barra_referencia` vale 519, y en v4 `id_info = 519` es "BA S/E QUILLOTA 220KV BP1-1" (`QUILLOTA______220`). La llave 8803 apunta a la barra 454, que en v4 es A. Jahuel 110. **verificado** en esos dos casos. Que valga para todos los ids es **no verificado**.
- **El filtro por barra no funciona en v2.** Con `fecha=2018-01-02&barra=7` el `count` siguió en 23.640. **verificado**.
- **No probé si v4 acepta un filtro por barra** (por ejemplo `barra_transf` o `id_info`). **no verificado**.
- **La paginación de v4 falla con `limit = 5000`.** La página 0 respondió 200, pero las páginas 15 y 16 de 2026-11-25 respondieron **404**, dos veces. No sé si es un error transitorio, ya visto en `docs/fuentes.md`, o un límite de offset. **no verificado**, y hay que aclararlo antes de planear descargas v4.
- **Conversión CLP/USD.** La razón `costo_en_pesos / costo_en_dolares × 1000` da el tipo de cambio implícito:

  | Fecha | Tipo de cambio implícito (CLP/USD) | Estado |
  |---|---|---|
  | 2018-01-02 | 614,8 | **verificado** (cálculo propio) |
  | 2022-01-02 | 850 | **verificado** (cálculo propio) |
  | 2026-11-25 y 2026-12-14 (v4) | ≈ 1.018–1.029 | Cálculo **verificado**. Que ese sea el dólar observado usado: **no verificado** |

- **Corrección a `docs/fuentes.md`.** Ahí dice "~15.300–15.900 filas/día" para `costo-marginal-real/v4`. Eso era `totalPages` con el tamaño de página por defecto, que es 10. Lo real son **unas 153.000–159.000 filas por día**. **contradice el plan**, en la cifra que estaba en `docs/fuentes.md`.

### 1.3 Resolución: cuándo cambió

- **Desde el 15 de julio de 2024** el CMg se calcula cada 15 minutos con la "plataforma de CMg real", que produce dos series:
  - "Costos Marginales en Línea, calculados 15 minutos después de la operación".
  - "Costos Marginales Reales", los que se usan para el balance.

  Fuente: [CEN, presentación "Proceso de Programación Intra-diaria / Balances", agosto 2024](https://www.coordinador.cl/wp-content/uploads/2024/08/02-PID-BALANCES.pdf), lámina "COSTO MARGINAL 15 MIN". **verificado**.
- La página del CEN dice: "Costos publicados a partir del 15 de julio de 2024" se usan en los balances, y la serie "Costo Marginal Real (Histórico)" llega hasta el 14-07-2024. Fuentes: [Costos marginales](https://www.coordinador.cl/costos-marginales/) y [Costo Marginal Real (Nuevo)](https://www.coordinador.cl/mercados/documentos/transferencias-economicas/costo-marginal-real/). **verificado**.
- La NT define el "Periodo de Cálculo" como un "periodo consecutivo de 15 minutos". El CMg en línea "se determina a más tardar quince minutos después de finalizado el Periodo de Cálculo". Fuente: [NT de Coordinación y Operación, Capítulo de Programación de la Operación, marzo 2025](https://www.cne.cl/wp-content/uploads/2025/04/2025.03-PROGRAMACION-DE-LA-OPERACION.pdf), definiciones 17 y 34. **verificado**.
- **El último día con datos en v2 `costos_marginales_reales`** está entre 2022-01-02, que tiene datos, y 2025-01-15, que está vacío. Por la web, lo esperable es el 2024-07-14. **no verificado** con la API, porque se acabó el presupuesto de llamadas.
- **El inicio de v4 `costo-marginal-real`:**
  - `docs/fuentes.md` midió que hay datos el 2025-10-15 y que no los hay el 2024-06-15. Lo segundo es coherente con que el régimen nuevo parte el 2024-07-15.
  - No está medido si v4 tiene datos del 2024-07-15 al 2025-10-14. **no verificado**: es el hueco que hay que medir primero.
  - Si falta, se cubre con la descarga web (§3).

### 1.4 Retraso de publicación, versiones provisorias y definitivas

- **Plazos según el CEN.** La lámina del CEN muestra esta secuencia:

  | Día | Hito |
  |---|---|
  | n−1 | Programación diaria |
  | n | CMg en línea |
  | n+1 | CMg real para observaciones |
  | n+4 | Fin de las observaciones |
  | n+6 | CMg real definitivo |

  Fuente: la [presentación de agosto 2024](https://www.coordinador.cl/wp-content/uploads/2024/08/02-PID-BALANCES.pdf). **verificado** como plan del CEN en 2024.
- **Versiones en la web.** La descarga web distingue "P" (Preliminar) y "R" (Real, definitivo). Fuente: [Costos marginales](https://www.coordinador.cl/costos-marginales/). **verificado**.
- **Retraso medido en la API (`docs/fuentes.md`, 2026-12-13).** `costo-marginal-real/v4` tenía el 2026-11-25 y no tenía del 2026-12-05 en adelante, o sea, un retraso de 8 a 18 días. La fila del 2026-11-25 viene con `version = "REAL-DEF"`. Hoy, 2026-12-15, `costo-marginal-online/v4` ya tiene el 2026-12-14 completo, o sea, D+1. **verificado**.
- **Consecuencia para el backtest:** usar la versión **REAL-DEF**. Para una demo en tiempo casi real, se puede usar `costo-marginal-online` y marcarlo como provisorio.

### 1.5 Presupuesto de llamadas para ~10 barras, de 2018 a hoy

En ninguna de las dos rutas se puede filtrar por barra (en v4 no está probado), así que se paga el día completo.

| Tramo | Días | Filas/día | Llamadas/día | Total de llamadas | Horas a 56 llamadas/h |
|---|---|---|---|---|---|
| v2 horario, 2018-01-01 a 2024-07-14 | ≈ 2.387 | 24–29 mil | 1 si `limit` ≥ 30.000 funciona (**no verificado**); 5–6 con `limit = 5000` | 2.400 a 14.300 | 43 a 255 |
| v4 cada 15 minutos, 2024-07-15 a 2026-12 | ≈ 880 | ≈ 159 mil | 32 con `limit = 5000` | ≈ 28.000 | ≈ 500 |

- **Además**, v4 pesa unos 30 MB de JSON por día, y las páginas altas dieron 404.
- **Conclusión:** bajar CMg cada 15 minutos por la API es caro y probablemente sería "extracción masiva" en el sentido de los términos (§6). **Para 10 barras conviene la descarga web por "Año y Barra"** (§3): unos 10 × 3 = 30 archivos para 2024–2026, más los de 2018–2024 si la web los ofrece. Eso o pedir autorización.
- **El programado v2**, con unas 5–7 mil filas por día, cabe en 1–2 llamadas por día: unas 2.900 × 1,5 ≈ **4.400 llamadas** para 2018-01 a 2026-05. Son unas 80 h a 56 llamadas/h. **no verificado** el `limit` máximo.

## 2. CMg programado del día siguiente

| Afirmación | Fuente | Estado |
|---|---|---|
| La NT lo define como el costo marginal "determinado en el proceso de la Programación de la Operación", en USD/MWh (definición 16). | [NT PO 2025](https://www.cne.cl/wp-content/uploads/2025/04/2025.03-PROGRAMACION-DE-LA-OPERACION.pdf) | **verificado** |
| La PCP se modela a diario y su elaboración debe iniciarse "a más tardar, a las 09:00 horas de cada día" (art. 2-41). Su horizonte es de al menos una semana desde las 00:00 del día siguiente, con **resolución horaria** el primer y segundo día y 5 bloques diarios después (art. 2-42). | misma | **verificado** |
| Los resultados de la PCP incluyen el "Costo Marginal Programado en cada una de las barras del modelo" (art. 2-46 d). Se publican "a más tardar a las 18:00 horas del día de modelación de la etapa PCP" y pueden publicarse después si se justifica (art. 2-47). Por lo tanto, **está disponible después de las 08:00 de D−1**: entre las 09:00 y las 18:00 o más tarde. | misma | **verificado** (norma). **contradice el plan** si el plan supone tenerlo antes de las 08:00 |
| La PID (intradiaria) también publica CMg programado (art. 2-50 d) y existe desde el 15-07-2024. Es decir, el programado puede reemitirse durante el día N. | misma; [PID 2024](https://www.coordinador.cl/wp-content/uploads/2024/08/02-PID-BALANCES.pdf) | **verificado** |
| Un informe de la GIZ de 2019 dice que la PCP se emite aproximadamente entre las 17:00 y las 20:00. | [GIZ 2019](https://energia.gob.cl/sites/default/files/2019_giz_estudio_flexibilidad.pdf), citado por un buscador | **no verificado** (no lo leí) |
| Web: el gráfico "Costo Marginal Programado" (beta) exporta en CSV. | [CEN](https://www.coordinador.cl/operacion/graficos/operacion-programada/costo-marginal-programado) | **verificado** que existe. Rango y filtros: **no verificado** |
| Histórico por API: v2 `costo_marginal_programado`, horario, desde 2018-01-02 hasta ≥ 2025-12-15 y < 2026-05-12. No se sabe si es la PCP original de D−1 o la última reprogramación. La guía dice que "se extraen desde OPReal". | llamadas + guía p. 30 | Cobertura: **verificado**. Si es la versión de D−1: **no verificado** |
| La base PLEXOS diaria se publica en `programa.coordinador.cl`. El portal antiguo quedó congelado el 31-01-2026; ver `docs/investigacion/01-api-coordinador.md` §8. | informe 01 | **no verificado** que traiga el CMg por barra en un archivo descargable |

**Lectura para el proyecto.** El programado es el "pronóstico de precios del propio Coordinador". Para la batería:
- **Sirve** como pronóstico si la decisión de carga y descarga del día D se toma el D−1 en la noche, después de las 18:00.
- **No sirve** si el plan fija la decisión a las 08:00 de D−1, como en el proyecto de demanda. En ese caso hay que usar el programado de D−2, que cubre D porque la PCP tiene horizonte de una semana. Eso solo se puede hacer con los archivos de la PCP, no con v2, que trae un valor por fecha y hora.

## 3. Otras fuentes

| Fuente | Cobertura y forma | Estado |
|---|---|---|
| **Web del CEN: descarga de CMg real o preliminar** ([página](https://www.coordinador.cl/mercados/graficos/descarga-datos-costos-marginales/costo-marginal-preliminar-real)) | TSV o XLSX por "Año y Barra", por "Mes y Año" o por año; versión P o R. Los botones son "#" (JavaScript), así que la descarga es manual. | Opciones: **verificado** (WebFetch). Años disponibles: **no verificado** |
| **Web del CEN: CMg en línea** ([página](https://www.coordinador.cl/mercados/graficos/descarga-datos-costos-marginales/costo-marginal-en-linea-descarga-datos-costo-marginal)) | TSV por mes y año | **verificado** |
| **Documentos "Costo Marginal Real (Nuevo)"** | Carpetas 2024, 2025, 2026, "Minutas y reglas CMg – Fpen" y "Marcha Blanca CMg Real", con archivos mensuales de cálculo | **verificado** que existen; no abrí los archivos |
| **"Costos Marginales de Energía" (régimen antiguo)** | Carpetas por año; el CEN publicó el archivo definitivo de julio de 2024 el 22-08-2024 | [página](https://www.coordinador.cl/mercados/documentos/transferencias-economicas/costos-marginales-de-energia/). Fecha: **no verificado** (resumen de buscador) |
| **Gráficos beta** | [graficos.coordinador.cl/dashboard/cmg](https://graficos.coordinador.cl/dashboard/cmg) | **no verificado** |
| **Energía Abierta (CNE)** | 3 conjuntos del CEN: "Costo Marginal Horario" y "Costo Marginal Mensual", ambos para Atacama, Cardones, Charrúa, Crucero, Pan de Azúcar, Puerto Montt, Quillota y Tarapacá, y "CMg Programado Diario – Quillota". **La última actualización es de 2022** (10-03-2022 y 25-05-2022). Sin licencia visible. | [búsqueda](http://energiaabierta.cl/?s=costo+marginal). **verificado**: está desactualizado y no sirve más allá de 2022 |
| **Reportes mensuales de la CNE y del Ministerio** | Promedios mensuales por barra (Quillota, Crucero, Puerto Montt…) y % de horas en que tecnologías de costo cero fijan el CMg en Quillota | Útiles para validar promedios. **no verificado** en detalle |

## 4. Barras principales y sus nombres exactos en la API

Nombres medidos en `costo-marginal-real/v4` del 2026-11-25. Columna `barra_transf`; el id `id_info` es el de Infotécnica. Todo **verificado** en v4. Que el mismo id exista en v2 en 2018 está **verificado** solo para 519 (Quillota).

| Zona | Barra | `barra_transf` | `id_info` | `barra_info` | CMg 00:00 del 2026-11-25 [USD/MWh] |
|---|---|---|---|---|---|
| Norte grande | Tarapacá 220 | `TARAPACA______220` | 2373 | BA S/E TARAPACA 220KV BP2 | 0,341 |
| Norte grande | Lagunas 220 | `LAGUNAS_______220` | 2160 | BA S/E LAGUNAS 220KV BP1 | 0,340 |
| Norte grande | Crucero 220 | `CRUCERO_______220` | 2061 | BA S/E CRUCERO 220KV BP1 | 0,334 |
| Norte grande | Kimal 220 | `KIMAL_________220` | 2726 | BA S/E KIMAL 220KV BP1 | 0,334 |
| Norte grande | Encuentro 220 | `ENCUENTRO_____220` | 2087 | BA S/E ENCUENTRO 220KV BP1 | 0,335 |
| Norte chico | Cardones 220 | `CARDONES______220` | 465 | BA S/E CARDONES 220KV BP1-1 | 0,312 |
| Norte chico | Nueva Cardones 220 | `N.CARDONES____220` | 1837 | BA S/E NUEVA CARDONES 220KV BP1 | 0,312 |
| Norte chico | Pan de Azúcar 220 | `P.AZUCAR______220` | 510 | BA S/E PAN DE AZUCAR 220KV BP1 | 0,302 |
| Norte chico | Nueva Pan de Azúcar 220 | `N.P.AZUCAR____220` | 1839 | BA S/E NUEVA PAN DE AZUCAR 220KV BPA | 0,302 |
| Centro | **Quillota 220** (barra de referencia) | `QUILLOTA______220` | 519 | BA S/E QUILLOTA 220KV BP1-1 | 0,300 |
| Centro | Polpaico 220 | `POLPAICO______220` | 513 | BA S/E POLPAICO (TRANSELEC) 220KV BP1 | 0,299 |
| Centro | Alto Jahuel 220 | `A.JAHUEL______220` | 457 | BA S/E ALTO JAHUEL 220KV BP1 | 0,295 |
| Centro | Lo Aguirre 220 | `LO_AGUIRRE____220` | 1536 | BA S/E SECCIONADORA LO AGUIRRE 230KV BP1 | 0,297 |
| Centro-sur | Ancoa 220 | `ANCOA_________220` | 461 | BA S/E ANCOA 220KV BP1 | 0,280 |
| Sur | Charrúa 220 | `CHARRUA_______220` | 475 | BA S/E CHARRUA 220KV BP1-1 | 0,275 |
| Sur | Lastarria 220 | `LASTARRIA_____220` | 3479 | BA S/E LASTARRIA 220 KV BP1 | 0,281 |
| Sur | Ciruelos 220 | `CIRUELOS______220` | 495 | BA S/E CIRUELOS 220KV BP1 | 0,284 |
| Sur | Puerto Montt 220 | `P.MONTT_______220` | 515 | BA S/E PUERTO MONTT 220KV BP2 | 0,297 |

- Existen además barras auxiliares sin `id_info`: `CHARRUA.AUX___220`, `CRUCEROSALAUX_220`, `KIM_NVACH_AUX_220` y `NVA_P.MONTT___220`. No las uso.
- El formato de `barra_transf` es: nombre, rellenado con "_" hasta 14 caracteres, y la tensión en 3 dígitos.
- En v2 solo viene el id numérico, así que **hay que unir por `id_info`**. Que los ids de 2018 coincidan para las barras que no son Quillota: **no verificado**.
- **Kimal, Nueva Pan de Azúcar, Nueva Cardones y Lo Aguirre son subestaciones nuevas** y puede que no existan en 2018. Para series largas, conviene usar Crucero, Cardones y Pan de Azúcar. **no verificado**.
- **El CEN y la CNE usan un conjunto canónico de 8 barras** en Energía Abierta: Tarapacá, Crucero, Atacama, Cardones, Pan de Azúcar, Quillota, Charrúa y Puerto Montt. **verificado**.

## 5. Hechos del mercado

| Afirmación | Fuente | Estado |
|---|---|---|
| **Piso y negativos.** En las 5.000 filas medidas de v4 (2026-11-25, 00:00–00:45) el mínimo de `cmg_usd_mwh_` es **0,0** y el 1,9 % de las filas vale 0. No hay valores negativos. No encontré una norma que fije un piso en 0 ni que permita negativos. El CMg chileno se calcula con costos variables declarados, y el de las ERV es ≈ 0. | llamada; [NT PO](https://www.cne.cl/wp-content/uploads/2025/04/2025.03-PROGRAMACION-DE-LA-OPERACION.pdf); búsqueda sin resultado | Medición: **verificado**. "Nunca es negativo": **no verificado**. Hay que comprobarlo con el mínimo de toda la serie descargada |
| **CMg casi cero incluso de noche (noviembre de 2026).** La semana del 16 al 22 de noviembre de 2026, el CMg fue ≤ 5 USD/MWh el 69,7 % del tiempo en el norte (Tarapacá a N. Pan de Azúcar), el 62,1 % en el centro (Quillota a Ancoa) y el 72,9 % en Charrúa. Entre las 23:00 y las 07:59, al norte de Charrúa pasó del 1 % (noviembre de 2025) al 49 % (noviembre de 2026). Entre las 08:00 y las 17:59 fue del 100 % en el norte. Los promedios fueron 15,5, 14,5 y 12,5 USD/MWh. | [Electromineria, 25-11-2026](https://electromineria.cl/desacoples-sur-curtailment-renovable-sen-noviembre-2026/) y [CPI/Energiafutura, 26-11-2026](https://cpichile.org/vertimiento-se-pierden-200-gwh-de-energia-solar-y-eolica-en-una-semana-y-el-coordinador-licitara-refuerzos-para-la-red-del-norte/), ambos con análisis de Aclai sobre datos del CEN | **no verificado** (prensa con fuente secundaria). Es coherente con mi medición: ≈ 0,3 USD/MWh a medianoche del 2026-11-25 |
| **Desacople sur.** Entre el 16 y el 22 de noviembre de 2026 hubo congestión al sur de Lastarria por dos líneas de 220 kV fuera de servicio desde el 17-10-2026. El 16-11 a las 14:30 el CMg fue de 397,7 USD/MWh en Chiloé y 377,9 en Puerto Montt, mientras "Lastarria y Charrúa marcaban cero". | Electromineria, misma nota | **no verificado** (prensa). Muestra que el **spread espacial** puede superar los 350 USD/MWh |
| **Desacople norte-centro.** La CNE señala desacoples relevantes en horas de sol (por ejemplo, marzo, abril y julio de 2022), con precios más bajos desde Pan de Azúcar al norte. | [CNE, Informe Mesa Mercado de Corto Plazo](https://www.cne.cl/wp-content/uploads/2023/01/Informe_Mesa_Mercado_Corto_Plazo.pdf) (resumen de buscador) | **no verificado** |
| **Quillota.** Las tecnologías de costo cero fijaron el CMg de Quillota 220 el 25,8 % de las horas (promedio citado en el reporte de febrero de 2024) y el 51,9 % en diciembre de 2023. | [Ministerio de Energía, Reporte Mercado febrero 2024](https://energia.gob.cl/sites/default/files/documentos/externo_rme_febrero_2024.pdf) (resumen de buscador) | **no verificado** |
| Frecuencia anual de horas con CMg ≈ 0 en el norte, 2018–2025 | No encontré una fuente primaria con la serie anual | **no verificado**. Hay que **calcularla nosotros** con la serie descargada |

## 6. Términos de uso

Fuente: [CEN, Términos y condiciones](https://www.coordinador.cl/terminos-y-condiciones/), consultada el 2026-12-15. **verificado**.

- **Sección 3** prohíbe: "Utilizar herramientas automatizadas para extraer datos masivos (scraping) sin autorización expresa del Coordinador." Y agrega: "El incumplimiento de estas prohibiciones facultará al Coordinador para restringir y/o bloquear el acceso al usuario."
- **Sección 4** permite: "Descargar información pública para uso personal o académico." y "Citar la información, siempre indicando claramente la fuente."
- **Sección 4** prohíbe: "La venta, reventa, distribución o reproducción con fines comerciales sin autorización previa de los contenidos del sitio."
- La guía del SIP fija un límite por defecto de "60 consultas cada una hora" (p. 10). Para la API no encontré términos propios; ver `docs/fuentes.md`.

**Lectura (no es asesoría legal).** Bajar unas 28.000 páginas de v4 para tener CMg cada 15 minutos sería, razonablemente, "extracción masiva". Unas 2.400–4.400 llamadas v2 repartidas en días, dentro del límite de la clave, se parecen más al uso previsto de la API. En cualquier caso:
- No se publican las series crudas, solo derivados.
- Se cita "Fuente: Coordinador Eléctrico Nacional".
- Se pide autorización escrita antes de una descarga diaria automática.

## Qué cambia en el plan

1. **Partir el backtest en dos regímenes y no mezclarlos sin más:**
   - **R1, del 2018-01-01 al 2024-07-14:** horario, desde v2 `costos_marginales_reales`, con 24 pasos por día.
   - **R2, desde el 2024-07-15:** cada 15 minutos, desde v4 `costo-marginal-real` (REAL-DEF) o la descarga web, con 96 pasos por día.
   - El optimizador debe aceptar un paso Δt variable (1 h o 0,25 h).
   - Para una serie homogénea 2018–hoy, **promediar R2 a la hora** y reportar aparte cuánto valor extra da la resolución de 15 minutos en R2.
2. **Barras: empezar con 8, unidas por `id_info`.**
   - Tarapacá 220 (2373), Crucero 220 (2061), Cardones 220 (465), Pan de Azúcar 220 (510), Quillota 220 (519), Alto Jahuel 220 (457), Charrúa 220 (475) y Puerto Montt 220 (515).
   - Agregar Polpaico 220 (513) y Kimal 220 (2726) solo en los años en que existan.
   - Kimal y las "Nueva …" quedan como barras opcionales de R2.
3. **Pronóstico del Coordinador:**
   - Usar v2 `costo_marginal_programado` (horario, 2018 a ~2026-05, unas 1–2 llamadas por día) como **benchmark de pronóstico de precios**.
   - Supuesto explícito: la decisión del día D se toma después de las 18:00 de D−1. Si el plan exige decidir a las 08:00 de D−1, el programado **no está disponible** (art. 2-47).
   - Desde mayo de 2026 no hay ruta API viva para el programado. Se cubre con el CSV del gráfico web o con `programa.coordinador.cl` (pendiente).
4. **Medir antes de descargar.** Son 6 llamadas, en el próximo turno con presupuesto:
   - **Inicio de v4:** `costo-marginal-real/v4` en 2024-07-15, 2025-01-15 y 2025-06-15.
   - **Fin de v2:** `costos_marginales_reales` en 2024-07-14.
   - **Filtro por barra en v4:** probar `id_info=519` con `limit=1`, viendo si cambia `totalPages`.
   - **`limit` máximo en v2:** probar `limit=30000` para un día.
5. **Presupuesto de llamadas propuesto:**
   - **R1:** unas 2.400 llamadas si `limit = 30000` funciona; si no, unas 14.300. A 56 llamadas/h son entre 2 y 11 días de proceso reanudable, que guarda solo las 10 barras y descarta el resto.
   - **Programado v2:** unas 4.400 llamadas.
   - **R2: no por API** (unas 28.000 llamadas) salvo que exista un filtro por barra. Hay que bajar a mano los TSV o XLSX "Año y Barra" de la web, unos 30 archivos (10 barras × 3 años), y versionar solo su hash.
6. **Corregir `docs/fuentes.md`:** `costo-marginal-real/v4` tiene unas 153.000–159.000 filas por día, no 15.300–15.900, y su resolución es de 15 minutos.
7. **Supuestos del simulador:**
   - CMg ≥ 0 (validar con el mínimo de la serie).
   - Usar la versión REAL-DEF; tratar `EN LINEA` solo como provisoria.
   - Hora 1–24 en v2 y `hra` 0–23 + `min` en v4. Normalizar a un inicio de intervalo en hora local de Chile y cuidar los días de cambio de hora (hora 25 solo en el TSV).
   - Calcular nosotros el % de horas con CMg ≤ 5 USD/MWh por barra y año, porque no hay fuente primaria.
