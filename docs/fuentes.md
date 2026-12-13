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
| Costo marginal real | `costo-marginal-real/v4` | `limit`; página desde 0 | `id_info`, `barra_info`, `barra_transf`, `fecha_hora`, `hra`, `min`, `cmg_clp_kwh_`, `cmg_usd_mwh_`, `version` (11 cols) | Con datos desde 2025-10-15; **sin datos** en 2020, 2022 y 2024-06-15; 2018 respondió 404 | Con datos el 2026-11-25; sin datos el 2026-12-05, 12-09, 12-11 y 12-12. Retraso de 8 a 18 días | ~15.300–15.900 | vivo |
| Energía no suministrada | `energia-no-suministrada/v4` | `limit`; página desde 1 | `documento`, `id_interrupcion`, `fecha_interrupcion`, `punto_control`, `ens_mwh`, `comunas`, ... (26 cols) | Con datos el 2024-06-15 (561 filas); vacío en 2018–2022 y en las fechas de 2025–2026 probadas | No determinado: son eventos esporádicos, un día vacío no prueba retraso | 0 a cientos | vivo |
| Demanda programada (ruta nueva) | `demanda-programada/v3/findByDate` | — | — | — | — | — | **no existe** (404) |
| Demanda real del sistema, v2 | `/api/v2/recursos/demanda_sistema_real/` | exige "parámetros obligatorios" (400) que no pude deducir | — | — | — | — | responde 400; no verificado si tiene datos |
| Demanda programada del sistema, v2 | `/api/v2/recursos/demanda_programada_sistema/` | idem | — | — | — | — | responde 400; no verificado si tiene datos |
| Demanda real del sistema, v1 | `sipub.coordinador.cl/api/v1/recursos/demandasistemareal` | — | — | — | — | — | 403 en todas las fechas y con reintentos: **congelado o bloqueado** (el informe 01 lo da congelado desde 2026-05-13) |

## Quirks medidos (nuevos respecto del informe 01)

- **El parámetro de tamaño de página cambia según el recurso.** `generacion-real/v3` usa `pageSize`; los recursos v4 usan `limit`. El otro se ignora en silencio y devuelve 10 filas por página, sin error. Por eso mi primer sondeo con `pageSize` sobre los v4 midió `totalPages × 10`, no las filas exactas (corregido arriba con una llamada de control: pronóstico 3.336, demanda neta 24, ENS 561 con `limit=1`).
- `totalPages` con tamaño de página 1 equivale al número exacto de filas del día. Sirve como control de conteo.
- Un día sin datos devuelve `200` con `data: []` y `totalPages: 0` (no error).
- Errores transitorios vistos: 400 en `generacion-real` (2026-05-15; con la misma consulta repetida respondió 200), 404 en `costo-marginal-real` (2018-06-15 y 2026-12-12) y 403 en `costo-marginal-real`, todos con clave válida. El cliente reintenta 403/429/502/503/504 (hasta 5 veces); un 400/404 no se reintenta, así que hay que repetir la llamada a mano si se sospecha un falso negativo. El 404 de `costo-marginal-real` en 2026-12-12 y 2018 no está confirmado como definitivo.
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
