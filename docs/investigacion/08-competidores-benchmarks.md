# Tema 8 — Competidores y benchmarks públicos

Fecha de consulta de todas las fuentes: **2026-12-13**. Estados posibles: **verificado** (leí la fuente primaria), **no verificado** (solo un resumen de buscador o una fuente secundaria), **contradice el PLAN**.

---

## 1. Resumen

- **Chile:** no encontré ninguna tesis, paper ni repo público que compare un modelo con el pronóstico oficial del Coordinador. Los dos repos chilenos con números (Crisvela67, LucasMoncadaCL) no usan compuerta ni clima pronosticado. Crisvela67 evalúa con **temperatura observada (ERA5) de la misma hora**, no "de ayer" como dice el PLAN. Eso es peor de lo que el PLAN registra.
- **Europa:** con WAPE day-ahead, España (REE) ronda 0,9–1,1 %, Francia (RTE) 1,7 %, Bélgica 2,6 % y Alemania 4,3 %, y Alemania tiene un sesgo grande, probablemente por la calidad de los datos. Un corrector simple sobre los errores pasados del operador baja el MAE de Alemania en **26 %**, pero el de REE solo en **3 %**. Contra un operador bueno, los modelos independientes honestos **pierden**: 1,58 % contra 0,93 % en REE.
- **EnergyBench (noviembre de 2026):** con la compuerta alineada, el mejor modelo queda entre 4 y 6 % peor que los operadores en el agregado. Les gana entre 1 y 11 % en BE, NL y DE-LU y pierde entre 41 y 59 % en Francia.
- **Otros operadores:** casi ninguno publica un MAPE day-ahead oficial que sea fácil de verificar. Las cifras que circulan, de 1,9 a 2,4 %, vienen de presentaciones o de vendedores. La de PJM (1,9 %) **no es day-ahead**: es un backcast con clima real.

---

## 2. Trabajos públicos chilenos

### 2.1 `github.com/Crisvela67/pronostico-demanda-chile` (lectura del código)

Fuentes: README, `reports/RESULTADOS.md`, `config/settings.yaml`, `src/demanda/{features,modelo,pipeline}.py` y `src/demanda/fuentes/clima.py`, en `https://github.com/Crisvela67/pronostico-demanda-chile` y `https://raw.githubusercontent.com/Crisvela67/pronostico-demanda-chile/main/...` (consultados el 2026-12-13).

| Aspecto | Lo que hace realmente | Estado |
|---|---|---|
| Serie objetivo | **Generación bruta horaria** del SEN (XLSX histórico del CEN) usada como aproximación de la demanda. El README admite que la diferencia son pérdidas y consumos propios. | verificado |
| Período | Análisis de 2018-01-01 a 2024-12-31 (61.362 h). **2025 queda excluido** porque "la hoja 2025 parece desplazada ~9 horas" (el peak cae de madrugada). | verificado |
| Modelo | `LGBMRegressor` con 600 árboles, learning rate 0,05 y 63 hojas. | verificado (settings resumido) |
| Variables | `lag_24h`, `lag_48h`, `lag_168h`, media de 7 días desplazada 24 h, hora en seno y coseno, calendario con `holidays`, grados-día de calefacción (base 18 °C) y de enfriamiento (base 24 °C). | verificado |
| Clima | API **archive** de Open-Meteo (`archive-api.open-meteo.com/v1/archive`, reanálisis), `temperature_2m`, promedio ponderado de Santiago (0,6), Antofagasta (0,25) y Concepción (0,15). En `features.construir` se une **a la misma marca horaria y sin desplazar**: el entrenamiento y la evaluación usan la **temperatura observada de la hora pronosticada**. Solo la función `pronosticar` (producción) reutiliza las últimas 24 h observadas, es decir, la temperatura de ayer. | verificado. **Contradice el PLAN**, que dice "temperatura de ayer". En la métrica publicada es clima observado perfecto. |
| Partición | Temporal, sin aleatoriedad: el test son los últimos `dias_test` días. En `settings.yaml` el valor es **365** (el modo demo usa 60). Como 2025 está excluido, el test es aproximadamente **2024**. Un solo corte, sin reentrenamiento rodante. | verificado. **Contradice el PLAN** ("no declara su partición"): está en el código, no en el README. |
| Horizonte | 24 h desde la última hora conocida, con `lag_24h` disponible en todas. Equivale a emitir a medianoche con la demanda del día completo ya conocida. No es el horizonte de 16 a 40 h de la compuerta. | verificado |
| Métricas | MAPE del modelo 2,25 %. Ingenuo semanal 3,48 %. Ingenuo "ayer" 4,26 %. MAE 226 MWh/h. | verificado |
| ¿Se compara con el oficial? | No. Figura como tarea pendiente en el README. | verificado |
| Intervalos | No tiene. | verificado |

