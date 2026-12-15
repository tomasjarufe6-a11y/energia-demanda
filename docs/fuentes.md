# Fuentes de datos del Coordinador Eléctrico Nacional

Fecha de medición: **2026-12-13**. Medido por mí con ~90 llamadas reales a `https://sipub.api.coordinador.cl` (script `uv run python -m energia.ingest.probe`; crudos en `data/raw/coordinador/probe/`, fuera del repo). Contexto y rutas candidatas: `docs/investigacion/01-api-coordinador.md`.

## Tabla por recurso

Host: `https://sipub.api.coordinador.cl/<recurso>/<versión>/findByDate`, con `startDate`, `endDate`, `page`, un parámetro de tamaño de página y `user_key`. Consulto un día a la vez (`startDate = endDate`).

| Recurso | Ruta | Parámetros (medido) | Columnas clave | Histórico (medido) | Retraso (medido) | Filas/día | Estado |
|---|---|---|---|---|---|---|---|
| Generación real por central | `generacion-real/v3` | `pageSize`; página desde 1 | `id_opreal`, `central`, `fecha_hora`, `hora`, `gen_real_mw`, `tipo_tecnologia`, `subtipo_tecnologia`, `factor_ernc` (17 cols) | 2018-06-15 con datos (el más antiguo que probé) | 2026-12-12 ya tenía 35.601 filas (provisorio) | 11.304 (2018) → 16.152 (2020) → 23.256 (2022) → 30.360 (2024) → 36.312 (2026-12-01) | vivo |
| Pronóstico de demanda de corto plazo, por barra | `pronosticos-demanda-corto-plazo/v4` | `limit`; página desde 1 | `barra`, `id_barra_info` (viene nulo), `energia_mwh`, `fecha_hora`, `hora`, `date_control` (9 cols) | **Sin datos en 2018, 2020 ni 2022-06-15**; con datos desde 2024-06-15 (inicio exacto entre ambas fechas, no medido) | Publica el futuro: hay filas para 2026-12-14 (consultado el 2026-12-13) | 3.336 (139 barras × 24 h) | vivo |
| Demanda neta del sistema | `demanda-neta/v4` | `limit`; página desde 1 | `gen_bruta_mwh`, `gen_erv_mwh`, `cons_propio_mwh`, `cons_propio_porc`, `demanda_neta_mwh`, `fecha_hora`, `hora` (7 cols) | Con datos en 2018-06-15 y todas las fechas probadas | 2026-12-12 completo | 24 (una por hora) | vivo |
| Retiros por barra / demanda real estimada | `demanda-real-estimada/v4` | `limit`; página desde **0** | `fecha_hora`, `medida_kwh`, `barra`, `suministrador`, `retiro`, `tipo`, `clave_anio_mes`, `date_control` (8 cols) | **Sin datos en 2018, 2020 ni 2022-06-15**; con datos desde 2024-06-15 | Con datos hasta 2026-05-15; **sin datos** el 2026-11-25, 12-05, 12-09, 12-11, 12-12 y 12-01. Último día con datos: entre 2026-05-15 y 2026-11-25 (no acoté más: tope de llamadas) | ~38.000–39.400 (en kWh por retiro, no es el total del sistema) | vivo, con retraso grande |
| Costo marginal real (definitivo) | `costo-marginal-real/v4` | `limit` (máx. medido 18.000; 20.000 y 50.000 dan 502); página desde 0; sin filtro por barra (`id_info` y `barra` se ignoran) | `id_info`, `barra_info`, `barra_transf`, `fecha`, `hra` (0–23), `min` (0/15/30/45), `cmg_clp_kwh_`, `cmg_usd_mwh_`, `version` = REAL-DEF, `fecha_hora`, `fecha_minuto` (11 cols) | **Con datos desde 2024-07-15** (144.000 filas; también 2025-01-15 y 2025-06-15, medido 2026-12-15); sin datos el 2024-06-15 | Con datos el 2026-11-25; sin datos el 2026-12-05 en adelante. Retraso de 8 a 18 días | **~144–159 mil** (≈ 1.500–1.660 barras × 96 cuartos; cada 15 min). Corrige el "~15.300–15.900" anterior, que era `totalPages` con 10 filas por página | vivo. Ingesta: `energia.ingest.cmg` (solo 8 barras) |
| Costo marginal en línea | `costo-marginal-online/v4` | Igual que el real: `limit` ≤ 18.000, página desde 0 | Mismas columnas, `version` = EN LINEA | 2026-04-04 y 2026-09-06 con datos (inicio no medido) | D+1: el 2026-12-14 completo el 2026-12-15 | 159.168 el 2026-12-14 (1.658 × 96). Con `limit` 18.000: **9 llamadas por día** (~43 MB de JSON) | vivo. Ingesta: `energia.ingest.cmg --resource online` |
| Costo marginal real horario (régimen antiguo), v2 | `sipub.api.coordinador.cl/api/v2/recursos/costos_marginales_reales/?fecha=AAAA-MM-DD` | `limit`/`offset`; **100 filas por página como máximo**; el filtro `barra` se ignora | `fecha`, `hora` (1–24), `costo_en_dolares`, `costo_en_pesos`, `barra` (id Infotécnica), `barra_referencia` | 2018-01-02 a **2024-07-14** (luego el régimen de 15 min) | congelada | 23.640–28.680 (~240–290 llamadas por día) | congelada; para la historia se usa la exportación web (PLAN C.2) |
| Energía no suministrada | `energia-no-suministrada/v4` | `limit`; página desde 1 | `documento`, `id_interrupcion`, `fecha_interrupcion`, `punto_control`, `ens_mwh`, `comunas`, ... (26 cols) | Con datos el 2024-06-15 (561 filas); vacío en 2018–2022 y en las fechas de 2025–2026 probadas | No determinado: son eventos esporádicos, un día vacío no prueba retraso | 0 a cientos | vivo |
| Demanda programada (ruta nueva) | `demanda-programada/v3/findByDate` | — | — | — | — | — | **no existe** (404) |
| Demanda real del sistema, v2 | `sipub.api.coordinador.cl/api/v2/recursos/demanda_sistema_real/?fecha=AAAA-MM-DD` | **solo `fecha`** (un día por llamada; `startDate`/`endDate` dan 400) | `fecha`, `hora` (1–24), `demanda` [MWh] | **2018-01-01** | **2026-05-13** (incompleto ese día); sin datos después | 24 | congelada. Verificado 2026-12-15. Nivel ~5 % sobre la serie con la que el CEN calcula su MAPE (dic-2024): definición en investigación (`docs/investigacion/12-definicion-demanda-v2.md`) |
| Demanda programada del sistema, v2 | `sipub.api.coordinador.cl/api/v2/recursos/demanda_programada_sistema/?fecha=AAAA-MM-DD` | **solo `fecha`** | `fecha`, `hora`, `demanda` [MWh] | ≥ 2024-12 (descarga completa en curso) | en curso | 24 | Verificado 2026-12-15. Dic-2024: MAPE 5,5 % contra la real v2 (el oficial publica 1,9 %); falta saber si es el pronóstico de D−1 |
| Demanda real del sistema, v1 | `sipub.coordinador.cl/api/v1/recursos/demandasistemareal` | — | — | — | — | — | 403 en todas las fechas y con reintentos: **congelado o bloqueado** (el informe 01 lo da congelado desde 2026-05-13) |

