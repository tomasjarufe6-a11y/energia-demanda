# 06 — Pronóstico del costo marginal (CMg) del día siguiente

Investigador, 2026-12-15. Todas las fuentes se consultaron el **2026-12-15** salvo que se indique otra
fecha. Estados: **verificado** (lo leí en la fuente primaria), **no verificado** (indicio,
fuente secundaria o deducción mía) y **contradice el plan**.

Contexto leído (solo lectura): `docs/investigacion/SINTESIS.md` (D6, D9, D10) y `docs/fuentes.md`.

---

## 0. Resumen en cinco líneas

1. **La compuerta de las 08:00 de D−1 tiene respaldo normativo**: las baterías deben comunicar al
   Coordinador su programa de **retiros (carga) para el día siguiente "a más tardar a las 08:00"**
   (NT Art. 2-118). Para el Proyecto C se usa la misma compuerta que en el B.
2. **El CMg programado del día D (PCP hecha en D−1) llega después de la compuerta**: la PCP se
   empieza a más tardar a las 09:00 y sus resultados, con el **CMg programado de cada barra**, se
   publican a más tardar a las **18:00** (NT Arts. 2-41, 2-46 d, 2-47).
3. **Lo que sí está antes de la compuerta es la PCP de D−2**: su horizonte parte a las 00:00 de
   D−1 y la resolución es horaria los días 1 y 2, así que trae el **CMg horario de D como "día 2"**
   (NT Art. 2-42). Falta comprobar que el archivo histórico guarde ese segundo día; la exportación
   web parece guardar solo el "día siguiente".
4. **El CMg real llega tarde**: según `fuentes.md`, la API v4 muestra un retraso de 8 a 18 días y
   tiene datos solo desde el 2025-10-15. En operación solo existe el **CMg en línea**, que se
   determina a más tardar 15 minutos después de cada intervalo de cálculo (NT, definición 17).
   El backtest no puede usar el CMg definitivo de D−2 como si se hubiera conocido en D−1 sin
   declararlo.
5. **Métodos**: LEAR (epftoolbox) con un ensamble de ventanas de calibración cortas y largas, y una
   transformación asinh por la masa de horas cercanas a cero. Los modelos fundacionales empatan,
   pero no ganan. Lo que decide es el **valor para el despacho**, no el MAE (Lipiecki y Weron,
   2026).

---

## 1. Qué publica el CEN antes del día de operación

Fuente principal: CNE, *Norma Técnica de Coordinación y Operación del SEN, Capítulo de
Programación de la Operación*, marzo de 2025 (en adelante, "NT"):
https://www.cne.cl/wp-content/uploads/2025/04/2025.03-PROGRAMACION-DE-LA-OPERACION.pdf
(texto extraído con `pdftotext`).