**Lectura:** el 2,25 % tiene **dos ventajas de información** frente al oficial: el rezago de 24 h y el clima observado de la misma hora. Además se calcula sobre generación y no sobre demanda. No sirve como vara. El dato útil es la advertencia de que la hoja 2025 del XLSX histórico del CEN puede venir desplazada unas 9 h, algo que hay que revisar en B.5.

### 2.2 Otros trabajos chilenos

| Trabajo | Metodología y uso de información | Partición y métricas | ¿Se compara con el oficial? | Estado |
|---|---|---|---|---|
| `github.com/LucasMoncadaCL/pronostico-demanda-sen` | Perfil promedio por día de la semana y período. La extensión reemplaza los feriados de lunes a viernes por el perfil de domingo. Ridge y boosting no superaron al benchmark en 2024. No usa clima. El autor dice que **no reconstruyó las versiones de datos disponibles al emitir** ("no equivale a una simulación operacional"). | Validación cronológica, evaluación retrospectiva de 2025 con 8.760 períodos. MAE del benchmark 488,96 y con feriados 479,91 (−1,85 %). El autor reconoce que la prueba no fue ciega. | No; lo excluye explícitamente. | verificado (`https://github.com/LucasMoncadaCL/pronostico-demanda-sen`) |
| DemandCast (Steijn, Goli y Antonini, arXiv 2510.08000, octubre de 2025) | XGBoost global que predice un perfil horario normalizado por la demanda anual, con temperatura ERA5 (reanálisis). No es un pronóstico day-ahead operativo. | Último año de cada país como test. Chile (`CL`): MAPE de test 6,98 %. | No | verificado (`https://arxiv.org/html/2510.08000v1`) |
| AleaSoft, "AleaDemandShort" para el SEN | Producto comercial horario con horizonte de 10 días. | No publica métricas. | No | verificado (`https://aleasoft.com/cases/chile-sen/`) |
| Tesis U. de Chile sobre Chilectra (largo plazo) | Redes neuronales, SVR, SARIMA y SARIMAX. | MAPE 2,78 % en energía, de largo plazo. | No | no verificado (`https://repositorio.uchile.cl/handle/2250/137859`, solo resumen) |
| Tesis de U. de Chile, PUC, USM o UdeC sobre demanda horaria del SEN day-ahead | **No encontré ninguna** en tres búsquedas. | — | — | no verificado (ausencia de resultados; falta buscar directo en los repositorios institucionales) |

**Conclusión para Chile:** se mantiene la frase del PLAN de que "nadie ha publicado para Chile un modelo con compuerta, clima pronosticado y comparación contra el oficial" (sin contradicción). Nota: el repo de LucasMoncada da un orden de magnitud útil, aunque sobre otra serie y otro año: el MAE de un ingenuo semanal-estacional en 2025 ronda los 490 MWh/h.

---

## 3. Operadores europeos (ENTSO-E)

