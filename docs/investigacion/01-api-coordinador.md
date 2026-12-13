# 01 — API y fuentes de datos del Coordinador Eléctrico Nacional

Fecha de consulta de todas las fuentes: **2026-12-13**. Investigación hecha solo con lectura web. No registré cuentas, no hice llamadas con clave y no descargué datos masivos.

Estados usados:
- **verificado**: lo dice textualmente una fuente primaria (del CEN) o código público que hoy funciona.
- **no verificado**: lo dice una sola fuente secundaria, o es una inferencia mía.
- **contradice el PLAN**: choca con lo que hoy dice `PLAN.md`, secciones B.1 y B.4.1.

---

## 0. Resumen ejecutivo

1. **Los recursos v1/v2 (estilo `/api/v2/recursos/...`) quedaron congelados a mediados de mayo de 2026.** Desde el 13 al 15 de mayo de 2026 devuelven `200` con `data: []` / `aggs: []`. Lo reportan dos proyectos independientes: `demandasistemareal` (DemandCast) y `generacion_centrales_tecnologia_horario` (Electricity Maps). **contradice el PLAN** (B.4.1 arma toda la tabla sobre rutas v2).
2. **Las rutas vivas son las de estilo v3/v4 (`/<recurso>/vN/findByDate`)**, en el host `https://sipub.api.coordinador.cl`, con `user_key` en la query string. Dos repos las usaban con éxito en nov.–dic. de 2026:
   - `generacion-real/v3/findByDate` (Electricity Maps, fusionado el 2026-12-08);
   - `pronosticos-demanda-corto-plazo/v4/findByDate`, `demanda-neta/v4/findByDate`, `demanda-real-estimada/v4/findByDate`, `costo-marginal-real/v4/findByDate`, `energia-no-suministrada/v4/findByDate`, etc. (NicolasPozo).
3. **No encontré en la API viva una serie de "demanda real del sistema" agregada.** El endpoint `demanda-real-estimada/v4` entrega retiros por barra, suministrador y cliente (~400.000 filas por día) y llega con 1–2 meses de desfase. La serie sistémica real reciente solo aparece en una app Qlik de la web, con ventana móvil de unos 92 días, y los términos del sitio prohíben extraerla con herramientas automatizadas sin autorización.
4. **Términos de uso del sitio:** prohíben "utilizar herramientas automatizadas para extraer datos masivos (scraping) sin autorización expresa del Coordinador" y la redistribución con fines comerciales. Permiten la descarga para uso "personal o académico" y la cita con fuente. Para la API no encontré términos propios, porque el portal no se pudo leer. Hay que **pedir autorización por escrito** antes de un GitHub Actions diario.
5. **Límites reales:** páginas de hasta 10.000 filas (con 15.000 o 20.000 responde 502). El gateway deja pasar ~1 solicitud cada 3–4 s y responde 429 al resto. El orden de las filas no es estable entre páginas, así que hay que deduplicar. La numeración de páginas empieza en 0 o en 1 según el endpoint. A veces responde 403 transitorio con una clave válida.
6. **Base de Programación:** el pronóstico usado por la programación de corto plazo es el archivo `Nod_Load.csv` ("previsión de demanda en cada una de las barras del modelo"), dentro de la base PLEXOS del programa diario. El portal antiguo de programas de operación dejó de actualizarse (operativo hasta el 31-01-2026). Lo reemplaza `https://programa.coordinador.cl/`, una aplicación JavaScript cuyo contenido no pude leer.

---

## 1. Acceso y estilos de API

