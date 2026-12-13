# Fuentes de clima (Open-Meteo)

Fecha: **2026-12-13**. Módulo: `src/energia/ingest/openmeteo.py`. Puntos: `data/reference/clima_puntos.csv` (18 puntos del informe 04; Santiago sur-poniente son 2 coordenadas, Maipú y La Florida, así que pido **19 ubicaciones**). Crudos en `data/raw/clima/` (JSON + `.meta.json` con `descargado_el`), tablas en `data/interim/clima/*.parquet`. Ambos fuera del repo. Contexto: `docs/investigacion/04-clima.md` y SINTESIS D9.

Todo se pide con `timezone=GMT`, y el código rechaza cualquier respuesta con `utc_offset_seconds ≠ 0`. Lo guardo en UTC (`ts_utc` = inicio de la hora) y la hora local se deriva con `energia.timeutil`.

## Comandos

```
uv run python -m energia.ingest.openmeteo singleruns   # 2024-03-15 → mañana
uv run python -m energia.ingest.openmeteo era5         # 2017-12-01 → hoy−6 d
uv run python -m energia.ingest.openmeteo prevruns     # 2024-02-01 → hoy
uv run python -m energia.ingest.openmeteo presupuesto  # llamadas ponderadas usadas (min/h/día)
```

Cada subcomando descarga lo que falte, se detiene al llegar al 70 % del límite diario y rehace su parquet con todo lo que haya en caché. `--start/--end` acotan el rango. `--solo-normalizar` rehace el parquet sin usar la red. Si se ejecuta de nuevo otro día, retoma donde quedó: lo ya descargado no se vuelve a pedir.

## Tabla por fuente

| Fuente | API / modelo | Qué representa | `disponible_desde` | Cobertura medida | Estado al 2026-12-13 |
|---|---|---|---|---|---|
| **Pronóstico que decide (backtest y vivo)** | Single Runs, `models=ecmwf_ifs` (IFS HRES 9 km), `run = D−1 00:00 UTC`, `forecast_hours=53` | Una corrida completa y sin modificar. Pasos 0–52: de 00 UTC de D−1 a 04 UTC de D+1. Cubre el día local D entero (23, 24 o 25 h) y D−1 para los rezagos | `run_utc + 8 h` = 08 UTC de D−1. La compuerta (08:00 local de D−1) es 11 UTC en verano y 12 UTC en invierno: hay 3–4 h de margen. Probado para todo D de 2024-03-15 a 2027-12-31 | Primera corrida archivada: **2024-03-14 00z** (la 2024-03-13 responde *"The requested model run is not available"*). Por eso el **primer día objetivo es 2024-03-15**; el 2024-03-14 (primer día de validación, D6) no tiene pronóstico | Descargado D = **2024-03-15 → 2025-03-14** (365 días, 19 puntos, 367.555 filas; todas con `cumple_compuerta`). Faltan 640 corridas (D 2025-03-15 → 2026-12-14) |
| Dispersión multimodelo | Previous Runs, `*_previous_day2`, modelos `ecmwf_ifs025`, `gfs_seamless`, `icon_global`, `gem_global` | En la hora válida *t*, el valor de la corrida más reciente con inicio ≤ *t* − 48 h. Open-Meteo descarta las primeras 48 h de cada corrida, así que el plazo va de 48 a 53 h (ciclo de 6 h) o de 48 a 59 h (GEM, 12 h). Guardo `run_utc_estimado = floor(t − 48 h, ciclo)` | `run_utc_estimado + 8 h`. Para la última hora de D es la 00z de D−1 + 8 h, siempre ≤ compuerta (probado 2024-02 → 2026-12 para ciclos de 6 y 12 h). Es conservador: si la corrida archivada fuera más vieja, el dato es aún más antiguo | Informe 04: multimodelo desde ~2024-02. La humedad de ECMWF, desde ~2024-03 | **Pendiente** (35 meses, ~4.500 ponderadas). `previous_day1` **no se descarga** (filtra) |
| Observado / "clima perfecto" | Historical Weather (archive), `models=era5` | Reanálisis ERA5 (0,25°). **Observación, no pronóstico.** Columna `tipo = observado_era5` | `ts_utc + 5 días` (retraso de ERA5 en Open-Meteo según su documentación) | Desde 1940 según la documentación | **Pendiente** (30 bloques año × grupo de 7 puntos, ~4.500 ponderadas) |
| Oráculo (opcional) | Historical Forecast | — | — | — | No descargado. Si se baja, se etiqueta "oraculo"; nunca como insumo |