### 3.1 Kazmi & Tao (2022), *How good are TSO load and renewable generation forecasts*, Applied Energy 323, 119565

Fuente: preprint en `https://lirias.kuleuven.be/retrieve/672627` (leído completo) y ficha en `https://ideas.repec.org/a/eee/appene/v323y2022ics0306261922008753.html`.

- Usa datos de ENTSO-E TP de 2017 a 2021 para 16 países, remuestreados a resolución horaria. Usa **WAPE** en vez de MAPE y **rMAE** frente a la persistencia diaria. **No incluye el Reino Unido.** (verificado)
- Tabla 1, carga day-ahead (verificado):

| País | WAPE % | rMAE | Error medio (MW) |
|---|---|---|---|
| Noruega | 0,70 | 0,14 | 17 |
| Dinamarca | 1,08 | 0,14 | −1 |
| **España** | **1,09** | 0,17 | −9 |
| **Francia** | **1,71** | 0,29 | −78 |
| Finlandia | 1,93 | 0,39 | 59 |
| Italia | 2,06 | 0,21 | −154 |
| Polonia | 2,21 | 0,29 | −281 |
| Suecia | 2,48 | 0,42 | −79 |
| Bélgica | 2,56 | 0,45 | 34 |
| Portugal | 2,77 | 0,37 | −4 |
| Grecia | 3,07 | 0,49 | −75 |
| Hungría | 4,10 | 0,70 | 184 |
| **Alemania** | **4,27** | 0,56 | **2.082** |
| Austria | 4,95 | 0,61 | 38 |
| Suiza | 5,84 | 0,92 | −68 |
| Países Bajos | 10,14 | 1,59 | −242 |

- Los residuos tienen **autocorrelación en todos los países** y en muchos no son estacionarios. Los autores concluyen que se pueden mejorar con la estructura que queda en los residuos, pero **no cuantifican** esa mejora. Los casos de Alemania, Países Bajos, Suiza y Austria parecen problemas de calidad de datos más que de pronóstico. (verificado)
- La persistencia diaria que usan como base "puede exagerar su habilidad" porque el pronóstico real se hace con 36 a 40 h de anticipación. Es el mismo problema de compuerta que en Chile. (verificado)

### 3.2 El corrector simple: Möbius, Watermeyer, Grothe & Müsgens (2023), arXiv 2302.11017

Fuente: `https://arxiv.org/pdf/2302.11017` (leído completo).

- **Atribución:** el PLAN (sección 7) asigna *Enhancing Energy System Models Using Better Load Forecasts* a Kazmi & Tao. Los autores son **Möbius, Watermeyer, Grothe y Müsgens** (BTU Cottbus y KIT). **Contradice el PLAN** en la atribución.
- Pronóstico del TSO alemán entre 2016 y 2019: sesgo medio de +881 MWh (subestima), MAE de 1.776 MWh (**3,14 % de la carga media**) y prueba de Ljung-Box rechazada todos los años. (verificado)
- **Modelo corrector:** error = componente estacional (promedio por cada una de las 168 horas de la semana) + componente autorregresiva, sin clima. Se reestima a diario con una ventana de un año y respeta la demora de información: emite a las 12:00 y conoce los errores hasta x−12. Fuera de muestra de 2017 a 2019. (verificado)
- **Resultado:** MAE de 1.691 → 1.254 MWh (**−25,9 %**), RMSE −21,5 % y MSE −38,4 %. El año de mayor mejora en RMSE fue 2019, con −32,1 %. (verificado)
- Cita a Maciejowska et al. (2021), que lograron entre −23,7 % y −34,4 % de RMSE sobre el mismo tipo de dato. (no verificado; solo leí la cita secundaria)
- **Advertencia:** se trata de Alemania, el operador con peor sesgo de la tabla de Kazmi & Tao. Esa ganancia no se traslada a un operador sin sesgo.

### 3.3 España, un operador fuerte: Mahood (2026), Dijlah J. Eng. Sci. 3(4)