## Quirks medidos (nuevos respecto del informe 01)

- **El parámetro de tamaño de página cambia según el recurso.** `generacion-real/v3` usa `pageSize`; los recursos v4 usan `limit`. El otro se ignora en silencio y devuelve 10 filas por página, sin error. Por eso mi primer sondeo con `pageSize` sobre los v4 midió `totalPages × 10`, no las filas exactas (corregido arriba con una llamada de control: pronóstico 3.336, demanda neta 24, ENS 561 con `limit=1`).
- `totalPages` con tamaño de página 1 equivale al número exacto de filas del día. Sirve como control de conteo.
- Un día sin datos devuelve `200` con `data: []` y `totalPages: 0` (no error).
- Errores transitorios vistos: 400 en `generacion-real` (2026-05-15; con la misma consulta repetida respondió 200), 404 en `costo-marginal-real` (2018-06-15 y 2026-12-12) y 403 en `costo-marginal-real`, todos con clave válida. El cliente reintenta 403/429/502/503/504 (hasta 5 veces); un 400/404 no se reintenta, así que hay que repetir la llamada a mano si se sospecha un falso negativo. El 404 de `costo-marginal-real` en 2026-12-12 y 2018 no está confirmado como definitivo.
- **CMg v4 (medido el 2026-12-15, 34 llamadas):** el tope de `limit` es por tamaño de respuesta (18.000 filas ≈ 5,1 MB responde 200; 20.000 ≈ 5,7 MB da 502). Las filas vienen ordenadas por instante (`hra`, `min`); dentro de un cuarto el orden de barras no es alfabético pero se repite entre llamadas, así que no se puede parar antes de la última página. 403 y 404 aleatorios en ~1 de cada 3 llamadas (con otro proceso usando la clave); se resuelven repitiendo. El 404 en páginas altas con `limit=5000` del informe bess/01 no se repitió con 18.000. Los días de cambio de hora traen igual 96 cuartos por barra (2026-04-04: 1.611 × 96; 2026-09-06: 1.640 × 96): en el día de 23 h la hora 00 local es fantasma y se descarta; en el de 25 h solo viene una de las dos 23:00 (la de invierno queda como hueco). Inferencia por conteos, no confirmada con el CEN.
- `energia-no-suministrada` trae datos personales (correos y direcciones de distribuidores) y caracteres mal codificados. No lo uso como variable sin filtrar columnas.
- `demanda-neta` no es "demanda menos solar": `demanda_neta_mwh = gen_bruta_mwh − gen_erv_mwh − cons_propio_mwh`. La columna `gen_bruta_mwh` (≈9.700 MWh a la hora 1 del 2026-12-12) tiene el orden de magnitud de la demanda del SEN, pero no la validé contra una demanda real.