| Afirmación | Fuente | Estado |
|---|---|---|
| Las APIs de "Servicios Públicos" (las del SIP) usan **API Key** y se registran en `https://portal.api.coordinador.cl`. Texto literal: "El uso no quedará sujeto a aprobación del Coordinador Eléctrico Nacional y quedará activo de forma inmediata". Son APIs "destinadas a consultar información al menos con un desfase de 1 día". | CEN, "Uso de APIs", Ingeniería de Software y Arquitectura, https://cartas.coordinador.cl/download_anexos/66c7447c35635715c87c4271/0 | **verificado** |
| El portal tiene un plan "Plan Consulta de Datos — Sistema de Información Pública", además de planes de Planificación, Operación, Medidas PRTME y Mercados. Hay un plan "Recepción Pronósticos" (Mercados) que requiere aprobación. | mismo documento, Figura 1 | **verificado** |
| La guía del SIP v2.0 (julio de 2023) marca muchos recursos v2 como "[API DEPRECADA]": "a partir de Julio 2023 no se dará más soporte a estas apis … No obstante, estas seguirán activas y se informará con tiempo el plan de salida". | https://www.coordinador.cl/wp-content/uploads/2023/11/Uso_Api_SIP__Sistema_Informacion_Publica_-v2.0.pdf (p. 7) | **verificado** |
| Base de la guía: `https://sipub.api.coordinador.cl`. Rutas v2: `/api/v2/recursos/<recurso>/` y `/slices/`, con filtros `limit` y `offset` y 20 filas por defecto. Rutas nuevas: `/<recurso>/v3/findAll` o `/findByDate`, con `startDate`, `endDate`, `page`, `pageSize` y `user_key`. | misma guía, pp. 10–15, 33–35, 48 | **verificado** (como documentación de 2023) |
| Errata de la guía: el ejemplo de la p. 10 usa `/api/recursos/v2/...` y el de la p. 13 usa `/sipub/api/v2/recursos/...`. La forma del Anexo es `/api/v2/recursos/...`. | misma guía | **verificado** |
| Límite documentado en 2023: "60 consultas cada una hora por defecto", configurable por cuenta. Responde 429 al exceder el límite y 502/504 ante caída o consultas costosas. | misma guía, pp. 8, 10–11 | **verificado** como documentación. El comportamiento real de 2026 es distinto (ver §4). |
| La documentación viva del portal está en `https://portal.api.coordinador.cl/documentacion?service=sipubv2`, y la especificación Swagger en `https://sipub.api.coordinador.cl/swagger/spec/sip.json`. | PR 8942 de electricitymaps-contrib; `nodos/endpoints.py` de NicolasPozo | **verificado** que la citan. No pude leerlas: el portal falla por certificado TLS y la especificación responde 403 sin clave. |
| La página `coordinador.cl/desarrollo/documentos/sistema-de-informacion-publica/api-publica-del-sip/` hoy responde 404. | consulta directa | **verificado** |

### 1.1 Qué está vivo en 2026

| Host / estilo | Estado en dic. 2026 | Evidencia |
|---|---|---|
| `sipub.coordinador.cl/api/v1/recursos/demandasistemareal` (sin `.api`) | **Congelado**: sin datos después del **2026-05-13 09:00**; devuelve `{"data": [], "aggs": []}` | DemandCast, issue #262, abierto el 2026-10-15 y cerrado el 2026-11-10: https://github.com/open-energy-transition/demandcast/issues/262. **verificado** (lo afirma el reporte; yo no lo llamé) |
| `generacion_centrales_tecnologia_horario` en `sipub.coordinador.cl` y en `sipubv1.api.coordinador.cl` | **Congelado** desde ~2026-05-15 (`aggs: []`) | PR 8942, https://github.com/electricitymaps/electricitymaps-contrib/pull/8942 (fusionado el 2026-12-08). **verificado** (reporte) |
| v2 `sipub.api.coordinador.cl/api/v2/recursos/...` | **Desconocido; probablemente congelado.** Nadie reporta usarlo con éxito en 2026, y los dos casos v1 se congelaron a la vez. | inferencia. **no verificado**. **contradice el PLAN**, que lo da como estilo principal |
| v3 `sipub.api.coordinador.cl/generacion-real/v3/findByDate` | **Vivo**, con historia "back to at least 2018" | PR 8942 y parser `CL.py`. **verificado** |
| v4 `sipub.api.coordinador.cl/<recurso>/v4/findByDate` | **Vivo** (en uso en el backtest de jul.–sep. de 2026; un comentario del código menciona un 403 transitorio el 9-dic-2026) | `nodos/endpoints.py` y `nodos/sip.py` de https://github.com/NicolasPozo/Mapa-coordinador-electrico-nacional. **verificado** (código público) |