Fuente: `https://globalresearchspace.com/space?star=W7243828374` (resumen extendido, no el PDF completo).

- Emite a las 10:00 de D−1 y evalúa 365 orígenes de 2018. MAPE de **REE: 0,926 %**. Mejor modelo independiente: **1,575 %**, con temperatura pronosticada simulada (σ = 1,5 °C). LightGBM con temperatura **observada**: 1,541 %. **Corrector híbrido sobre REE: 0,895 %** (−3,3 %, p = 0,012). (no verificado: resumen, no el texto completo)
- El autor reconoce un problema de datos: usó una copia de Kaggle con fechas día-mes transpuestas en 528 días. (no verificado)

### 3.4 EnergyBench (Genov, Martinez Alonso y Bergmeir, arXiv 2611.07784, 5 de noviembre de 2026): el "benchmark 2026" del PLAN

Fuente: `https://arxiv.org/html/2611.07784` (leído).

- **Diseño con compuerta:** snapshot a las 11:30 CET de D−1, cierre a las 12:00 (SDAC) y datos reales hasta el corte menos 1 h. Compara contra el pronóstico day-ahead de carga total de ENTSO-E (para NL, el de NED). Carga de BE, NL, FR y DE-LU. Es un registro en vivo del 2 de octubre al 2 de noviembre de 2026; la comparación pareada con el TSO tiene **141 carreras** (16 de octubre a 2 de noviembre). (verificado)
- **rMAE frente al ingenuo semanal:** TSO 0,605, ensamble híbrido 0,546 (no pareado), Chronos-2 con covariables 0,637, LightGBM de producción 0,685, **ingenuo diario 1,908**. Con compuerta, "ayer" es mucho peor que "la semana pasada". (verificado)
- **Pareado con el TSO:** el mejor modelo (t0-gamma) tiene **+4 %** de error, Timestral +6 %, Chronos-2 +8 % y LightGBM +22 %. Los intervalos del 95 % de los mejores incluyen cero. (verificado)
- **Por zona:** el TSO es "fuerte solo en Francia", donde los mejores modelos tienen entre 41 y 59 % más error. En BE, NL y DE-LU los mejores tienen **entre 1 y 11 % menos** error. (verificado. La frase del PLAN "solo fue fuerte en Francia" es correcta, pero **le falta matiz**: en el agregado el operador sigue levemente adelante, y la muestra es de un mes.)

### 3.5 Reino Unido (NESO)

- Existe un incentivo regulado de pronóstico de demanda day-ahead, con entrega hasta las 09:00, y un conjunto de datos de APE por media hora desde abril de 2021. **No obtuve cifras**: el portal devolvió 403. (no verificado: `https://www.neso.energy/data-portal/day-ahead-half-hourly-demand-forecast-performance`, `https://neso.energy/document/61561/download`)

---

## 4. Otros operadores

