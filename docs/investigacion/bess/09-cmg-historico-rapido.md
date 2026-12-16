# 09 — CMg real horario 2018-01-01 → 2024-07-14: una vía más rápida que la API v2

Proyecto C (baterías). Consulta: **2026-12-15**. Estados: **verificado** (lo medí o lo leí en la fuente primaria) / **no verificado**.

## Resumen

**Sí hay una vía más rápida y legítima: los archivos mensuales "Costo Marginal Definitivo" del CEN**, en la sección Transferencias Económicas → Costos Marginales de Energía. Cada mes es un ZIP público en `coordinador.cl/wp-content/...` y se baja sin cuenta.

- **El CMg calza exactamente con la API v2**, con diferencia 0,0 en USD/MWh y en CLP/kWh:
  - 14 días (2024-07-01 → 14) × 8 barras × 24 h, contra lo ya bajado por `cmg_v2`;
  - Quillota en 2018-01-02, 2023-01-15 y 2023-12-15, con llamadas nuevas a v2.

  **verificado**
- **La API v2 publica la versión "def" (definitiva), no la reliquidación.** En enero de 2023, v2 coincide con `cmg2301_def` y no con `cmg2301_R01P`, que difiere en 291 de 5.952 horas de las 8 barras (máximo 4,49 USD/MWh). **verificado**
- **Los ZIP son grandes, de 170 a 280 MB, pero no hay que bajarlos completos.** El servidor acepta `Range`, así que se lee el directorio del ZIP (menos de 1 KB) y se extrae solo `cmgAAMM_def.xlsm`, de 24 a 54 MB comprimido. **verificado**
- **Tiempo estimado:** unos 79 meses × (20–35 s de descarga + 1–3 min de lectura con openpyxl). Son **≈ 3–5 h en serie, o ≈ 1–1,5 h con 3–4 meses en paralelo**, contra ≈ 18 h por v2. Además baja unos 3,3 GB, no usa la clave de la API y no compite con la descarga en curso. Estimación a partir de 5 meses medidos: **no verificado** para el total.

## 1. Archivos mensuales del CEN (la vía recomendada)

### 1.1 Dónde están

| Elemento | Detalle | Fuente | Estado |
|---|---|---|---|
| Índice por año | Carpetas 2017, 2018, 2019, 2020, 2021, 2022, 2023 y 2024, más "Histórico: Costo Marginal Real SIC" | https://www.coordinador.cl/mercados/documentos/transferencias-economicas/costos-marginales-de-energia/ (2026-12-15) | **verificado** |
| Carpeta de un año | `…/costos-marginales-de-energia/AAAA-costos-marginales-de-energia/` y su página 2 con `?page=2`. **Ojo:** `/page/2` responde 404 | 2018, 2020, 2023 y 2024 leídas el 2026-12-15 | **verificado** |
| Archivos por mes | "Costo Marginal Preliminar" (`cmgAAMM_pre.zip`), "Definitivo" (`cmgAAMM_def.zip`) y, a veces, "para Reliquidación" (`_rel01`, `_rel02`, `_R01P`, `_R01D`) | las mismas páginas | **verificado** |
| Los nombres no son regulares | Hay URL con sufijos y rutas distintas (`old-docs/2018/04/cmg1801_def-2.zip`, `uploads/2020/09/cmg_2008_def.zip`). La carpeta de subida (`uploads/AAAA/MM/`) es la del mes de publicación, no la del dato | ej. 2018 pág. 2, 2020 | **verificado**. Hay que sacar los enlaces de las páginas, no construirlos |
| Julio de 2024 | `cmg2407_def.zip` cubre solo del 2024-07-01 al 14 (el resto ya está en el régimen de 15 min) | https://www.coordinador.cl/wp-content/uploads/2024/08/cmg2407_def.zip | **verificado** |
| Hueco a revisar | En 2020, el enlace "Preliminar Julio 2020" apunta a la portada. El "Definitivo" sí existe (`uploads/2020/08/cmg2007_def.zip`) | página 2020 | **verificado**. No revisé mes a mes 2019, 2021 y 2022 |

### 1.2 Qué trae cada ZIP (medido con lectura por rangos, sin bajar el ZIP entero)

