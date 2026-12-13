# Tema 9 — Presentación: cómo mostrar el pronóstico, la incertidumbre y "yo vs. el Coordinador"

Investigación del 13-dic-2026. Solo lectura y web. Cada afirmación lleva fuente y estado:
**verificado** = leí la página de la fuente primaria, o un extracto de ella que trae el buscador;
**no verificado** = viene de un tercero, de memoria, o la página no se dejó leer (403).

Contexto leído: `PLAN.md` §2 (10 páginas de energía) y `SESION_ENERGIA.md` §7 (portada, glosario,
máquina del tiempo, sistema de diseño de fútbol, Playwright 390/1440 px, regla 7).

---

## 1. Qué hacen los operadores y proyectos serios

| Quién | Qué muestra | ¿Bandas? | Cómo comunica el error | Estado / fuente |
|---|---|---|---|---|
| **CAISO** Today's Outlook | Una línea de demanda real (5 min) con pronóstico *hour-ahead* y *day-ahead* superpuestos; tarjetas con "peak de hoy" y "peak de mañana" en MW; elegir fecha; descargar CSV; la línea se vuelve roja en eventos de respuesta de demanda | **No** | No publica error en la página; solo se ve la distancia entre líneas | verificado — https://www.caiso.com/todays-outlook |
| **ERCOT** System-Wide Demand | Pronóstico vigente (línea morada) y real horario (turquesa) para el día; además publica a diario un PDF de "forecast variability" (cuánto pueden diferir carga, viento y sol) | **No** en el gráfico; la variabilidad va aparte | Reporte diario de variabilidad | extracto del buscador, verificado — https://www.ercot.com/gridmktinfo/dashboards/systemwidedemand ; https://www.ercot.com/files/docs/2021/11/22/forecast_variability_2026-10-30.pdf (la página dio 403 a la lectura directa) |
| **RTE éCO2mix** (Francia) | Consumo real + previsión J-1 (la víspera) + previsión intradía; advierte que los datos se revisan después ("consolidées" y "définitives") | **No** | Ninguno explícito; dos vintages de pronóstico | verificado — https://www.rte-france.com/en/data-publications/eco2mix/electricity-consumption-france ; colores (J-1 blanca, J violeta) solo de tercero, no verificado — https://www.choisir.com/energie/articles/194197/eco2mix-loutil-pour-vous-eclairer-sur-lelectricite-en-france |
| **NESO** (Gran Bretaña) | Portal de datos: pronóstico de demanda día siguiente (publicado 2 veces al día), histórico desde 2018, y un conjunto **"Day Ahead Half Hourly Demand Forecast Performance"** que compara pronóstico con lo ocurrido | No en el portal | **Publica su propio desempeño como dato abierto** | títulos y descripción verificados por extracto — https://www.neso.energy/data-portal/1-day-ahead-demand-forecast ; https://www.neso.energy/data-portal/day-ahead-half-hourly-demand-forecast-performance (el contenido dio 403; métricas exactas no verificadas) |
| **AEMO** (Australia) | Pronóstico operacional con percentiles **POE10 / POE50 / POE90** (probabilidad de excedencia) en archivos CSV; informe anual de precisión que contrasta máxima real con POE10/50/90 | **Sí, como datos**; no encontré un panel que los dibuje | Informe anual de exactitud | verificado — https://aemo.com.au/energy-systems/electricity/national-electricity-market-nem/data-nem/operational-demand-data ; https://www.aemo.com.au/-/media/files/electricity/nem/planning_and_forecasting/accuracy-report/2025-forecast-accuracy-report.pdf |
| **Energy-Charts** (Fraunhofer ISE) | Página "Forecasts and actual values": pronóstico vs. real de solar, eólica y **carga**, por semana, datos ENTSO-E | No encontrado | Comparación visual pronóstico/real | título verificado por extracto — https://www.energy-charts.info/charts/power_forecast/chart.htm?c=DE&l=en ; detalle del gráfico no verificado (la página carga por JS) |
| **gridstatus.io** | Agregador de ISO de EE. UU.; guía para calcular carga neta pronosticada vs. real de ERCOT | No encontrado | — | verificado solo la guía — https://docs.gridstatus.io/developers/snowflake-guides/ercot-net-load-forecast-and-actuals ; el panel en vivo dio 403, **no verificado** |
| **Electricity Maps** | Mapa coloreado por intensidad de carbono; **modo daltónico y modo oscuro** seleccionables | — | — | verificado — https://electricitymaps.com/platform/map ; https://help.electricitymaps.com/en/articles/10825301-what-do-the-colors-on-the-map-mean |
| **Coordinador (Chile)** | Gráficos "Demanda Programada (PCP)", "Demanda Real", "Tendencia de Demanda" y "Desviación de la Demanda Programada" | No | Desviación programada vs. real; el MAPE mensual va en reportes PDF (tabla en PLAN §B.1.5) | verificado — https://www.coordinador.cl/operacion/graficos/operacion-programada/ |