---

## 2. Rutas por dato

Host: `https://sipub.api.coordinador.cl`. Siempre con `?user_key=...`.

| Dato | Ruta viva (recomendada) | Ruta en la guía 2023 | Estado |
|---|---|---|---|
| **Demanda real del sistema (agregada)** | **No encontré ninguna ruta viva.** El v1 `demandasistemareal` está congelado desde 2026-05-13. | v2 `/api/v2/recursos/demanda_sistema_real/` (campos `fecha`, `hora`, `demanda` [MWh]); no tenía versión "nueva" en la guía | **contradice el PLAN** (fila 1 de B.4.1) |
| **Demanda programada del sistema (pronóstico oficial)** | `pronosticos-demanda-corto-plazo/v4/findByDate` (alias `pronostico`). Según el README, "Pronóstico horario de demanda por barra (MWh)", campo `id_barra_info`; el CEN "los reemite", así que se vuelve a pedir. Hay que sumar barras para obtener el sistema. | v2 `/api/v2/recursos/demanda_programada_sistema/` (deprecada); nueva `/demanda-programada/v3/findAll` ("proyección del consumo total del SEN en MW y por hora y barra, para el día siguiente. Información actualizada de forma diaria (4 am.)", campos `fecha`, `hora`, `demanda`) | v4: **verificado** (código). Vigencia de v3 `demanda-programada`: **no verificado**. Ruta v2: **contradice el PLAN** |
| Pronóstico de mediano plazo | `pronosticos-demanda-mediano-plazo/v4/findByDate` | — | **verificado** (código) |
| Demanda por barra (programada) | La misma `pronosticos-demanda-corto-plazo/v4` (por barra) | v2 `demanda_programada_barra/` + `demanda_programada_llaves/` (deprecadas) | **verificado** (código) |
| **Retiros por barra / demanda real por barra** | `demanda-real-estimada/v4/findByDate` (alias `demanda-real`): "Retiros por barra, suministrador y cliente", ~400.000 filas/día, publicado por mes completo con 1–2 meses de desfase; la paginación parte en `page=0` | v2 `/api/v2/recursos/retiros_barras/` (campos `propietario_mnemotecnico`, `suministrador_mnemotecnico`, `cliente_mnemotecnico`, `barra_mnemotecnico`, `retiro_ajustado` [kWh], `retiro_ajustado_valorizado`, `fecha`, `hora`) | v4: **verificado** (código + README). Que sume a la demanda sistémica: **no verificado** |
| Demanda neta | `demanda-neta/v4/findByDate`: "Demanda neta horaria del sistema", llega hasta hoy (parcial); paginación desde `page=1`. Según el diccionario web, la demanda neta es "Generación total − Generación ERNC (multiplicada por factor ERNC)": **no es demanda menos solar**. | — | **verificado** (código + diccionario B43) |
| **Generación real por central** | `generacion-real/v3/findByDate` (`startDate=endDate=día`, `pageSize≤10000`, `page` desde 1). Campos: `id_opreal`, `fecha_hora`, `gen_real_mw`, `tipo_tecnologia`, `subtipo_tecnologia` (BESS: "Retiro"/"Inyección"), `factor_ernc`. Control: `/generacion-real/v3/getDailySum`. | v2 `generacion_centrales/` (deprecada); nueva `/generacion-real/v3/findAll` | **verificado** |
| Costo marginal real | `costo-marginal-real/v4/findByDate` (desfase ~1 semana; ~158.000–160.000 filas/día; campo `id_info` = id de barra en Infotécnica) | `/costos-marginales-reales/v3/findByDate` (campos `barra_transf`, `cmg_mills_kwh_`, `fecha_hora`, `version` "REAL-DEF", `tipo` "DEFINITIVO") | v4: **verificado** (código); v3: documentado |
| Costo marginal en línea | `costo-marginal-online/v4/findByDate` | — | **verificado** (código) |
| Costo marginal programado | **no verificado** en v4 | `/costo-marginal-programado/v3/findAll` | **no verificado** |
| Energía no suministrada | `energia-no-suministrada/v4/findByDate` (margen de 30 días en el código) | v2 `/api/v2/recursos/energia_no_suministrada/` (campos `fecha`, `hora`, `descripción`, `causa`, `consumos_afectados` [MW], `ens` [MWh], `region`, …) | v4: **verificado** (código) |
| **Mantenimientos** | **No encontré ninguna ruta viva.** | v2 `/api/v2/recursos/programas_de_mantenimiento/` (campos `instalacion_mnemotecnico`, `tarea`, `fecha_inicio`, `fecha_termino`, `fecha_actualizacion`, `postergable`) | **no verificado**: probablemente congelado como el resto de v2. **contradice el PLAN** si se da por disponible |
| Potencia transitada | `potencia-transitada/v4/findByDate` | v2 `potencia_transitada/` | **verificado** (código) |
| Desviación generación real vs. programada | **no verificado** en v4 | `/desviacion-generacion-programada/v3/findAll` (`generacionReal`, `generacionProgramada`) | **no verificado** |
| Inyecciones por barra | **no verificado** | v2 `inyecciones_barra/` | **no verificado** |
| Contratos de suministro | **no verificado** | v2 `contratos_de_suministro_vigentes/` (`tipo`: L, R, C, LD) | **no verificado** |
| Barras / Infotécnica | `api-infotecnica.coordinador.cl/v1` (pública, sin clave según el README) | v2 `/api/v2/recursos/infotecnica/barras/` | **verificado** (README) |