| # | Afirmación | Fuente | Estado |
|---|---|---|---|
| 1.1 | La PCP se modela a diario y **"debiendo iniciar su elaboración, a más tardar, a las 09:00 horas de cada día"**. | NT Art. 2-41 | **verificado** |
| 1.2 | Horizonte de la PCP: "al menos, una semana, considerando su inicio a las 00:00 del día siguiente"; **resolución horaria "el primer y segundo día"** y 5 bloques diarios después. | NT Art. 2-42 | **verificado** |
| 1.3 | Los resultados de la PCP contienen, para todo el horizonte, entre otras cosas: inyecciones de cada central, SAE y CAB; retiros de los SAE; **"d. Costo Marginal Programado en cada una de las barras del modelo"**; cotas de embalses; flujos de líneas con sus límites; mantenimientos; reducción de generación renovable; costo de oportunidad de la energía gestionable; estado de carga de los recursos gestionables. | NT Art. 2-46 | **verificado** |
| 1.4 | Publicación: **"a más tardar a las 18:00 horas del día de modelación de la etapa PCP"**, con la Base de Programación; puede publicarse más tarde si se justifica en el Informe Mensual. | NT Art. 2-47 | **verificado** (norma). La hora efectiva de cada día: **no verificado** |
| 1.5 | La PID (intradiaria) se corre **solo ante eventos** relevantes; su horizonte cubre el resto del día y el día siguiente; publica el CMg programado por barra a más tardar a la hora siguiente; **reemplaza a la PCP** mientras esté vigente. | NT Arts. 2-51, 2-52, 2-56 d, 2-57, 2-58 | **verificado** |
| 1.6 | **Baterías:** "deberán, diariamente y a más tardar a las 08:00 horas, comunicar al Coordinador un programa de retiros para el día siguiente". Las que se dedican al arbitraje pueden pedir **operación centralizada**: entonces el Coordinador fija los retiros en la PCP o la PID. | NT Arts. 2-118, 2-119 | **verificado** |
| 1.7 | Pronóstico centralizado solar y eólico del Coordinador: cada hora, con horizonte de 48 h (P50 como mínimo) (Art. 2-97); y "a más tardar a las 9:00" para los días siguientes, con 10 días de horizonte (Art. 2-98). La información para los indicadores, incluido el pronóstico de 48 h y el de los días siguientes, se publica **con el Informe Mensual** (Art. 2-94, último inciso). | NT Arts. 2-94, 2-97, 2-98 | **verificado** (norma). Que exista un archivo histórico descargable: **no verificado** |
| 1.8 | Definiciones: CMg en línea = valor de cada intervalo de **15 minutos**, "se determina a más tardar quince minutos después de finalizado el Periodo de Cálculo"; CMg real = se obtiene del CMg en línea "una vez que se han resuelto las observaciones" y es **el que se usa para valorizar la energía**. | NT, Título 1-1, definiciones 16–18 | **verificado** |
| 1.9 | La PCP usa PLEXOS. Archivos de entrada que sirven como variables: `Nod_Load.csv` (demanda por barra), `Gen_FixedLoad.csv`, `Fuel_Price.csv`, `Gen_HeatRate.csv`, `Lin_MaxRating.csv`, `Gen_UnitsOut.csv`, `Hydro_StoWaterValues.csv`, `BESS_IniValue.csv`, entre otros. | Minuta GM-DPRO Nº04-2025, pp. de la PCP: https://www.coordinador.cl/wp-content/uploads/2025/05/Minuta_GM-DPRO_No04-2025_Bases_de_la_Programacion_de_la_Operacion.pdf | **verificado** (lista de archivos). Que `Gen_FixedLoad.csv` sea el perfil solar y eólico pronosticado: **no verificado** (lo deduzco por el nombre) |
| 1.10 | La web tiene "Costo Marginal Programado (PCP)", "Generación Programada Horario por Central (PCP)", "Demanda Programada (PCP)" y "Cotas de Embalses Programadas" (esta última "en mantención"). La página de CMg programado tiene botón "Exportar" (CSV) y está "en marcha blanca". | https://www.coordinador.cl/operacion/graficos/operacion-programada/ y …/costo-marginal-programado/ | **verificado** (existencia). Contenido y profundidad del CSV: **no verificado** |
| 1.11 | Diccionario de datos (2022): el CMg programado es "el costo marginal de energía horario para un conjunto de barras del SEN" **"para el día siguiente"**; TSV mensual con `Id Barra`, `Nombre Barra`, `Fecha`, `Hora`, `CMg programado`. Existe además "Desviación de los Costos Marginales Programados" (real vs programado por barra, TSV mensual). | B43-DIN-01, 02-11-2022, §5.2.1.4 y §5.2.3.2: https://www.coordinador.cl/wp-content/uploads/2022/11/B43-DIN-04-Diccionario-de-Datos-Web-SIP.pdf | **verificado** (documento de 2022). Que siga igual en 2026: **no verificado** |
| 1.12 | El portal de programas de operación por día (2021 en adelante) quedó **congelado al 31-01-2026** y lo reemplaza https://programa.coordinador.cl/ (aplicación JS que no pude leer; consulta de hasta 30 días). Systep confirma "el retraso en la actualización del formato del Programa de Operación del Coordinador, cuya versión anterior se mantuvo vigente hasta el 31-01-2026". | https://www.coordinador.cl/operacion/documentos/programas-de-operacion-2021 ; Systep, Reporte mensual, abril de 2026, p. 5: https://systep-storage.sfo3.digitaloceanspaces.com/uploads/2026/04/202603_Systep_Reporte_Sector_Electrico.pdf | **verificado** |
| 1.13 | API: la ruta `/costo-marginal-programado/v3/findAll` aparece en la guía antigua y `costo-marginal-online/v4` en el código de terceros. No encontré una ruta v4 de CMg programado. | `docs/investigacion/01-api-coordinador.md` §2 | **no verificado** (pendiente de sondeo con la clave, ≤ 5 llamadas) |