Variables (las ocho existen en `ecmwf_ifs`): `temperature_2m`, `apparent_temperature`, `dew_point_2m`, `relative_humidity_2m`, `cloud_cover`, `shortwave_radiation`, `wind_speed_10m` y `precipitation`. En Single Runs, `shortwave_radiation` y `precipitation` vienen nulas en el paso 0 (son acumuladas): 6.935 nulos = 365 corridas × 19 puntos, todos en `plazo_h = 0` (D−1 00 UTC, fuera del día D).

Columnas de `singleruns_ecmwf_ifs.parquet`: `ts_utc`, `punto`, las 8 variables, `run_utc`, `plazo_h`, `dia_objetivo`, `disponible_desde`, `descargado_el` y `cumple_compuerta`.

## Latencia observada

- `meta.json` de `ecmwf_ifs` (2026-12-13): corrida de las 06:00 UTC disponible a las **11:59 UTC (+6,0 h)**. En `ecmwf_ifs025`, la 06z estuvo disponible a las 13:04 UTC (+7,1 h). Es una sola muestra.
- Según ECMWF, la 00z se disemina entre las 05:45 y las 07:34 UTC (informe 04, no verificado en la fuente primaria).
- Uso **+8 h** como latencia conservadora. La 06z (disponible ~12–13 UTC) **no** llega a la compuerta, así que la regla fija es la 00z de D−1. En vivo hay que registrar `last_run_availability_time` en cada ejecución.
- En la descarga de hoy, el archivo de Single Runs respondió sin errores: 0 respuestas 429/5xx en ~365 peticiones.

## Términos de uso y límites

- *"The free API is for non-commercial use."* (https://open-meteo.com/en/pricing). El portafolio sin publicidad ni suscripciones encaja en *"Private or non-profit websites or apps that do not have subscriptions or advertising"* (https://open-meteo.com/en/terms). Si el proyecto pasa a uso pagado, se necesita API Professional.
- Límites del plan gratis: 600/min, 5.000/h, 10.000/día y 300.000/mes, por IP. Los límites mensuales aún no se aplican.
- Conteo (pricing): *"Requests for data covering more than 10 weather variables or extending over a period of more than 2 weeks"* cuentan como varias llamadas, de forma fraccional. La página **no da una regla por ubicación**.
- **Mi contador (conservador):** `ubicaciones × max(1, variables/10) × max(1, días/14)`. Supongo que cada ubicación de una petición multi-ubicación cuenta como una llamada. Lo registro en `data/raw/clima/openmeteo_ledger.jsonl` (ventanas móviles) y me detengo al **70 %** de cada límite: 420/min, 3.500/h y 7.000/día. Además, pausa ≥ 2 s entre peticiones y reintentos ante 429/5xx (65 s ante 429).

## Atribución (CC BY 4.0)

Pricing: *"Open-Meteo relies on open data that is licenced under Attribution 4.0 International (CC BY 4.0)"*; *"attribution is a requirement under this licence"*; *"This licence mandates giving appropriate credit and indicating any modifications made to the data."* La página `/en/license` no devolvió contenido al consultarla.

Texto a usar en la web y el README:

> Datos meteorológicos: Open-Meteo.com (https://open-meteo.com), CC BY 4.0. Pronósticos ECMWF IFS (ECMWF) y reanálisis ERA5 (Copernicus Climate Change Service, ECMWF); modelos GFS (NOAA), ICON (DWD) y GEM (ECCC). Datos agregados por macrozona y convertidos de UTC a hora de Chile por este proyecto.

## Llamadas usadas el 2026-12-13

| Concepto | Peticiones HTTP | Ponderadas (mi contador) |
|---|---|---|
| Sondeos del informe 04 y pruebas previas (estimado) | ~20 | 30 (asiento manual) |
| Prueba con 3 corridas | 3 | 57 |
| Single Runs (363 corridas nuevas × 19 ubicaciones) | 363 | 6.897 |
| Fixture de test (1 punto, 2024-09-07) | 1 | 1 |
| **Total** | **~387** | **6.985** (70 % del tope diario) |

## Qué falta y cómo reanudar

Se ejecutan los mismos comandos en días siguientes, en este orden, uno por día o mientras quede presupuesto:

1. `singleruns`: 640 corridas ≈ 12.160 ponderadas, unos 2 días.
2. `era5`: ≈ 4.500, 1 día.
3. `prevruns`: ≈ 4.500, 1 día. Puede ir el mismo día que `era5` si alcanza.

Total pendiente: ≈ 21.000 ponderadas, unos 3 días más con el tope del 70 %. El bloque ERA5 del año en curso lleva su fecha final en el nombre, así que se vuelve a bajar (~520 ponderadas) cada vez que se actualiza.