La tabla de v4 sale de `nodos/endpoints.py` (NicolasPozo), consultado el 2026-12-13. El código define estos "márgenes" de provisionalidad, en días: pronostico 1, pronostico-mediano 1, demanda-neta 3, demanda-real 70 (refresco cada 168 h), cmg-real 10, cmg-online 1, ens 30, potencia-transitada 10. Indican **cuánto tarda en estabilizarse cada recurso** según la experiencia de ese autor. **no verificado** como dato oficial.

---

## 3. Histórico y retraso de publicación

| Recurso | Histórico | Retraso | Fuente / estado |
|---|---|---|---|
| `generacion-real/v3` | "History back to at least 2018" | Las horas llegan ~3 h tarde, las centrales grandes primero; se completan al día siguiente. Los PMGD siguen llegando durante ~6 días (<1 % de la energía). | `CL.py`, PR 8942. **verificado** |
| `pronosticos-demanda-corto-plazo/v4` | Llega hasta "mañana" | Se publica en D−1 y **se reemite** | NicolasPozo. **verificado** (README). La hora exacta de publicación (la guía 2023 dice "4 am" para `demanda-programada/v3`): **no verificado** |
| `demanda-neta/v4` | — | Hoy, parcial | NicolasPozo. **verificado** |
| `demanda-real-estimada/v4` | — | Mes completo, 1–2 meses de desfase | NicolasPozo. **verificado** |
| Demanda real en la web (Qlik) | Ventana móvil de ~92 días (~3 meses) | "Los datos de un mes calendario se oficializan y publican a partir del día 20 del mes siguiente" | Página Demanda Real: https://www.coordinador.cl/operacion/graficos/operacion-real/demanda-real/ ; DemandCast #262. **verificado** |
| v1 `demandasistemareal` | 2016 → **2026-05-13** | congelado | DemandCast #262; Awesome-Electricity-Demand. **verificado** (reporte) |

**Consecuencia para la compuerta (B.1.2):** con la API viva **no hay demanda real horaria del sistema hasta D−2**. Las opciones son:
- (a) reconstruirla desde `generacion-real/v3`, que se completa en ~1 día;
- (b) usar `demanda-neta/v4`, que no es lo mismo: es generación total menos ERNC;
- (c) pedir acceso o autorización al CEN.

El PLAN asume (B.1.2 y B.4.1 fila 1) que la demanda real hasta D−2 está disponible. **contradice el PLAN**.

---

## 4. Límites y quirks medidos por otros