**Conclusiones de la tabla:**
1. **Ningún operador de los revisados dibuja bandas de incertidumbre en su gráfico público de demanda.**
   Todos usan "real + uno o dos pronósticos". AEMO publica percentiles, pero como datos.
   Mostrar bandas del 50 % y 90 % **es un diferenciador real** del proyecto, pero el público no las
   espera, así que hay que explicarlas en una frase al lado del gráfico (no en un glosario aparte).
2. El patrón universal que el público ya entiende: **línea real gruesa, pronósticos más finos,
   tarjeta con el peak de mañana en MW.** Copiarlo.
3. **NESO publica su propio desempeño y RTE avisa que los datos se revisan.** Ambos justifican
   el "marcador provisorio y oficial" del plan: decir siempre con qué dato se calculó el error.

---

## 2. Qué dice la investigación sobre mostrar incertidumbre

| Hallazgo | Implicancia para el sitio | Estado / fuente |
|---|---|---|
| **Fan chart del Banco de Inglaterra** (desde 1996): bandas por pares de color que suman el 90 % central; texto: "el valor caerá dentro del abanico 90 de cada 100 veces". Su desempeño se auditó públicamente (2005) | Bandas anidadas 50 %/90 % con el **mismo tono y dos intensidades**; leyenda en frecuencia ("9 de cada 10 horas") | verificado — https://www.bankofengland.co.uk/quarterly-bulletin/1998/q1/the-inflation-report-projections-understanding-the-fan-chart ; https://www.bankofengland.co.uk/inflation-report/2018/november-2018/prospects-for-inflation ; https://www.bankofengland.co.uk/-/media/boe/files/quarterly-bulletin/2005/assessing-the-mpcs-fan-charts.pdf |
| **Wilke**, *Fundamentals of Data Visualization*, cap. 16: bandas de confianza graduadas (varios niveles a la vez); para público no experto conviene la representación que da una impresión intuitiva aunque pierda precisión | Bandas graduadas sí; nada de barras de error ni tablas de cuantiles en la portada | verificado — https://clauswilke.com/dataviz/visualizing-uncertainty.html |
| **Kay, Kola, Hullman, Munson (CHI 2016)**: los *quantile dotplots* (p. ej. 20 puntos, cada uno = 5 % de probabilidad) reducen la varianza de las estimaciones de probabilidad frente a las densidades. **Fernandes et al. (CHI 2018)**: con dotplots de 50 resultados las decisiones lograron 97 % del pago óptimo | Usar dotplot de 20 puntos para el **peak de mañana** (magnitud y hora): "cada punto es 1 de 20 escenarios" | verificado — https://idl.uw.edu/papers/when-ish-is-my-bus ; https://mucollective.northwestern.edu/project/uncertainty-bus |
| **Hullman, Resnick, Adar (PLOS ONE 2015)**: los *hypothetical outcome plots* (animar sorteos) superan a barras de error y violines para juzgar el orden entre 2–3 cantidades | Opcional: botón "ver escenarios" que dibuja 20 trayectorias posibles. No animar por defecto (movimiento = problema de accesibilidad) | verificado — https://idl.uw.edu/papers/hops |
| **Kale, Kay, Hullman (IEEE TVCG 2021)**: agregar la media sobre la distribución sesga levemente hacia ignorar la incertidumbre; el 62 % de los participantes juzgaba solo por "distancia" entre centros | La línea mediana no debe dominar a la banda: banda visible, mediana de grosor medio; y **no** juzgar "yo vs. oficial" solo por la distancia entre líneas | verificado — https://idl.uw.edu/papers/effect-size-judgments ; https://arxiv.org/abs/2007.14516v3 |
| **Padilla, Kay, Hullman** (capítulo "Uncertainty Visualization"): recomienda *frequency framing* y revisar las teorías cognitivas detrás de cada técnica | Redactar en frecuencias, no en porcentajes abstractos | verificado (borrador) — https://moodle2.units.it/pluginfile.php/466375/mod_resource/content/0/Uncertainty_Visualization_Padilla_Kay_Hullman_2020.pdf ; año de publicación final no verificado |
| **Cono de huracanes** (Padilla et al. 2017; Ruginski 2016): mucha gente lee el ancho del cono como el **tamaño** de la tormenta; explicar la convención reduce el error | Riesgo análogo: que lean la banda como "la demanda variará entre X e Y". Texto fijo bajo el gráfico: "La banda no es cuánto se mueve la demanda; es dónde creo que caerá" | verificado por extracto — https://www.aoml.noaa.gov/general/lib/lib1/nhclib/Bibliographies/Cone%20of%20Uncertainty%20Literature%20Review_4_10_19%20%281%29%20%281%29.pdf ; https://www.weather.gov/news/101722-jamie-rhome-cone |
| **Gneiting, Balabdaoui, Raftery (JRSS-B 2007)**: "máxima nitidez sujeta a calibración"; diagnósticos: histograma PIT, calibración marginal, diagrama de nitidez | La página de intervalos debe mostrar **cobertura y ancho juntos** (una banda enorme siempre cubre) | verificado — https://sites.stat.washington.edu/people/raftery/Research/PDF/Gneiting2007jrssb.pdf |
| **FiveThirtyEight, "Checking our work"**: página pública de calibración de todos sus pronósticos desde 2008, con *skill scores* | Precedente directo de una página "¿funciona?" con calibración; ojo: la versión original se perdió (riesgo de depender de terceros → todo en el repo) | verificado por extracto — https://projects.fivethirtyeight.com/checking-our-work ; https://www.natesilver.net/p/how-to-judge-an-election-model |