| Mes | URL | ZIP | Miembro útil (comprimido / descomprimido) | Otros miembros |
|---|---|---|---|---|
| 2018-01 def | https://www.coordinador.cl/wp-content/old-docs/2018/04/cmg1801_def-2.zip | — | `cmg1801_v2.xlsm` 42,1 / 51,2 MB | Centrales marginales (129 MB) |
| 2018-01 rel01 | https://www.coordinador.cl/wp-content/uploads/2019/06/cmg1801_rel01.zip | — | `cmg1801_rel01.xlsm` 40,2 / 47,7 MB | idem |
| 2018-12 def | https://www.coordinador.cl/wp-content/uploads/2019/02/cmg1812_def.zip | — | `cmg1812_def.xlsm` 34,3 / 41,7 MB | idem |
| 2020-12 def | https://www.coordinador.cl/wp-content/uploads/2021/01/cmg2012_def.zip | — | **ZIP dentro de ZIP**, guardado sin comprimir: `cmg2012_def.zip` (128 MB) → `cmg2012_def.xlsm` 43,3 / 49,6 MB | FPen (64 MB) |
| 2023-01 def | https://www.coordinador.cl/wp-content/uploads/2023/02/cmg2301_def.zip | — | `cmg2301_def.xlsm` 43,7 / 54,0 MB | FPen, registro de centrales |
| 2023-01 R01P | https://www.coordinador.cl/wp-content/uploads/2025/07/cmg2301_R01P.zip | 280 MB | `cmg2301_R01P.xlsm` 47,2 MB y además **`CMgBarras_1_hora_Salida_2301_R01P.csv` 11,6 / 56,9 MB** (`FECHA;HORA;BARRA;CMgR[clp/kWh];CMgR[USD/MWh];TC clp/USD`) | 15 min, FPen |
| 2023-12 def | https://www.coordinador.cl/wp-content/uploads/2024/01/cmg2312_def.zip | 254 MB | `cmg2312_def.xlsm` 43,1 / 57,4 MB | CSV 15 min, FPen, registro |
| 2024-04 def | https://www.coordinador.cl/wp-content/uploads/2024/05/cmg2404_def.zip | — | `cmg2404_def.xlsm` **50,1 MB** (no lo bajé) | — |
| 2024-05 def | https://www.coordinador.cl/wp-content/uploads/2024/06/cmg2405_def.zip | — | `cmg2405_def.xlsm` **53,8 MB** (no lo bajé: más de 50 MB) | — |
| 2024-06 def | https://www.coordinador.cl/wp-content/uploads/2024/07/cmg2406_def.zip | — | `cmg2406_def.xlsm` **50,3 MB** (no lo bajé) | — |
| 2024-07 def | https://www.coordinador.cl/wp-content/uploads/2024/08/cmg2407_def.zip | — | `cmg2407_def.xlsm` 24,3 / 32,9 MB | — |

Todo esto es **verificado** el 2026-12-15. El servidor responde `Accept-Ranges: bytes`, y listar un ZIP costó entre 210 y 715 bytes.

### 1.3 Formato de `cmgAAMM_def.xlsm` (hoja `CMG Barras`)

- **Columnas:** `Mes` (AAAAMM), `Día`, `Hora` (1–24), `Barra` (nombre CEN, ej. `QUILLOTA______220`), `CMg [mills/kWh]` (= USD/MWh), `USD` (tipo de cambio) y `CMg[$/KWh]`. **verificado**
- **Bloques lado a lado.** Como no cabe en el límite de filas de Excel, el mismo bloque de 7 columnas se repite cada 9 columnas. Por ejemplo, 2024-07 tiene bloques en las columnas 0, 9, 18 y 27, y 2018-01 tiene 88 columnas. **Hay que apilar todos los bloques.** Si solo se lee el primero, faltan barras (me pasó: aparecían 4 de las 8). **verificado**
- **Tamaño:** 1.443–1.500 barras por mes (2018-01: 1.246). Los nombres de las 8 barras son los mismos que usa `cmg_v2` (`P.AZUCAR______220`, `P.MONTT_______220`, etc.) en 2018, 2023 y 2024. **verificado**
- **Otras hojas:** `Resumen` (tabla día × hora de Quillota), `Dólar`, `Factores de Penalización`, `Centrales_AAMM`, `Árbol_AAMM` y un archivo de homologación de barras (`Homologación barras cmg_AAMM_def.xlsx`, unos 180 KB). **verificado**
- **Precisión:** en 2018 el CMg viene con 1 decimal (47,8) y en 2023 con 2. Es lo mismo que entrega v2. **verificado**