| Quirk | Fuente | Estado |
|---|---|---|
| Página máxima: 10.000 filas. Con 15.000 responde 502 (EM); con 20.000, 502 (NP). EM usa 10.000 y 9.000 alternados. | PR 8942 / `CL.py`; `nodos/sip.py` | **verificado** (coincide con el PLAN) |
| El gateway deja pasar **~1 solicitud cada 3–4 s** y responde 429 al resto, **incluso en solicitudes secuenciales**. El límite no está publicado. | `CL.py` | **verificado**. **contradice el PLAN** en el detalle: el PLAN dice "~2 s entre llamadas", y NP usa 2 s con reintentos. Conviene planificar con 3–4 s |
| Reintentos: EM usa 10 intentos, backoff 2, máximo 60 s y jitter de 5 s sobre 429/500/502/503/504. NP usa 6 intentos; ante 429 espera `30·2^n` s (máx. 600); ante 502/504 reintenta dos veces y luego divide la página a la mitad (mínimo 500). | ídem | **verificado** |
| **Orden no estable entre páginas**: filas duplicadas u omitidas en los bordes de página (8–141 por día en pruebas). EM deduplica por `(id_opreal, fecha_hora)`, cuenta las filas esperadas con `pageSize=1` → `totalPages`, y repite con otra página si faltan. | PR 8942 | **verificado**. **No está en el PLAN** |
| Con `startDate ≠ endDate` se devuelve el rango más la primera hora de `endDate`; conviene consultar un día a la vez. | PR 8942 | **verificado** |
| La clave solo se acepta en la query string; el gateway la rechaza como header. Hay que enmascararla en los logs. | PR 8942 | **verificado** |
| La numeración de páginas depende del endpoint: `costo-marginal-real` y `demanda-real-estimada` parten en 0; `pronostico` y `demanda-neta` parten en 1 (con page=0 devuelven lo mismo que page=1). | `nodos/sip.py` | **verificado** (coincide con el PLAN) |
| Claves de respuesta en v3/v4: `data` y `totalPages`. La guía 2023 decía `content` y `totalElements`. | `CL.py`, `sip.py` vs. guía 2023 | **verificado** |
| 403 transitorio con una clave válida ("visto el 9-dic-2026, se resolvió en un minuto"). | `nodos/sip.py` | **verificado** (comentario de código) |
| Cambio de hora: la API reporta 24 horas siempre. El día en que se adelanta el reloj trae una hora fantasma que cae en el mismo instante UTC que la siguiente. | `CL.py` | **verificado** |
| Un día de generación real son ~33.000 filas (~1 min de descarga); una semana tomó 447 s. Un día de retiros son ~400.000 filas (~41 consultas). | PR 8942; NP | **verificado** |
| "Filas idénticas pueden ser medidores distintos" en retiros: no deduplicar. | NP README | **verificado** (README) |

Volumen: con ~1 solicitud cada 3,5 s, un día de retiros (~41 páginas) toma ~2,5 min. 24 meses (~730 días) serían ~30.000 solicitudes, ~29 h de descarga continua. Es un cálculo mío.

---

## 5. Términos de uso

**Sitio web `coordinador.cl`**, "Términos y condiciones", https://www.coordinador.cl/terminos-y-condiciones/ (sin fecha visible). Citas textuales:

- Sección 3, Uso permitido. Prohibido: *"Utilizar herramientas automatizadas para extraer datos masivos (scraping) sin autorización expresa del Coordinador."*
- Sección 4, Propiedad intelectual. Permitido: *"Descargar información pública para uso personal o académico."* y *"Citar la información, siempre indicando claramente la fuente."*
- Sección 4. Prohibido: *"La venta, reventa, distribución o reproducción con fines comerciales sin autorización previa de los contenidos del sitio."* y *"Cualquier modificación o uso que altere el sentido o integridad de la información."*
- Sanción: *"El incumplimiento de estas prohibiciones facultará al Coordinador para restringir y/o bloquear el acceso al usuario."*
- No hay licencia formal (ni CC ni similar).

Estado: **verificado**.

**API (portal.api.coordinador.cl):** no encontré términos propios. El portal no se pudo leer por un error de certificado TLS y no me registré. El documento "Uso de APIs" solo dice que el plan SIP no requiere aprobación. **no verificado**.