| Operador | Cifra encontrada | Qué es realmente | Estado y fuente |
|---|---|---|---|
| **PJM** | MAPE horario del RTO 1,9 %, MAPE del peak diario 1,78 % (septiembre de 2023 a febrero de 2024). | **No es day-ahead.** Es el modelo de **largo plazo** corrido con el **clima real** ("Actual weather ... was run through the 2024 Load Forecast Model"). Es un ejemplo de cifra engañosa. | verificado: `https://www.pjm.com/-/media/committees-groups/subcommittees/las/2024/20240529/20240529-item-04--1-forecasted-vs-actual-loads-fall-winter-2023-2024.ashx` |
| **CAISO** | Gráfico del MAPE day-ahead de 2013 a 2018 con escala de 0 a 2,5 % y "accuracy improved 10 % in 2018". El error horario **sube al mediodía** por ~7.000 MW de solar detrás del medidor, y la nubosidad es el factor que más pesa. | Presentación oficial. No pude extraer los valores trimestrales. | verificado (cualitativo): `https://www.caiso.com/Documents/Briefing-Day-AheadLoadForecastingAnalysis-Presentation-Nov2018.pdf` |
| CAISO | MAPE day-ahead de 2,4 % en septiembre de 2022. | Reporte mensual de verano. | no verificado (el PDF supera el límite de descarga): `https://www.caiso.com/Documents/SummerMarketPerformanceReportforSeptember2022.pdf` |
| **ERCOT** | MAPE day-ahead de 2,0 % (todas las horas) y 3,3 % (peak) en agosto de 2021. ERCOT publica gráficos mensuales del MAPE del MTLF. | Presentación al WMWG. | no verificado (403): `https://www.ercot.com/files/docs/2021/09/21/MTLF_WMWG.pdf`, `https://www.ercot.com/gridinfo/load/forecast` |
| ERCOT, vendedor | Enverus 1,56 % contra el ISO 1,86 % (un mes de septiembre). | Autorreporte de un vendedor, un solo mes. | no verificado (403): `https://www.enverus.com/blog/power-market-insights-ercot-load-and-renewable-forecasting-outperforming-the-iso-forecasts/` |
| **AEMO** | No hay MAPE oficial. El predespacho llega hasta 40 h y se basa en una POE del 50 %. Dos repos independientes concluyen que AEMO les gana en demanda. | — | no verificado: `https://github.com/knam2609/gridcast-au`, `https://github.com/KarthikReddy-Tanigundala/gridcast` |
| **ONS (Brasil)** | No hay MAPE oficial. Un repo afirma que el MAPE del ONS entre las 10 y las 14 h subió de 2,3 % (2024) a 3,4 % (2026) junto con la generación distribuida. Es la misma firma que el mediodía chileno. | Fuente no oficial; la página citada devolvió 404. | no verificado |
| ONS, modelo independiente | `FabricioGomes03/previsao-carga-sin`: LightGBM con MAPE de **2,42 %** con clima **observado** y 2,92 % sin clima; ingenuo semanal 4,93 %; emite a medianoche con rezagos de al menos 24 h. No se compara con el ONS. | Otro ejemplo del patrón "rezago de 24 h + clima observado". El autor lo admite como optimista. | verificado: `https://github.com/FabricioGomes03/previsao-carga-sin` |
| **CAMMESA** | No encontré cifras oficiales. | — | no verificado |
| **XM (Colombia)** | Grajales (UNAL, 2020): MAPE del pronóstico oficial por operador de red entre **5,24 y 9,48 %** y propuesta con actualización diaria entre **2,31 y 3,38 %**. Umbral regulatorio de desviación del 4 %. | El "oficial" es el que reportan los OR **una vez por semana**, mientras la propuesta se actualiza a diario: **la información no es la misma**. Además son áreas regionales, no el SIN. | verificado: `https://bffrepositorio.unal.edu.co/server/api/core/bitstreams/1ed462e7-d4f8-4b10-849a-64b2ab2d2058/content` |
| Referencia genérica | Un glosario comercial da 1,0–2,5 % como "MAPE típico de un ISO day-ahead". | No tiene fuente primaria. | no verificado; no usar |

**Para el informe:** de las cifras que se pueden citar, los operadores grandes quedan entre ~0,9 % (REE) y ~2–2,5 % (CAISO y ERCOT, no verificado). El oficial chileno, con ~2,5 % anual y 1,9–3,8 % mensual, está en el rango de un operador mediano. Su escala es más chica que la de ERCOT o PJM, y más del 60 % de su carga es industrial, con caídas no meteorológicas.

---

## 5. Qué números son creíbles y cuáles sospechosos

### 5.1 Lo que reporta la literatura honesta