---

## 3. Cómo comunicar "mi modelo vs. el oficial" honestamente

1. **Una cifra, con intervalo y con muestra.** "MAPE 2,1 % [1,9–2,3] vs. 2,5 % [2,3–2,7] del Coordinador,
   sobre 214 días". IC entre corchetes y coma decimal como en fútbol. Calcular el IC con bootstrap por
   bloques de días (las horas de un día no son independientes). *Estado del método:* recomendación
   propia; la dependencia de errores reduce la potencia del test DM — verificado,
   https://www.york.ac.uk/media/economics/documents/discussionpapers/2021/2103.pdf (extracto).
2. **Test de Diebold-Mariano con corrección Harvey-Leybourne-Newbold**, explicado en una línea:
   "¿la diferencia podría ser suerte? Probabilidad de que sí: 3 %". El propio Diebold advierte que
   DM compara **pronósticos**, no modelos — verificado, https://www.nber.org/papers/w18391 ; DM
   sobre-rechaza en muestras chicas → HLN — verificado por extracto,
   https://search.r-project.org/CRAN/refmans/forecast/html/dm.test.html .
3. **Mostrar la diferencia, no dos líneas.** Kale 2021 muestra que la gente juzga por distancia entre
   centros; por eso el gráfico principal del marcador es **la diferencia diaria de error (oficial − mío)**
   como barras arriba/abajo de cero, más su media acumulada con banda. Dos curvas de error acumulado
   que casi se tocan engañan.
4. **Rachas y días malos a la vista.** Contador "gané X de los últimos 30 días", y una lista fija
   "mis 5 peores días" con causa (mismo formato que el reporte del Coordinador: peor día y causa).
   No esconder: un sitio que muestra sus fracasos es más creíble (precedente: 538 y la auditoría del
   BoE, arriba).
5. **Provisorio vs. oficial.** Como RTE (datos consolidados/definitivos) y la demanda del Coordinador
   se revisa, el marcador lleva etiqueta "provisorio (dato en tiempo real)" u "oficial (dato
   definitivo)" y la fecha de corte.