**Lectura para el proyecto (interpretación, no asesoría legal):**
- Un proyecto académico o personal sin fines de lucro, que cita la fuente, cae dentro de lo permitido para **descargar**.
- Un job diario automatizado contra la **API** con clave emitida por el CEN es un acceso sancionado por el propio CEN. No es scraping del sitio, pero si se descargan retiros masivos puede leerse como "extracción masiva". Lo prudente es pedir autorización por escrito.
- Automatizar la **app Qlik** o el sitio sin autorización está prohibido de forma explícita. DemandCast decidió no hacerlo por esta razón (#262, comentario del 2026-11-10).
- **Redistribuir derivados** (marcador público, métricas, gráficos) no comerciales y con cita parece permitido. Publicar las series crudas del CEN en el repo no está autorizado de forma explícita. Hay que evitar republicar la serie cruda y publicar solo métricas y pronósticos propios.
- Awesome-Electricity-Demand clasifica estos datos como 🟡 "Personal or academic use with attribution" (https://github.com/open-energy-transition/Awesome-Electricity-Demand). **verificado**.

---

## 6. Base de Programación y descargas web

| Afirmación | Fuente | Estado |
|---|---|---|
| La Norma Técnica obliga a publicar la Proyección Centralizada de Demanda usada en cada etapa como parte de la Base de Programación. | NT Programación de la Operación, CNE 2025: https://www.cne.cl/wp-content/uploads/2025/04/2025.03-PROGRAMACION-DE-LA-OPERACION.pdf (vía búsqueda) | **verificado** (coincide con el PLAN B.1.1) |
| La programación de corto plazo (PCP) usa PLEXOS y corre a diario en D−1 para el día N. El horizonte es "una semana, iniciando a las 00:00 horas del día siguiente". La demanda entra en **`Nod_Load.csv`**: "Previsión de demanda en cada una de las barras del modelo". La PID (intradiaria) también usa `Nod_Load.csv` y corre "por evento" el día N. | Minuta GM-DPRO Nº04-2025 (mayo 2025), pp. 7, 10, 11, 15: https://www.coordinador.cl/wp-content/uploads/2025/05/Minuta_GM-DPRO_No04-2025_Bases_de_la_Programacion_de_la_Operacion.pdf | **verificado** |
| Las bases PLP (largo y mediano plazo) traen la demanda por bloques y barras en `plpdem.dat`. | misma minuta | **verificado** |
| Programas de operación desde oct. 2021: https://www.coordinador.cl/operacion/documentos/programas-de-operacion-2021 (consulta por rango de hasta 30 días). La página avisa que "dejará de actualizarse y solo estará operativa hasta el 31-01-2026" y remite al **nuevo portal https://programa.coordinador.cl/**. | consulta directa | **verificado**. El contenido del nuevo portal (si publica `Nod_Load.csv` y si exige login) es **no verificado**, porque es una aplicación JS |
| Histórico anterior a oct. 2021: https://www.coordinador.cl/operacion/documentos/programas-de-operacion/ con ZIP/7z anuales, p. ej. `https://www.coordinador.cl/wp-content/uploads/2022/11/PROGRAMA-DIARIO-2018.zip`, `…/PROGRAMA-DIARIO-2019.7z`, `…/PROGRAMA-DIARIO-2017.7z` (SEN desde 21-nov-2017). | consulta directa | **verificado** (existencia de los enlaces). Que contengan la demanda: **no verificado** |
| Demanda Programada (PCP), https://www.coordinador.cl/operacion/graficos/operacion-programada/demanda-programada/ : botón "Exportar" a CSV, gráfico en "marcha blanca". Según el diccionario 2022, la descarga es TSV mensual con `Fecha`, `Hora` y `Demanda` (demanda programada del sistema, MWh/h), con fuente "Datos procesados desde Pronóstico centralizado de demanda". | consulta directa; Diccionario B43-DIN-01, 02-11-2022, p. 4: https://www.coordinador.cl/wp-content/uploads/2022/11/B43-DIN-04-Diccionario-de-Datos-Web-SIP.pdf | **verificado** |
| Desviación de la Demanda Programada: https://www.coordinador.cl/operacion/graficos/desviacion-de-la-operacion-programada/desviacion-de-la-demanda-programada/ . Hoy muestra **"Gráfico en mantención"**, sin descarga. El diccionario de 2022 describía un TSV mensual. | consulta directa; diccionario p. 10 | **verificado**. **contradice el PLAN** (fila 4 de B.4.1: hoy no se puede descargar) |
| Demanda Real (web): según el diccionario, TSV diario con "Demanda Sistémica Real (Plataforma Operación Real)" (`Fecha`, `Hora`, `Demanda` MWh/h), más retiros diarios por barra, retiros horarios por barra, suministrador y cliente, y demanda neta. En 2026 la página carga una app Qlik: `https://qap-prd.coordinador.cl/ext/extensions/mashup_demanda_real/mashup_demanda_real.html` (anónima, exporta, ventana de ~92 días). | diccionario pp. 5–6; DemandCast #262 | Diccionario: **verificado**. App Qlik: **verificado** por reporte de terceros; no la abrí |
| Definición oficial: "Demanda Real — Demanda bruta de energía eléctrica del SEN. Fuente de origen: Plataforma Operación Real / Balance de Transferencias de Energía." | diccionario p. 5 | **verificado** |
| Archivo público sin clave de generación horaria histórica: `https://www.coordinador.cl/wp-content/uploads/2026/05/CEN-hist_gen_de_energia_por_hora_26.xlsx` (listado en Reportes y Estadísticas). Lo usa el repo `pronostico-demanda-chile`. | https://www.coordinador.cl/reportes-y-estadisticas/ ; https://github.com/Crisvela67/pronostico-demanda-chile | **verificado** (enlace listado); contenido y cobertura **no verificado** |
| Plataforma OpReal (`https://opreal.coordinadorelectrico.cl/login`) requiere login. | Reportes y Estadísticas | **verificado** |

Alternativas sin clave que **no** revisé a fondo: energiaabierta.cl (CNE) y los balances de transferencias mensuales del sitio. **no verificado**.

---

## 7. Repos públicos revisados

- **electricitymaps-contrib, PR 8942** ("fix(CL-SEN): fetch production from Coordinador's SIP API"), fusionado el **2026-12-08**. Parser `electricitymap/contrib/parsers/CL.py`: `API_URL = "https://sipub.api.coordinador.cl/generacion-real/v3/findByDate"`, `PAGE_SIZES = (10_000, 9_000)`, `REFETCH_DAYS = 7`, `TIMEZONE = ZoneInfo("Chile/Continental")`. Los detalles están en §2 y §4. **verificado**.
- **NicolasPozo/Mapa-coordinador-electrico-nacional**: `nodos/endpoints.py` (rutas v4, citadas en §2), `nodos/sip.py` (`BASE_URL = "https://sipub.api.coordinador.cl"`, `LIMITE_POR_PAGINA = 10_000`, detección de la base de paginación, 2 s entre consultas). **verificado**.
- **Crisvela67/pronostico-demanda-chile**: no usa la API (dice "Requiere `user_key` (pendiente)"). Usa el XLSX público de generación horaria y archivos de demanda real descargados a mano ("se publican mensualmente, alrededor del día 20 del mes siguiente"). **verificado**.
- **open-energy-transition/demandcast, issue #262**: documenta el corte del v1 `demandasistemareal` el 2026-05-13 y la alternativa Qlik, que no usan por los términos. **verificado**.

---

## 8. Qué cambia en el plan

Propuestas concretas para `PLAN.md`:

1. **B.4.1, "Acceso"**: reemplazar "Conviven dos estilos de API (verificar cuáles siguen vivos)" por:
   > Los recursos v1/v2 (`/api/v2/recursos/...` y `sipub.coordinador.cl/api/v1/...`) están congelados desde ~13–15 de mayo de 2026. Se usan solo las rutas `https://sipub.api.coordinador.cl/<recurso>/v3|v4/findByDate?startDate=D&endDate=D&page=…&pageSize≤10000&user_key=…`, consultando un día a la vez.
2. **Rehacer la tabla de B.4.1** con las rutas vivas de §2:
   - fila 2 → `pronosticos-demanda-corto-plazo/v4/findByDate` (por barra; sumar para el sistema; guardar cada reemisión con su fecha de descarga);
   - fila 5 → `demanda-real-estimada/v4/findByDate`;
   - fila 6 → `generacion-real/v3/findByDate`;
   - fila 11 → `energia-no-suministrada/v4/findByDate`;
   - fila 12 → `costo-marginal-real/v4` y `costo-marginal-online/v4`;
   - fila 13 → `demanda-neta/v4` y `pronosticos-demanda-mediano-plazo/v4`.

   Marcar como **"sin ruta viva conocida"** las filas 1 (demanda real del sistema), 3 (llaves), 7, 8, 10 (mantenimientos) y 4 (desviación: el gráfico está en mantención).
3. **Nueva tarea B0 (bloqueante, antes de todo):**
   - Con la clave, descargar `https://sipub.api.coordinador.cl/swagger/spec/sip.json` y guardarlo en `data/reference/sip_swagger_<fecha>.json`. Es la lista oficial de rutas vivas y cierra todos los **no verificado** de §2.
   - Probar 1 día por endpoint y registrar `totalPages`, los campos y la base de la paginación.
4. **Variable objetivo (B.1.2 y B.4.1 fila 1)**: definir un plan A y un plan B.
   - **Plan A**: reconstruir la demanda sistémica como suma de `gen_real_mw` de `generacion-real/v3`, tratando la carga de BESS ("Retiro") como consumo según la definición oficial ("generación bruta … menos flujos en ciertas subestaciones").
   - Calibrar el plan A contra la serie v1 `demandasistemareal` 2016–2026-05-13. Hay que **descargarla ya, antes de que la apaguen del todo**, si aún responde para fechas antiguas.
   - Validar contra los MAPE de B.1.5.
   - **Plan B**: pedir al CEN la serie o la autorización para la app Qlik.
   - Documentar que `demanda-neta` = generación total − ERNC, **no** demanda.
5. **Compuerta**: anotar que la generación real se completa a ~1 día (PMGD ~6 días). La demanda "hasta D−2" es factible vía generación. La madrugada de D−1 llega con ~3 h de atraso y le faltan los PMGD.
6. **Límites (párrafo "Límites medidos")**: cambiar a "~1 solicitud cada 3–4 s (429 al resto, aun en secuencia); reintentos con backoff exponencial y jitter; páginas de 10.000 y 9.000; **deduplicar** por clave natural y verificar el conteo con `pageSize=1` → `totalPages`; 403 transitorios; un día a la vez; hora fantasma en el cambio de hora".
7. **Retiros (H3)**: con ~3,5 s por solicitud, 24 meses de retiros son ~30.000 solicitudes (~29 h). Es viable como carga inicial lenta, pero **pedir autorización antes**. Evaluar como alternativa los balances de transferencias mensuales.
8. **Base de Programación (fila 15)**: la fuente es `Nod_Load.csv` (base PLEXOS de la PCP, por barra, horizonte de una semana). Hoy se publica en `https://programa.coordinador.cl/`; el portal antiguo está congelado desde 31-01-2026, con histórico 2017–2019 en ZIP/7z. Tarea: revisar a mano si el nuevo portal expone `Nod_Load.csv` por día y si exige login. Sería la **fuente primaria del rival tal como se emitió**, mejor que la API, que se reemite.
9. **Términos y operación diaria**: añadir una sección "Licencia de datos" con las citas de §5.
   - Antes de activar GitHub Actions, **enviar una solicitud de autorización al CEN** (vía Oficina de Partes o el portal), describiendo el uso académico, el volumen y la frecuencia.
   - No commitear series crudas del CEN al repo público; publicar solo derivados con la cita "Fuente: Coordinador Eléctrico Nacional".
   - No automatizar la app Qlik.
   - Guardar la `user_key` como secreto y enmascararla en los logs.
10. **H1 (reproducir el MAPE oficial)**: el pronóstico de la API v4 se reemite. Para comparar con el emitido en D−1 hay que guardar **la primera versión descargada después de su publicación** y medir la hora de publicación real (la guía 2023 decía "4 am"; no verificado para v4). Si el pronóstico se publica antes de las 08:00, la compuerta de las 08:00 queda bien.