| Situación | Mejora frente al operador | Fuente |
|---|---|---|
| Modelo independiente contra un operador fuerte (REE) | **Pierde**: 1,58 % contra 0,93 % (+70 %). | Mahood 2026 (no verificado) |
| Modelos independientes y fundacionales con compuerta contra 4 TSO europeos | El mejor pierde en el agregado (+4 %, no significativo). Gana entre 1 y 11 % en las zonas débiles y pierde entre 41 y 59 % en Francia. | EnergyBench 2026 (verificado) |
| Modelo independiente contra un predespacho fuerte (AEMO) | Pierde. | Repos (no verificado) |
| Corrector sobre un operador fuerte (REE) | −3 % de MAPE. | Mahood 2026 (no verificado) |
| Corrector sobre un operador sesgado (TSO alemán) | **−26 % de MAE** y −21 a −34 % de RMSE. | Möbius et al. 2023 (verificado); Maciejowska 2021 (no verificado) |
| Vendedor contra ISO (ERCOT, un mes) | −16 % de MAPE. | Enverus (no verificado; autorreporte) |

### 5.2 Rangos para el proyecto (opinión basada en lo anterior)

- **Versión independiente contra el oficial chileno:** perder por 0 a 20 % o empatar es el resultado más probable. Ganar entre **5 y 10 % de MAE** sería **creíble y notable** si se concentra en los puntos débiles conocidos (choques de temperatura, feriados, mediodía con solar detrás del medidor). Para que sea creíble, la ventaja tiene que ser localizada, no pareja en todas las horas, como en EnergyBench con BE, NL y DE-LU.
- **Versión corrector o híbrida (el oficial como experto):** entre **3 % (si el oficial no tiene sesgo ni autocorrelación) y 25 % (si tiene sesgo persistente)**. El umbral del 15 % del PLAN es razonable, pero **depende de cuánta estructura tengan los residuos del oficial**. Hay que medirlo antes de fijarlo: ACF, sesgo por hora y día de la semana, y prueba de Ljung-Box. El reporte de agosto de 2025 dice que el oficial sobreestimó el 63 % del tiempo (según un resumen de búsqueda, no verificado), lo que sugiere un sesgo explotable.
- **Sospechoso:** un modelo independiente con MAPE anual **menor a ~1,9 %** (el mejor mes oficial), o una mejora de **más de 20 %** sobre el oficial en todas las estaciones. Una mejora pareja en todas las horas o el MAPE de ~2,25 % de Crisvela67 presentado como comparable también lo son.

### 5.3 Señales de alerta (para auditar el propio trabajo y el ajeno)

1. **Rezago de 24 h** (`lag_24h`) para horas que a la hora de emisión no se conocen (Crisvela67, FabricioGomes03).
2. **Clima observado o reanálisis de la hora pronosticada** (Crisvela67 con ERA5 de la API archive; FabricioGomes03; el backcast de PJM). Mahood muestra que reemplazar la temperatura observada por una pronosticada con error realista empeora el MAPE (1,54 → 1,58 % en LightGBM).
3. **Partición aleatoria** o un solo corte que cae en temporada fácil. En Chile, un test solo de verano favorece el resultado: el oficial anda en ~1,9 % en verano y ~3,3 % en invierno.
4. **Serie distinta**: generación bruta en vez de la demanda oficial, o datos revisados en vez de los provisorios (LucasMoncada admite que no reconstruyó las vintages).
5. **El "oficial" con otra información**: el pronóstico semanal de los OR contra un modelo diario (tesis de XM).
6. **Prueba no ciega**: conocer el resultado del test antes de diseñar la extensión (lo admite LucasMoncada).
7. **Métrica distinta**: MAPE contra WAPE contra un MAE normalizado por la demanda máxima (como la Norma Técnica). Hay que reportar las tres para el oficial y para el modelo.
8. **Datos corruptos del operador**: Kazmi & Tao encuentran series de TSO "garbled". El XLSX de 2025 del CEN parece desplazado ~9 h según Crisvela67.

---