6. **Registro sellado verificable.** Cada pronóstico publicado con: hora de emisión, hash del commit
   que lo fijó y enlace a GitHub; el commit debe ser **anterior** a la medianoche del día pronosticado
   y anterior a la publicación del pronóstico oficial que se compara (respetar la compuerta del PLAN
   §B.1.2). Mostrar en cada día un sello "Fijado 14:02 · commit a1b2c3d". *Estado:* práctica propia,
   heredada del registro sellado de fútbol; los *Forecast Hubs* epidemiológicos usan entregas por
   GitHub en formato de cuantiles y se evalúan con WIS — verificado,
   https://pmc.ncbi.nlm.nih.gov/articles/PMC7880475 ; que usen el timestamp del commit como sello,
   **no verificado**. Advertencia honesta en la página: un commit se puede reescribir; lo que lo hace
   creíble es que GitHub Actions lo publique automáticamente y que el historial sea público y lineal
   (no force-push en `main`).
7. **Nunca elegir el período que conviene.** El marcador arranca en una fecha fija declarada de
   antemano (inicio de la muestra en vivo) y no se reinicia al cambiar de versión; las versiones se
   marcan como líneas verticales.

---

## 4. Portada: responder en 10 segundos

Orden de arriba hacia abajo (en 390 px todo lo de los puntos 1–3 cabe sin scroll, salvo el gráfico):

1. **Titular con el dato de mañana** (texto, no gráfico):
   "Mañana, lunes 15 de diciembre, Chile consumirá unos **10.900 MW** en la hora punta (21 h),
   **entre 10.600 y 11.200** en 9 de cada 10 casos. El Coordinador espera 11.050 MW."
2. **Marcador en una línea** (tarjeta): "Desde el 1 de enero de 2027, mi error medio es **2,1 %**
   [1,9–2,3]; el del Coordinador, **2,5 %** [2,3–2,7]. Gané 118 de 180 días. Diferencia que no parece
   suerte (p = 0,01)". Si no gana: decirlo igual ("todavía no le gano").
   Etiqueta "provisorio" y fecha.
3. **Qué es** (una frase, primera persona): "Pronostico cada día la demanda eléctrica de Chile hora a
   hora y la comparo con el pronóstico oficial. Todo queda sellado en GitHub antes de que ocurra."
4. **Gráfico principal** (ECharts `line`): 24 h de mañana; banda 90 % (claro) y 50 % (más intenso)
   del mismo tono energía; mediana mía línea 2 px; oficial del Coordinador línea gris discontinua
   (doble código: color + trazo); a la izquierda, sombreado, **las últimas 24–48 h reales** con mi
   pronóstico de ayer encima, para que se vea en el acto si "funciona". Marca del peak previsto.
   Bajo el gráfico, una línea: "La banda oscura contiene la demanda real la mitad de las horas;
   la clara, 9 de cada 10. Último mes: 52 % y 88 %."
5. **Tres enlaces "qué mirar"**: ¿Le gano al Coordinador? · ¿Cuándo me equivoco? · ¿Mis bandas dicen
   la verdad?

---

## 5. Recomendaciones por página (ECharts + texto)