**¿Cuán bueno es el CMg programado como pronóstico del real?** No encontré ningún estudio público
que lo cuantifique para el SEN (búsquedas del 2026-12-15 sin resultados). Hay dos indicios:
- El gráfico "Desviación de los Costos Marginales Programados" existe para medirlo (1.11).
- Una memoria de la U. de Chile reporta diferencias medias de ~13,6 % en el CMg entre la simulación
  y la operación, en tres zonas, para el 80 % de las horas; es una simulación anual, no la PCP
  (https://repositorio.uchile.cl/handle/2250/203313). Solo lo vi en el resumen del buscador:
  **no verificado**.

**Conclusión:** se mide con nuestros datos. Es la primera tarea de la escalera (§4, nivel 1).

---

## 2. Determinantes del CMg chileno y si se observan antes de la compuerta

| Determinante | Evidencia | ¿Observable a las 08:00 de D−1? ¿Desde dónde? | Estado |
|---|---|---|---|
| **Solar** (CMg bajo de día) | Systep: las tecnologías de costo cero "concentran gran parte de su generación en horas de sol" y dejan "altas diferencias de costos marginales entre las horas diurnas y nocturnas"; los BESS cargan de 9:00 a 18:00 (máx. 1.386 MW a las 13:00) y descargan de noche (peak de 1.274 MW en la hora 22), feb-2026 (Reporte abril 2026, pp. 2–3). El informe del Ministerio usa "horas solares" = 08:00–18:59. | Sí: radiación de Open-Meteo **Single Runs ECMWF 00z de D−1** (la misma regla D9); pronóstico centralizado del CEN de D−2 (1.7); generación programada de la PCP de D−2. | **verificado** (Systep); que el CMg llegue exactamente a 0 y con qué frecuencia por barra: **no verificado** (se mide) |
| **Saturación de BESS** (aplana la noche) | Systep: la carga sincronizada "aplana los costos marginales nocturnos, comprimiendo el diferencial"; 2.701 MW de BESS a feb-2026 y ~8,8 GW esperados a 2029. | Parcial: capacidad instalada (mensual, CEN y CNE); carga programada en la PCP de D−2. | **verificado** |
| **Congestión de transmisión** norte–centro–sur | Systep: en feb-2026, variaciones de CMg "fundamentalmente debido a la congestión en las líneas de transmisión que unen el centro y sur del sistema", y desacoples entre Nueva Pan de Azúcar y Polpaico por mantención. CNE: ago-2026, Quillota 39,5, Crucero 38,5, **Charrúa 27,0**, P. Montt 46,5 USD/MWh. Vertimiento de 6.084 GWh en 2025 (Acera, vía pv magazine). | Parcial: límites y flujos de líneas y mantenimientos están en la PCP (Art. 2-46 f, g, h) de D−2; la ruta de mantenimientos de la API no está viva (01). | **verificado** (hechos); observabilidad histórica: **no verificado** |
| **Hidrología** (embalses, deshielo) | La PCP publica cotas iniciales y finales (Art. 2-46 e) y usa `Hydro_StoWaterValues.csv` (valor del agua de la PLP); la CNE publica estadística hidrológica mensual. | Sí, con retraso: PCP de D−2 (cotas, valor del agua); mensual (CNE). Para el día siguiente cambia lento: basta el último valor. | **verificado** (fuentes); **no verificado** (acceso histórico) |
| **Combustibles** (GNL, carbón, diésel) | CNE ago-2026: Henry Hub 2,77 USD/MMBtu, Brent 90,7 USD/bbl, carbón térmico 141,6 USD/t (Reporte mensual sep-2026, sección Hidrocarburos). Systep grafica el CMg diario frente al costo variable de carbón, GNL y diésel por central. | Sí, pero con retraso: el reporte mensual de la CNE sale después de cerrar el mes. En la PCP de D−2 están `Fuel_Price.csv` y `Gen_HeatRate.csv`. Regla: usar el **último valor publicado antes de la compuerta**. | **verificado** |
| **Demanda** | Proyecto B (pronóstico propio, compuerta 08:00 de D−1) y oficial por barra (`pronosticos-demanda-corto-plazo/v4`, que "publica el futuro"). | Sí: B con su compuerta; el oficial de D lo emite la PCP de D−1 (**después** de la compuerta) y la API lo reemite (fuentes.md). | **verificado** (fuentes.md) |
| **Mantenimientos** de centrales | PCP Art. 2-46 g–i; `Gen_UnitsOut.csv`. | Sí, en la PCP de D−2. Sin ruta API viva (01). | **no verificado** (acceso) |
| **Régimen** (quiebres) | CNE: el CMg de ago-2026 cayó ~55–59 % mes a mes y ~20–26 % año a año. Systep: Crucero en feb-2026 fue de 36,7 frente a 74,3 USD/MWh en feb-2025 (−50,6 %). | Sí (rezagos). Obliga a usar ventanas cortas. | **verificado** |

---

## 3. Métodos de pronóstico de precios del día siguiente

| # | Hallazgo | Fuente | Estado |
|---|---|---|---|
| 3.1 | Benchmark abierto: **LEAR** (lasso autorregresivo, recalibrado a diario) y **DNN**. El ensamble de DNN es el más preciso en rMAE en los 5 mercados. El ensamble LEAR (ventanas de **56, 84, 1092 y 1456 días**) supera al mejor LEAR individual. MAPE "unreliable" con precios cercanos a 0. Prueba de ≥ 1 año (recomiendan 2). DM multivariado o GW sobre los 24 valores del día. Modelo útil si recalibra en < 30–60 min. | Lago, Marcjasz, De Schutter y Weron, *Applied Energy* 293 (2021) 116983; https://arxiv.org/abs/2008.08004 (§5, §6.1.2, tabla 3); librería `epftoolbox` (AGPL-3.0): https://github.com/jeslago/epftoolbox | **verificado** |
| 3.2 | Con precios cero o negativos, el log no sirve. Las transformaciones que estabilizan la varianza (asinh, con un nuevo parámetro de pendiente en el origen) reducen el error hasta 14,6 % (LEAR) y 8,7 % (NARX). Promediar entre transformaciones llega a **−17,7 %**; las ganancias son mayores en los regímenes volátiles (DE, ES, FR, 2015–2024). | Uniejewski, arXiv 2511.13603 (v2, 2026-03-16; *EPSR* 2026): https://arxiv.org/abs/2511.13603 | **verificado** (resumen) |
| 3.3 | Modelos fundacionales sin entrenar (Chronos-Bolt, TimesFM, Moirai, Time-MoE, TimeGPT): los mejores quedan "a la par" de los tradicionales; **ninguno** supera de forma significativa a un MSTL biestacional (5 mercados europeos, 2024). | Hornek et al., arXiv 2506.08113: https://arxiv.org/abs/2506.08113 | **verificado** (resumen) |
| 3.4 | **Precisión ≠ dinero en arbitraje con baterías**: TabPFN gana en precisión puntual y probabilística (DE, PL, ES, 2021–2025), pero esa ventaja "does not translate directly into economic dominance"; con baja tolerancia al riesgo rinde más el DDNN. | Lipiecki y Weron, arXiv 2609.00089 (2026-08-31): https://arxiv.org/abs/2609.00089 | **verificado** (resumen) |
| 3.5 | Único estudio chileno reciente encontrado (2024, Crucero, Alto Jahuel y Puerto Montt): Random Forest con MAE de 6,35 / 7,46 / 13,40 USD/MWh, pero con rezagos de **t−1 a t−5 horas** y partición aleatoria 80/20. Es un pronóstico a **una hora**, con posible fuga; **no es comparable** con el día siguiente. Confirma que el sur congestionado es el más difícil. | León et al., *Applied Sciences* 16(3) 1318 (2026): https://www.mdpi.com/2076-3417/16/3/1318 | **verificado** |
| 3.6 | Systep publica una proyección **a 12 meses** del CMg (escenarios de combustible e hidrología); no sirve para el día siguiente, pero sirve como chequeo de nivel. | Systep, Reporte abril 2026, §2 | **verificado** |
| 3.7 | Regresión cuantílica, LightGBM con pérdida cuantílica y QRA son prácticas estándar en EPF probabilístico. No verifiqué una fuente concreta en esta sesión. | — | **no verificado** |

**Lectura para muchas horas cerca de cero:** (a) asinh con escala robusta (mediana/MAD de la
ventana) antes de LEAR; (b) modelar **por separado** el nivel nocturno (fijado por la térmica
marginal: carbón, GNL o diésel, y el agua) y el diurno (masa cerca de cero, con una probabilidad
de "CMg ≈ 0" que depende de la solar pronosticada y de la congestión). Un modelo en dos partes
(clasificador de P(CMg < umbral) + regresión condicional) es mi propuesta, **no verificado** en
literatura de esta sesión. (c) Para la batería lo que importa es el **diferencial** y el
**orden de las horas**, así que conviene puntuar también el valor de la decisión (§4).

---

## 4. Escalera de pronósticos propuesta

Compuerta común: **08:00 local de D−1** (NT Art. 2-118; la misma que en el Proyecto B). Variable
objetivo: CMg real horario (promedio de los 4 intervalos de 15 min si llega en esa resolución) en
la barra elegida, en USD/MWh. Para la batería hay que fijar 1–3 barras: Crucero o Kimal (norte),
Quillota (centro) y Charrúa (sur), porque los desacoples cambian el diferencial.

| Nivel | Qué es | Datos | ¿Respeta "nada del futuro"? |
|---|---|---|---|
| **0a** Ingenuo semanal | CMg real de la misma hora 7 días antes | CMg real ≤ D−7 | **Sí, en backtest y en vivo**, si el CMg de D−7 ya existe a las 08:00 de D−1. Con un retraso de 8–18 días del CMg real (fuentes.md) **no existe en vivo**: en vivo se usa el **CMg en línea**. |
| **0b** Perfil de 4 semanas | Mediana por hora de los 4 últimos días del mismo tipo (hábil, sábado, domingo o feriado) | Lo mismo + calendario del repo | Igual que 0a |
| **0c** Perfil reciente | Mediana por hora de los 7 días más recientes disponibles (≤ D−2) | CMg en línea en vivo; real ≤ D−2 en backtest | Sí, con la regla de §5.1 |
| **1a** CMg programado de la PCP de D−2, día 2 | Valor horario de D en la PCP corrida en D−2 (publicada ≤ 18:00 de D−2) | Bases y resultados de la PCP (`programa.coordinador.cl`, o portal antiguo hasta el 31-01-2026) | **Sí**. Riesgo: que el histórico guarde solo la última versión o solo el día 1 (§5.3) |
| **1b** CMg programado de la PCP de D−1 | Lo que exporta la web "para el día siguiente" | Exportación CSV/TSV mensual | **No a las 08:00** (sale ≤ 18:00 de D−1). Solo como **referencia etiquetada** ("rival con información posterior") o para un análisis con compuerta de 18:00 |
| **2** Modelo propio | LEAR-asinh (ensamble de ventanas) y LightGBM cuantílico con: rezagos de CMg (§5.1), demanda de B (compuerta 08:00), radiación y viento de Single Runs 00z de D−1 por macrozona, calendario y feriados, capacidad solar y BESS (mensual, último publicado), último precio de combustible publicado, y opcionalmente lo programado en la PCP de D−2 (CMg, solar, flujos, cotas) | Todo lo anterior | **Sí**, si cada columna lleva `disponible_desde` y la tabla se arma con un *as-of join* en la compuerta |
| **3** Combinación | Promedio, o pesos BOA/ML-Poly (los mismos de D13) sobre 0c, 1a y 2; piso = mediana de expertos | Pronósticos sellados de cada nivel | **Sí**, con pesos que solo usan errores ya observables (CMg conocido en la compuerta) |
| **Oráculo** (no compite) | CMg real de D | — | No; techo para medir el valor de la información (perfect foresight) |

**Cómo se puntúa (propuesta):** (i) MAE y rMAE frente a 0a (estilo epftoolbox), con DM o GW
sobre la pérdida diaria; (ii) **ingreso de la batería** optimizada con cada pronóstico y
liquidada al CMg real, como fracción del oráculo ("captura %"); (iii) acierto del orden de las
horas (Spearman por día, o acierto de las k horas más baratas y más caras). Decide (ii), por 3.4.

---

## 5. Riesgos de fuga específicos

1. **CMg real de D−1 o D−2 en el backtest.** A las 08:00 de D−1 no hay CMg *real* de ningún día
   reciente: el retraso medido es de 8–18 días (fuentes.md, 2026-12-13). Solo existe el **CMg en
   línea** (≤ 15 min, NT def. 17) de D−1 hasta ~07:45 y de D−2 completo. Regla propuesta
   (análoga a D10): `disponible_desde` del CMg de la hora t = fin de la hora t + 15 min **solo si
   se usa en línea**; si el backtest usa el **real definitivo** en lugar del en línea, hay que
   declararlo como sesgo optimista y medir la revisión en línea → real durante 60 días en vivo,
   como en D10. Por simplicidad y simetría con B: **nada de D−1**, D−2 completo. **No usar nunca
   el CMg de D−1 completo.**
2. **El CMg programado "del día siguiente" de la web es la PCP de D−1** (sale ≤ 18:00 de D−1,
   después de la compuerta). Usarlo a las 08:00 es fuga. Solo vale la PCP de D−2 (día 2).
3. **Reemisiones y PID.** La PID reemplaza a la PCP mientras está vigente (Art. 2-58). La API
   entrega un valor por hora sin marca de emisión (02 §4.3 del Proyecto B). Si el histórico de CMg
   programado guarda la versión vigente al final (PID incluida), trae información posterior.
   Desde el primer día se guarda la **primera versión** con `descargado_el`, igual que D5.
4. **Clima.** Historical Forecast y `previous_day1` de Open-Meteo filtran (D9). Solo Single Runs
   00z de D−1, desde el 2024-03-14.
5. **Demanda.** Usar el pronóstico de B **con su compuerta** (backtest walk-forward), no la
   demanda real ni el oficial de la PCP de D−1.
6. **Combustibles e hidrología.** Los promedios mensuales de la CNE salen el mes siguiente: el
   valor de agosto no se puede usar para días de agosto. As-of join con fecha de publicación.
7. **Capacidad instalada de solar y BESS.** Usar la del último reporte publicado, no la del mes
   del día D (las entradas en operación se conocen después).
8. **Selección de barra y versión.** El CMg real tiene versiones (`version`, p. ej. "REAL-DEF";
   01 §2). Fijar qué versión es el "dato real que liquida" antes de mirar la prueba.
9. **Partición aleatoria.** El estudio 3.5 muestra el error típico: rezagos de 1 hora y partición
   aleatoria. Solo walk-forward, con las particiones de D6.
10. **Cambio de hora.** Las mismas reglas de D8 para los días de 23 y 25 h; el CMg viene en
    intervalos de 15 min (`min` en la API v4), así que hay que agregar con cuidado.
11. **Historia corta y quiebre de régimen.** La API v4 del CMg real tiene datos solo desde el
    2025-10-15 (fuentes.md). Eso no cubre el tramo de ajuste ni el de validación de D6; la serie
    anterior hay que bajarla de la web (TSV/XLSX por barra y año), a mano y dentro de los términos
    de uso (D2). Además, el CMg cayó ~50 % entre 2025 y 2026 con la entrada de BESS: si se elige el
    modelo con 2024 y se prueba en 2026, el riesgo es de **deriva**, no de fuga; se mitiga con
    ventanas cortas en el ensamble.
12. **Retroalimentación.** Con muchas BESS, el CMg de D depende de la carga de todas ellas. El
    proyecto supone que la batería es tomadora de precios: decirlo en la ficha.

---

## 6. Qué cambia en el plan

1. **Compuerta del Proyecto C = 08:00 de D−1**, citando NT Art. 2-118 (programa de retiros de los
   SAE "a más tardar a las 08:00"). Se agrega un **análisis secundario a las 18:00 de D−1** (tras
   la PCP) para medir cuánto vale esperar al programa. **contradice el plan** si el plan dejaba la
   compuerta de precios abierta o usaba el CMg programado de D como información de D−1.
2. **El "CMg programado del CEN" del nivel 1 debe ser el de la PCP de D−2 (día 2)**, no el que
   exporta la web. Tarea D1-bis: bajar a mano 3 días de `programa.coordinador.cl` y 3 días del
   portal antiguo (2025) y confirmar que traen el CMg horario de **los dos primeros días** y si
   hay versiones (PCP frente a PID). Si no se puede, el nivel 1 se cae a la compuerta: se usa solo
   como referencia etiquetada 1b.
3. **Sondeo de la API (≤ 5 llamadas):** `costo-marginal-programado/v3/findAll` o su versión v4, y
   `costo-marginal-online/v4` (profundidad histórica y si se reemite). Anotar en `docs/fuentes.md`.
4. **Serie objetivo del CMg:** una por barra (norte, centro y sur), horaria, con la versión
   "real definitiva" como dato que liquida; además, guardar el **en línea** desde el primer día
   para medir la revisión en línea → real (sensibilidad pre-declarada, como en D10).
5. **Historia:** la API v4 solo cubre desde el 2025-10-15. Para el ajuste y la validación (D6) hace
   falta la descarga web por barra y año (manual, D2). Si no se consigue, las particiones del
   Proyecto C se acortan y hay que decirlo.
6. **Modelos (orden):** 0a/0b/0c → 1a → LEAR-asinh con ensamble de ventanas (56, 84 días y 1–2
   años; adaptado a la historia disponible) → LightGBM cuantílico → combinación. Los modelos
   fundacionales (Chronos-2) solo como experto opcional, igual que en D13. `epftoolbox` es
   AGPL-3.0: usarlo como referencia o reimplementar LEAR (es un lasso por hora) si la licencia
   choca con el repo.
7. **Métrica que decide:** la **captura % del oráculo** en el ingreso de la batería liquidada al
   CMg real, con IC por bootstrap de bloques de 7 días (mismo protocolo D8); MAE, rMAE y DM como
   secundarios. No usar MAPE (3.1).
8. **Variables con `disponible_desde`** en todas las columnas (CMg en línea y real, PCP de D−2,
   combustibles, capacidad, clima y demanda de B), y una prueba automática que falle si alguna
   columna tiene `disponible_desde` > compuerta.
9. **Ficha:** decir que la batería es **tomadora de precios** y que en Chile el Coordinador puede
   operarla de forma centralizada (Art. 2-119). El optimizador es una estrategia de arbitraje
   simulada, no la forma real de despacho.

---

## Fuentes

- CNE, NT de Coordinación y Operación, Capítulo de Programación de la Operación (marzo 2025): https://www.cne.cl/wp-content/uploads/2025/04/2025.03-PROGRAMACION-DE-LA-OPERACION.pdf
- Coordinador, Minuta GM-DPRO Nº04-2025 (Bases de la Programación): https://www.coordinador.cl/wp-content/uploads/2025/05/Minuta_GM-DPRO_No04-2025_Bases_de_la_Programacion_de_la_Operacion.pdf
- Coordinador, Diccionario de datos web SIP B43-DIN-01 (2022): https://www.coordinador.cl/wp-content/uploads/2022/11/B43-DIN-04-Diccionario-de-Datos-Web-SIP.pdf
- Coordinador, Operación programada: https://www.coordinador.cl/operacion/graficos/operacion-programada/ ; CMg programado: https://www.coordinador.cl/operacion/graficos/operacion-programada/costo-marginal-programado/ ; Desviación de CMg programados: https://www.coordinador.cl/operacion/graficos/desviacion-de-la-operacion-programada/desviacion-de-los-costos-marginales-programados/ ; CMg real: https://www.coordinador.cl/mercados/graficos/costos-marginales/costo-marginal-real/ ; Programas de operación 2021+: https://www.coordinador.cl/operacion/documentos/programas-de-operacion-2021 ; nuevo portal: https://programa.coordinador.cl/
- CNE, Reporte Mensual Sector Energético, septiembre 2026: https://www.cne.cl/wp-content/uploads/2026/09/RMensual_v202609.pdf
- Systep, Reporte Mensual Sector Eléctrico, abril 2026: https://systep-storage.sfo3.digitaloceanspaces.com/uploads/2026/04/202603_Systep_Reporte_Sector_Electrico.pdf
- pv magazine, "Solar curtailment rises in Chile as grid constraints persist" (2026-02-24): https://www.pv-magazine.com/2026/02/24/solar-curtailment-rises-in-chile-as-grid-constraints-persist/
- Lago et al. (2021), arXiv 2008.08004: https://arxiv.org/abs/2008.08004 ; epftoolbox: https://github.com/jeslago/epftoolbox
- Uniejewski, arXiv 2511.13603: https://arxiv.org/abs/2511.13603
- Hornek et al., arXiv 2506.08113: https://arxiv.org/abs/2506.08113
- Lipiecki y Weron, arXiv 2609.00089: https://arxiv.org/abs/2609.00089
- León et al. (2026), Applied Sciences 16(3) 1318: https://www.mdpi.com/2076-3417/16/3/1318
- Memoria U. de Chile (simulación anual del SEN): https://repositorio.uchile.cl/handle/2250/203313 (solo resumen; no verificado)
- Internos: `docs/fuentes.md` (medición del 2026-12-13), `docs/investigacion/01-api-coordinador.md`, `SINTESIS.md` (D2, D5, D6, D8, D9, D10, D13)