### 1.4 Comparación con la API v2

| Prueba | Resultado | Estado |
|---|---|---|
| 2024-07-01 → 14, 8 barras, contra `data/interim/bess/cmg_v2/*.parquet` | 2.688 horas cruzadas. Diferencia máxima **0,0** en USD/MWh y **0,0** en CLP/kWh | **verificado** |
| 2023-12-15, Quillota (id 519), llamada v2 nueva | 24/24 horas, diferencia 0,0 | **verificado** |
| 2023-01-15, Quillota: v2 contra `def` y contra `R01P` | v2 = def (0,0). v2 contra R01P: hasta 0,0047 en ese día | **verificado** |
| 2018-01-02, Quillota: v2 contra `def` y `rel01` | Ambas 0,0. En enero de 2018, def y rel01 son idénticos en las 8 barras (5.952 h) | **verificado**. No sirve para saber cuál publica v2 en 2018 |
| Enero de 2023: def contra R01P, 8 barras | 291 de 5.952 horas difieren en más de 0,01. Máximo 4,49 USD/MWh, media 0,006. La que más difiere es Puerto Montt (116 h) | **verificado** |

**Conclusión:** para reproducir v2 hay que usar siempre el archivo **"Definitivo" (`_def`)**, no `_rel`, `_R01P` ni `_R01D`. Que v2 sea `def` en **todos** los meses es **no verificado**, porque solo lo discriminé en enero de 2023. Como control, conviene cruzar 1 día por año con lo que ya haya de v2.

### 1.5 Costo y tiempos medidos

- **Descarga por rangos de un solo miembro:** 24 MB en 17 s, 40–43 MB en 26–34 s, y 11,6 MB en 23 s. O sea, unos 1,3–1,5 MB/s. **verificado**
- **Lectura de la hoja completa con `pandas.read_excel(engine="openpyxl")`:** 55 s para 2024-07 (medio mes). Para 2018-01 y 2023-01, un archivo de 1,07 M filas × 88 columnas, de 2 a 4 min. **verificado** (medido una vez por archivo, en esta máquina)
- **Estimación total:** 79 meses × unos 3–4 min es **≈ 4–5 h en serie** y **≈ 1–1,5 h con 3–4 procesos**. Podría bajar con un lector más rápido de xlsx (por ejemplo `python-calamine`). **no verificado**
- **Tráfico:** unos 79 × 42 MB ≈ 3,3 GB, en 79 descargas en vez de unas 16.000 llamadas a la API. **no verificado** para el total
- **Comparación con v2:** con la ingesta en curso (7 llamadas/día × 4 s ≈ 28 s/día), quedan unos 2.300 días (2018-01-01 → 2024-04-19), o sea, **≈ 18 h**. Fuente: `docs/fuentes.md`, fila de v2. **verificado** el ritmo; el total es un cálculo

### 1.6 Cómo implementarlo (sugerencia, no hecho)

1. Raspar las 8 páginas de año (con `?page=2`) y quedarse con los enlaces "Costo Marginal Definitivo <Mes> <Año>".
2. Para cada ZIP:
   - leer el directorio central con `Range`;
   - si el ZIP contiene otro ZIP guardado sin comprimir (como en 2020), calcular su offset desde la cabecera local y repetir;
   - extraer solo `cmg*.xlsm` y guardarlo en `data/raw/coordinador/cmg_web_mensual/`.
3. Leer la hoja `CMG Barras`, apilar los bloques de 7 columnas cuyo encabezado empieza en `Mes`, filtrar las 8 barras y escribir con el esquema de `cmg_v2` (`hora` 1–24, hora que termina). Así se reutiliza la misma conversión a UTC y el mismo manejo del cambio de hora.
4. Control: cruzar con los días de v2 ya bajados (2024-04-20 → 2024-07-14) y con 1 día por año bajado por v2.

**Advertencia:** 3 xlsm de 2024 superan o rozan los 50 MB comprimidos (abril 50,1 MB, mayo 53,8 MB y junio 50,3 MB). Esos meses ya están cubiertos por la descarga v2 en curso.

**Términos:** son documentos publicados para descarga pública en la web del CEN, uno por mes, así que no es extracción masiva de la API. El PLAN (B.1, punto 4) recuerda que el sitio prohíbe la "extracción automatizada masiva sin autorización". 79 descargas espaciadas parecen razonables. **no verificado** contra el texto exacto de los términos.