| # | Página | Gráfico principal (ECharts) | Secundario | Texto clave (1–2 frases) |
|---|---|---|---|---|
| 1 | **Pronóstico de mañana** | `line` con bandas por apilado (serie inferior invisible + serie "ancho" con `areaStyle`, `stack`) — técnica del ejemplo oficial *confidence band*, **no verificado** en esta sesión | **Quantile dotplot** del peak: 20 puntos (`scatter` con `symbol: circle` apilados por bin) para la magnitud y otro para la hora; tabla 24 filas desplegable | "Cada punto es uno de 20 escenarios igual de probables." + selector de fecha (máquina del tiempo) que muestra el pronóstico sellado de ese día y lo real |
| 2 | **Yo vs. el Coordinador** | `bar` diario de (error oficial − mío), verde-azulado arriba si gano, naranja abajo si pierdo (Okabe-Ito, sin rojo/verde) + `line` de la media acumulada con banda de IC | MAPE por hora (`bar` agrupado mío/oficial), por tipo de día; tarjetas de racha; "mis 5 peores días" | "Barras hacia arriba: días que gané." Resultado DM/HLN en lenguaje llano. Marcadores provisorio/oficial |
| 3 | **Mapa de errores** | `heatmap` hora × día de semana y hora × mes, escala **divergente** azul–blanco–naranja centrada en 0 para sesgo; secuencial de un tono (tipo viridis/cividis) para error absoluto | `calendar` + `heatmap` anual coloreado por MAPE diario; clic → explicador del día | "Más oscuro = me equivoqué más. Naranja = me quedé corto; azul = me pasé." |
| 4 | **Peaks** | `scatter` hora prevista vs. hora real del máximo (diagonal = acierto) y `bar` de error en MW del peak | Proporción de días con la hora del peak exacta/±1 h, mía vs. oficial | "Acerté la hora del máximo en X de cada 10 días." |
| 5 | **Anatomía de la demanda** | `line` de curvas diarias típicas por año (2018→2026) mostrando el **hundimiento solar del mediodía**; small multiples por zona | `scatter` demanda vs. temperatura con curva suavizada | Texto narrativo corto, una idea por gráfico |
| 6 | **Explicador de un día** | `bar` horizontal tipo cascada (waterfall con `stack` transparente) de contribuciones SHAP agrupadas en 5–7 familias (temperatura, calendario, tendencia, solar, feriado…), nunca 40 variables | Curva del día con mío/oficial/real | "Mañana pronostico 300 MW más que un martes típico, sobre todo por el calor (+220 MW)." |
| 7 | **Calidad de intervalos** | `bar` cobertura real vs. nominal (50 % y 90 %) por hora del día con línea de referencia (`markLine`) y IC de la cobertura | Ancho medio de la banda (nitidez) en el mismo panel (Gneiting); histograma PIT para quien quiera más | "Si mis bandas son honestas, la barra toca la línea. Bandas anchas siempre aciertan; por eso muestro también su ancho." |
| 8 | **Horas punta y reglas locales** | `line` comparando curva media de días hábiles en meses con/sin control de punta; antes/después del cambio de hora; feriados vs. hábiles | `markArea` sombreando el horario de punta | Explicación regulatoria en 3 líneas con enlace a la norma |
| 9 | **Reporte mensual propio** | Mismo formato que el PDF del Coordinador: MAPE del mes, peor hora, peor día y causa; tabla lado a lado mío/oficial | `bar` MAPE mensual histórico ambos | "Formato copiado del reporte oficial para comparar peras con peras." |
| 10 | **Versiones y experimentos** | Línea de tiempo (`line` del error rodante con `markLine` vertical por versión) | Lista de experimentos fallidos con su resultado | "Lo que probé y no funcionó." |
| + | **Glosario** | Sin gráficos; cada término con ejemplo numérico del propio sitio | — | MAPE, MAE, compuerta, cobertura, Diebold-Mariano, banda, provisorio |

Reglas transversales: título de cada gráfico = **la conclusión** ("A mediodía me equivoco el doble"),
no la descripción ("Error por hora"); unidades siempre (MW, %); hora local de Chile y aviso en los días
de cambio de hora (23 o 25 horas); tooltips con valor mío, oficial y real en la misma caja.

---

## 6. Accesibilidad, modo oscuro y móvil

- **ECharts `aria`**: con `aria.show: true` ECharts genera una descripción textual del gráfico a partir
  de título, series y datos; desde ECharts 5 hay que importar y registrar `AriaComponent` a mano, si no,
  no funciona. **Decals** (`aria.decal.show`) agregan patrones además del color para daltónicos —
  verificado, https://echarts.apache.org/handbook/en/best-practices/aria . Usar decal en barras
  mío/oficial; en líneas, usar trazo (continua vs. discontinua) y etiqueta directa al final de la línea
  en vez de leyenda.
- **Contraste WCAG 1.4.11**: líneas, barras y elementos necesarios para entender el gráfico ≥ 3:1
  contra el fondo — verificado, https://www.w3.org/WAI/WCAG21/Understanding/non-text-contrast . La
  banda del 90 % puede ser tenue (no es imprescindible por sí sola) **solo si** la del 50 % y la mediana
  cumplen 3:1; verificar en claro y oscuro.