## Respuestas a la pregunta del plan

- **Demanda real del sistema agregada con histórico 2018–2026:** no hay ruta viva que la entregue. Lo más cercano en la API viva son `generacion-real/v3` (sumando por hora, desde 2018) y `demanda-neta/v4` (24 filas/día, desde 2018, columna `gen_bruta_mwh`). Ambas son proxies y requieren calibrarse contra una serie oficial (por ejemplo la descarga web de Demanda Real).
- **Pronóstico oficial D−1 con histórico 2018–2026:** no. El recurso vivo `pronosticos-demanda-corto-plazo/v4` solo tiene datos desde algún momento entre 2022-06-15 y 2024-06-15, y se reemite (guardar la primera versión descargada tras su publicación).

## Términos de uso (informe 01, §5)

Fuente: https://www.coordinador.cl/terminos-y-condiciones/ (sitio web; para la API no encontré términos propios).

- Prohibido: "Utilizar herramientas automatizadas para extraer datos masivos (scraping) sin autorización expresa del Coordinador." (sección 3).
- Permitido: "Descargar información pública para uso personal o académico." y "Citar la información, siempre indicando claramente la fuente." (sección 4).
- Prohibido: "La venta, reventa, distribución o reproducción con fines comerciales sin autorización previa de los contenidos del sitio." (sección 4).
- Sanción: "El incumplimiento de estas prohibiciones facultará al Coordinador para restringir y/o bloquear el acceso al usuario."
- El documento "Uso de APIs" del CEN dice que el plan de Consulta de Datos del SIP "no quedará sujeto a aprobación" y que son APIs para consultar con al menos un día de desfase.
- No hay licencia formal (ni CC ni similar).

Consecuencias para este repo (lectura mía, no asesoría legal): uso académico con cita "Fuente: Coordinador Eléctrico Nacional"; no commitear series crudas (`data/raw/` está en `.gitignore`); publicar solo derivados propios; no automatizar la app Qlik; pedir autorización escrita al CEN antes de activar una descarga diaria automática o una carga masiva de retiros. El cliente limita el ritmo a una llamada cada 3,5 s y la clave solo viaja en la solicitud (nunca en caché, meta, nombres de archivo ni excepciones).

## Carga histórica

Script: `uv run python -m energia.ingest.load_history {demanda-neta|pronostico|todo|normalizar}` (reanudable; caché por archivo en `data/raw/coordinador/<recurso>/`; log de llamadas en `data/raw/coordinador/_llamadas.log`, una línea por llamada real). Normalizado en `data/interim/coordinador/` (`demanda_neta.parquet`, `pronostico_barra.parquet`, `pronostico_sistema.parquet`). Límite aplicado: ventana deslizante de 56 llamadas/hora y ≥ 4,2 s entre llamadas.

**Estado al 2026-12-13 16:30 (actualizar al terminar la corrida):**

- `demanda-neta/v4`: 2018-01-01 → 2026-12-12 en rangos mensuales (108 llamadas, 1 página cada una). 75.861 filas normalizadas.
- `pronosticos-demanda-corto-plazo/v4`: en curso. Llevo 3 sondas de bisección (limit=1) del primer día con datos; el resultado queda en `data/raw/coordinador/_primer_dia_pronostico.txt` cuando termina. Orden: bisección, 7 meses prioritarios (2024-12, 2025-06, 2025-08, 2025-09, 2025-12, 2026-03, 2026-06), luego el resto por cercanía a esos meses. 2 días por llamada (≈ 6.700 filas, una página).
- Llamadas reales hasta ahora: 112 (ver `_llamadas.log`; el total final queda ahí).
- Días incompletos del pronóstico: se detectan con `n_barras` en `pronostico_sistema.parquet` (pendiente de medir al terminar).
- Los pronósticos descargados son "la versión vigente al descargar", no necesariamente la emitida en D−1.