## 6. Qué cambia en el plan

1. **Tabla B.2, fila del repo `pronostico-demanda-chile`:** corregir "temperatura de ayer" y "no declara su partición". La métrica publicada usa **temperatura observada ERA5 de la misma hora**; la temperatura de ayer solo se usa en producción. El test es de **365 días, aproximadamente 2024** (en `settings.yaml`), con un solo corte y sobre **generación bruta**.
2. **Sección 7 (referencias):** *Enhancing Energy System Models Using Better Load Forecasts* (arXiv 2302.11017) es de **Möbius, Watermeyer, Grothe y Müsgens (2023)**, no de Kazmi & Tao. Agregar los números: TSO alemán con MAE de 3,14 % de la carga media y corrector estacional + AR con **−26 % de MAE**.
3. **Fila "Operadores europeos" de B.2:** agregar la tabla de WAPE de Kazmi & Tao (ES 1,09, FR 1,71, BE 2,56, DE 4,27 %) y precisar EnergyBench: en el agregado el operador sigue levemente adelante (+4 % para el mejor modelo, no significativo); los modelos ganan entre 1 y 11 % en BE, NL y DE-LU y pierden entre 41 y 59 % en FR; la muestra es de un mes. Agregar REE contra un modelo independiente (0,93 % contra 1,58 %, no verificado). Reemplazar "Confirma que ganarle al operador es posible" por "**es posible contra operadores débiles o sesgados; contra uno fuerte, lo realista es corregirlo, no reemplazarlo**".
4. **B.10:** mantener el Oro (−10 % de MAE en la versión independiente), pero etiquetarlo como **ambicioso**: la literatura honesta casi no lo logra contra operadores buenos. Agregar un criterio intermedio: *ganarle al oficial con significancia en al menos una de las clases de días débiles* (choque térmico, feriado o víspera, mediodía), que es la forma creíble de ganarle. El umbral del 15 % para el híbrido se fija **después** de medir en B3 la ACF, el sesgo por hora y día y la prueba de Ljung-Box de los residuos del oficial: entre −3 % (sin estructura) y −26 % (con sesgo persistente) es el rango de la literatura.
5. **Nivel 0 de B.7:** con compuerta, el ingenuo "ayer" es mucho peor que el semanal (EnergyBench: rMAE de 1,91). Usar como pisos el **ingenuo semanal** y el **perfil por día de la semana y hora con feriado como domingo** (LucasMoncada, MAE de ~489 MWh/h en 2025). Agregar como experto el **corrector estacional (168 h) + AR** de Möbius et al. sobre los errores del oficial.
6. **B.5 (control de calidad):** verificar el posible **desfase de ~9 h en la hoja 2025** del XLSX histórico del CEN que reporta Crisvela67.
7. **Lista de auditoría en B.8:** incorporar las ocho señales de alerta de 5.3 como prueba obligatoria antes de publicar cualquier comparación. Ejemplos: un test que verifique que ninguna variable usa datos posteriores a las 08:00 de D−1, y un test que verifique que el clima viene de la API *previous-runs* o *historical-forecast* y no de *archive*.
8. **B.1.5 y la interpretación del mediodía:** CAISO (2018) atribuye oficialmente el aumento del error del mediodía a ~7.000 MW de solar detrás del medidor y a la nubosidad. Un repo de Brasil (no verificado) reporta lo mismo para el ONS. Eso refuerza la hipótesis del PLAN, aunque no la prueba para Chile, y justifica la **nubosidad o irradiancia pronosticada** como covariable del componente solar.
9. **Falta en esta investigación:** las cifras oficiales de NESO, ERCOT y CAISO (los portales devolvieron 403 o los archivos eran demasiado grandes), las de CAMMESA y XM para el sistema nacional, y una búsqueda directa en los repositorios de U. de Chile, PUC, USM y UdeC. Ninguna cambia la vara, porque la vara es el oficial chileno.