## 2. Otros recursos de la API SIP

| Recurso | Resultado | Estado |
|---|---|---|
| `GET /costos-marginales-reales/v3/findByDate?startDate=2023-12-15…` (ruta que trae la guía v2.0, pp. 32–35) | **404** "Recurso no encontrado" | **verificado** (2026-12-15) |
| `GET /costo-marginal-real/v3/findByDate?…2023-12-15` | **404** | **verificado** |
| `costo-marginal-real/v4` antes del 2024-07-15 | Vacío en 2020-06-15, 2022-06-15 y 2024-06-15 (`totalPages = 0`) | **verificado** (probes en `data/raw/coordinador/probe/`, 2026-12-15) |
| v2 `costos_marginales_reales`: `limit` mayor que 100, filtro `barra` | No funcionan (dato de partida y `docs/fuentes.md`) | **verificado** por la sesión anterior |

No encontré un recurso de la API con historia anterior a julio de 2024, filtro por barra o páginas grandes. El diccionario de datos SIP (B43-DIN-04) no lo revisé de nuevo. **no verificado** que no haya otro recurso escondido.

Llamadas usadas en este informe: **8** (6 a v2 para ubicar Quillota en 3 días y 2 a rutas v3), con ≥ 6 s entre ellas y la clave sin imprimir. Las respuestas, sin `next`/`previous`, quedaron en el temporal de la sesión, fuera del repo.

## 3. Datasets públicos

| Fuente | Resultado | Estado |
|---|---|---|
| GitHub, Kaggle, Zenodo y Mendeley (búsquedas web del 2026-12-15) | No apareció ningún dataset con CMg real horario por barra 2018–2024. Solo salieron reportes mensuales del Ministerio de Energía (promedios día/noche en Quillota, Crucero y Puerto Montt; ej. https://energia.gob.cl/sites/default/files/documentos/externo_rme_febrero_2024.pdf), los reportes mensuales de la CNE (https://www.cne.cl/wp-content/uploads/2026/02/RMensual_v202602.pdf), un paper MDPI con datos horarios de 2024 sin depósito visible (https://www.mdpi.com/2076-3417/16/3/1318) y un "CCG Starter Data Kit: Chile" en Zenodo (https://zenodo.org/records/5498088/latest), que no revisé | **no verificado** (solo resultados de búsqueda; no es exhaustivo) |
| Energía Abierta (CNE) | Enlace de SharePoint vencido (dato de partida) y última carga de 2022 | **verificado** en `docs/fuentes.md` |

Los reportes mensuales sirven para validar promedios, no como fuente horaria.

## 4. Electricity Maps y otros agregadores

| Fuente | Resultado | Estado |
|---|---|---|
| Electricity Maps, zona `CL-SEN` | La configuración pública de la zona solo tiene los parsers `production` (`CL.fetch_production`) y `productionCapacity`. **No hay parser de precio**, y dice `has_day_ahead_price_license: False`. Además, sería un solo precio por zona, no por barra | **verificado**: https://raw.githubusercontent.com/electricitymaps/electricitymaps-contrib/master/config/zones/CL-SEN.yaml (2026-12-15). La documentación de la API (https://app.electricitymaps.com/docs/api) respondió 403 |
| AleaSoft y DNV Power Markets Weekly | Pronósticos y reportes de pago, sin serie histórica abierta por barra | **no verificado** (solo resultados de búsqueda: https://aleasoft.com/cases/chile-sen/ y https://subscribe.dnv.com/power-markets-weekly-chile-vol12-num48-2026) |

## 5. Extra (fuera de alcance, pero útil)

- **CMg de 15 minutos antes del cambio de régimen.** En la carpeta 2023 hay ZIP "Costo Marginal Quinceminutal" de enero a septiembre de 2023, por ejemplo https://www.coordinador.cl/wp-content/uploads/2023/11/CMgReal_15min_Mayo-a-Septiembre-2023.zip. Desde fines de 2023 también vienen los CSV `CMgBarras_15_min_Salida_AAMM.csv` (39–53 MB comprimidos) dentro de cada ZIP mensual. **verificado** que existen; no los abrí.
- **Años anteriores a 2018.** La carpeta 2017 y "Histórico: Costo Marginal Real SIC" permitirían extender la serie. **no verificado** su formato.