**Convención horaria inferida (datos crudos de abril y septiembre de 2024):**

- `fecha_hora` es la hora local (America/Santiago) de inicio de la hora; `hora` = 1..24 (hora 1 = 00:00 local). `ts_utc` es el inicio de la hora en UTC; `fecha_local` y `hora_cen` se guardan crudos.
- Día de 25 horas (2024-04-06): el CEN publica `hora` 1..25; la 25 llega con `fecha_hora` 00:00 (mal sellada). La trato como la última hora cronológica del día. Esta lectura es una inferencia mía, no verificada con el CEN. `dst_ambiguo = True`.
- Día de 23 horas (2024-09-08): el CEN publica 24 filas, y la `hora` 1 (00:00 local, inexistente) trae `demanda_neta_mwh = 0.0`. El crudo la conserva; en el parquet normalizado la excluyo (no tiene instante UTC y `load_target` exige `ts_utc` único), así ese día queda con 23 filas. `dst_ambiguo = True`.
- Duplicados: se deja la fila de `descargado_el` más reciente por (`fecha_local`, `hora_cen`[, `barra`]).

## Generación por central y baterías

Código: `src/energia/ingest/generacion.py` (`python -m energia.ingest.generacion descargar|consolidar|qc`). Recurso `generacion-real/v3`, un día por consulta (`pageSize=10000`, ≈4 páginas, ≈36.000 filas/día en 2026), caché por página en `data/raw/coordinador/generacion-real/`. Reanudable.

**Convención (medida 2026-06-10).** Las filas `tipo_tecnologia='BESS'`, `subtipo_tecnologia='Retiro'` son la CARGA de las baterías, con signo positivo en `gen_real_mw`; la suma de todas las filas es `gen_bruta_mwh` de demanda-neta (2026-06-10: Σ diaria 289.936 vs 289.984 MWh, −0,017 %). Entonces `demanda_con_sae = gen_total − carga_bess` (a las 13 h del 2026-06-10: 14.157,4, igual al récord oficial 14.157,5), `demanda_sin_sae = demanda_con_sae − carga_bess`, `descarga_bess = Σ BESS 'Inyección'`. Los textos vienen con codificación rota (`Inyecci�n`, `E�lica`); se normalizan (sin tildes ni `�`, minúsculas) antes de clasificar. Geotérmica y otras quedan solo en `gen_total`.

**Salidas** (`data/interim/coordinador/`): `generacion_agregada/AAAA-MM.parquet` (horario; columnas `ts_utc, fecha_local, hora_cen, dst_ambiguo, gen_total, carga_bess, descarga_bess, gen_solar, gen_eolica, gen_hidro, gen_termica, n_filas, descargado_el`; hora con la convención de `load_history.cen_to_utc`, la hora fantasma del día de 23 h se descarta), `AAAA-MM_tecnologia.parquet` (suma horaria por tipo y subtipo normalizados, formato largo), `AAAA-MM_negativos.parquet` (las 200 filas más negativas de cada día, con central y coordinado), `generacion_horaria.parquet` (consolidado con `demanda_con_sae`, `demanda_sin_sae`) y `_qc_vs_demanda_neta.csv` (Σ diaria `gen_total` vs `gen_bruta_mwh`, tolerancia ±0,5 %).

**Decisiones.** No se deduplican filas idénticas: en 2026-06-10 hay 79 pares idénticos (p. ej. HE ANTUCO hora 11) que son unidades distintas bajo una misma central; deduplicar empeora el cuadre con demanda-neta (Σ 0,9974 vs 0,9998). Ritmo: una llamada cada 4,2 s (decisión de Tomás), registro en `data/raw/coordinador/_llamadas_generacion.log`; no impongo el tope de 60/h de la SINTESIS (el proceso de pronóstico lleva su propio registro). Orden: 2026-07-01..09-30 (calibración), meses de control (2024-12, 2025-06, 2025-08, 2025-09, 2025-12, 2026-03, 2026-06), 2026-09-24..30, 2023-01-01→ayer, 2018–2022.

**Estado y discrepancias:** ver la sección siguiente, actualizada al cerrar cada corrida (ver `_qc_vs_demanda_neta.csv` para el detalle por día). Al 2026-12-13 16:40 la corrida inicial iba en 2026-07 con respuestas 504 frecuentes del API (cada reintento espera hasta 2 min), lo que baja el rendimiento a ≈3 días cada 10 min.