- **Paleta**: Okabe-Ito (#E69F00, #56B4E9, #009E73, #F0E442, #0072B2, #D55E00, #CC79A7, #000000) para
  categorías — verificado por dos fuentes, https://siegal.bio.nyu.edu/color-palette/ . Nunca rojo/verde
  para gané/perdí (Electricity Maps ofrece modo daltónico justamente por su escala verde→rojo —
  verificado, https://electricitymaps.com/platform/map ). Divergente azul–naranja para sesgo.
- **Modo oscuro**: definir dos temas ECharts (`registerTheme`) con colores recalculados, no invertir;
  las bandas con opacidad fija se ven distinto sobre negro → revisar contraste por tema. Electricity
  Maps lo ofrece como opción (verificado, misma fuente). Recomendación propia.
- **Móvil**: ECharts `baseOption` + `media` con `query` por ancho para mover leyenda, reducir `grid` y
  rotar etiquetas — verificado (documentación oficial v4),
  https://apache.googlesource.com/echarts-doc/+/refs/heads/v4/en/tutorial/media-query.md . En 390 px:
  eje X cada 3 h, tooltip con `confine: true`, nada de zoom por arrastre (choca con el scroll), heatmaps
  hora × mes girados o reemplazados por small multiples. Probar con Playwright 390/1440, claro/oscuro
  (ya en SESION §7).
- **Movimiento**: respetar `prefers-reduced-motion` (desactivar animaciones de ECharts y cualquier HOP).
  Recomendación propia.
- **Tabla alternativa** bajo cada gráfico ("ver datos") y CSV descargable, como CAISO — verificado que
  CAISO ofrece CSV, https://www.caiso.com/todays-outlook .

---

## 7. Lo que no pude verificar

- Gráficos en vivo de gridstatus.io, ERCOT, NESO (403) y Energy-Charts (carga por JS): solo títulos
  y extractos.
- Si el Coordinador publica el MAPE mensual en una página web además de los PDF; la búsqueda no lo encontró.
- El ejemplo oficial de bandas de confianza de ECharts (técnica conocida, no la abrí esta sesión).
- Año final de publicación del capítulo de Padilla, Kay y Hullman.

---

## Qué cambia en el plan

1. **Portada = titular en texto + marcador + gráfico**, en ese orden. El número de mañana y el
   marcador se leen antes que el gráfico. Incluir las últimas 24–48 h reales con mi pronóstico de ayer,
   para que "si funciona" se vea sin clic.
2. **Bandas explicadas en frecuencias** ("9 de cada 10 horas") con la cobertura del último mes al lado;
   frase anti-cono ("no es cuánto varía la demanda"). Ningún operador muestra bandas: es el diferenciador,
   pero hay que enseñarlo.
3. **Página 1 agrega un quantile dotplot de 20 puntos para el peak** (magnitud y hora).
4. **Página 2 cambia el gráfico principal**: diferencia diaria de error (barras ±) + media acumulada
   con IC, en vez de dos curvas de error acumulado. DM con corrección HLN y bootstrap por bloques de días.
   Agregar "mis 5 peores días" y racha.
5. **Página 7 muestra cobertura y ancho juntos** (calibración + nitidez).
6. **Registro sellado visible en cada día**: hora de emisión + hash del commit + enlace, y regla de que
   el commit precede a la compuerta; sin force-push en `main`. El marcador arranca en una fecha fija
   declarada antes y no se reinicia entre versiones.
7. **Accesibilidad obligatoria en el componente de gráfico común**: `AriaComponent` registrado,
   `aria.show`, decals en barras, trazo continuo/discontinuo mío/oficial, Okabe-Ito, sin rojo/verde,
   3:1 verificado en ambos temas, `media` para 390 px, `prefers-reduced-motion`, tabla "ver datos" + CSV.
8. **Títulos de gráfico = conclusiones**, y etiqueta provisorio/oficial con fecha de corte en todo número
   de error.
9. Nueva tarea pequeña: revisar si el Coordinador expone su MAPE mensual fuera de los PDF; si no, la
   página 9 es además un aporte (nadie lo muestra como dato web).
