# 03 — Estado del arte day-ahead (2023–2026)

Investigación hecha el 2026-12-13 (solo lectura y web). Las fuentes se consultaron ese mismo día. Cada afirmación lleva una de estas etiquetas:
- **verificado:** lo leí en la fuente primaria (abstract, tabla o texto del paper).
- **no verificado:** viene de un resumen secundario o no lo pude confirmar.
- **contradice el PLAN:** choca total o parcialmente con lo que dice `PLAN.md` (B.2, B.3, B.7, B.8).

Cuando un porcentaje dice "(cálculo propio)", lo derivé yo de las tablas del paper; no lo reporta el paper.

---

## 1. Competencias: ganadores y lecciones

### 1.1 GEFCom2014 (carga probabilística)
- El equipo Tololo (Gaillard, Goude y Nedellec, EDF) ganó la pista de carga y también la de precios. Usaron GAM sobre la media, escenarios de temperatura y regresión cuantílica, más agregación robusta. Ajustar un GAM por cuantil les daba problemas numéricos, así que modelaron la media con GAM y los cuantiles aparte. **verificado** (abstract IJF 2016). https://econpapers.repec.org/RePEc:eee:intfor:v:32:y:2016:i:3:p:1038-1050 · https://blog.drhongtao.com/2015/10/gefcom2014-winners.html
- **Lección:** GAM + agregación + escenarios de clima ya era el método ganador en 2014. El linaje EDF (GAM → Kalman → opera) es el mismo que ganó en 2021.

### 1.2 GEFCom2017 (jerárquica probabilística)
- Participaron más de 300 personas de más de 30 países. Fue la primera edición con datos externos permitidos y pronóstico ex ante en tiempo real. **verificado** (abstract de Hong, Xie y Black, IJF 2019). https://ideas.repec.org/a/eee/intfor/v35y2019i4p1389-1399.html
- Entre los métodos de los mejores equipos hay regresión cuantílica (Ziel), boosting, redes y quantile random forests (Smyl y Hua), redes neuronales (Dimoulkas et al.), boosting reconciliado en la jerarquía (Roach) y combinación de pronósticos (de Hoog y Abdulla). **verificado** (solo títulos y abstracts; el ranking exacto no lo leí). https://blog.drhongtao.com/2019/04/gefcom2017-hierarchical-probabilistic-load-forecasting.html
- El PLAN dice que en GEFCom ganan "regresión cuantílica, GAM y boosting con buen tratamiento de temperatura". **Coherente.**

### 1.3 Competencia IEEE DataPort post-COVID (2021): la referencia directa
Datos: una ciudad no revelada, carga horaria desde 2017-03-18 con pronósticos meteorológicos. Con datos hasta las 08:00 de D−1 había que pronosticar D (horizonte de 16/17 a 40 h). Se evaluó con MAE entre el 2021-01-18 y el 2021-02-16. **verificado.** Esta compuerta es idéntica a la del proyecto.

**1.er lugar: de Vilmarest y Goude (EDF), "State-Space Models Win…" (arXiv 2110.00334, 2021-10-01).** **verificado** (PDF leído):
- **Kalman sobre modelos linealizados.** Los efectos no lineales del GAM se congelan, y el vector de estado son los efectos del GAM (lineales y no lineales) tratados como variables. En el MLP solo se adapta la última capa. **El filtro no reestima la base de splines: reajusta el peso de cada efecto.**
- **Cómo fijan Q.** Probaron seis variantes:
  - **Static:** Q = 0, P₁ = I, σ² = 1.
  - **Static break:** Q = 0 salvo Q = I el 1 de marzo de 2020.
  - **Dynamic:** Q y σ² constantes por máxima verosimilitud. Q/σ² es diagonal con valores en {2^j, −30 ≤ j ≤ 0} y se elige con un procedimiento codicioso que cambia un coeficiente por paso, sobre el entrenamiento.
  - **Dynamic break.**
  - **Dynamic big:** σ² = 1 y Q ∝ I, calibrada con los datos de 2020.
  - **VIKING:** varianzas latentes estimadas en línea con Bayes variacional.

  Los autores dicen explícitamente que **EM "performs poorly"** en sus datos. **verificado.**
- **Cuánto ganó la adaptación (Tabla III, MAE en MW, período de evaluación, ya con corrección intradía):**

  | Variante | GAM | Lineal | MLP |
  |---|---|---|---|
  | Offline | 22,7 | 22,8 | 16,7 |
  | Static | 17,0 | — | — |
  | Dynamic | 15,3 | — | — |
  | Dynamic big | 12,4 | 11,2 | 12,4 |
  | VIKING | 12,7 | 11,5 | 12,5 |

  En el GAM, Dynamic big rebaja el MAE de 22,7 a 12,4 MW, **−45 %** (cálculo propio). **verificado.** El mejor ajuste fue un Kalman con Q constante proporcional a la identidad, pero los autores advierten que **"no es el caso en los datos previos a la competencia"**: la variante ganadora depende del período.
- **Corrección intradía.** Ajustan un AR sobre los residuos de cada modelo con las últimas 24 h disponibles, optimizado por horizonte, porque a las 08:00 la hora 8 de D se puede predecir con un rezago de 25 h y no de 48 h. Con el MLP, el MAE baja **57 %** en el período de evaluación. En el período estable (Tabla II), el GAM baja de 20,7 a 19,3 MW, **−7 %** (cálculo propio). **verificado.**
- **Corrección del clima pronosticado.** Ajustan un AR sobre los residuos del pronóstico meteorológico. El MAE de la temperatura baja de 3,00 a 1,69 °C, **−44 %** (cálculo propio, Tabla I). **verificado.**
- **Agregación.** Usan ML-Poly (`opera`) con pesos independientes por hora del día. Agregando 28 expertos (4 familias × 7 adaptaciones), el MAE es 10,9 MW, contra 11,2 del mejor experto (**−2,7 %**, cálculo propio). En la competencia usaron 72 expertos. Un exceso de expertos empeora el resultado, así que los seleccionaron de forma codiciosa con el MAE del último mes. También incluyeron como expertos cuantiles gaussianos del Kalman y un "GAM como si fuera sábado". **verificado.**
- **Lección operativa.** Los cambios manuales que hicieron día a día empeoraron el resultado: con la estrategia inicial sin tocar habrían tenido 10,51 MW en vez de 10,84. En sus palabras: "We should have trusted the aggregation's robustness." **verificado.**
- Código: https://gitlab.com/JosephdeVilmarest/state-space-post-covid-forecasting (citado en el paper). **no verificado** que siga en línea.

**3.er lugar: Ziel, "Smoothed Bernstein Online Aggregation…" (arXiv 2107.06268, 2021-07-13).** **verificado** (PDF leído; el texto dice "scored 3rd", aunque el abstract dice "won"):
- El método tiene cuatro pasos: limpieza, ajuste de feriados (con log-carga y *dummies* de impacto ajustado, porque el origen de los datos no se revelaba), un pool de modelos y BOA suavizado. El pool incluye STL+ETS, lasso de alta dimensión con distintas ventanas (D = 76 a 1122 días) y GAM.
- La BOA se suaviza con splines a lo largo de los 24 horizontes. λ se elige cada día minimizando un MAE descontado con olvido ξ = 0,01, lo que equivale a unos 100 días efectivos.
- **Solo 5 modelos** quedaron seleccionados (de forma codiciosa, sobre 60 días de calibración): tres lasso, un GAM y un STL+ETS.
- **Resultado: la combinación reduce el MAE en ~10 % respecto del mejor modelo individual** (validación). **verificado.**
- **Lección:** modelos con ventanas cortas (3 a 7 meses) y largas (3 años) conviven. Los de ventana corta pesan más a 40 h. Ziel recomienda probar *fixed share* y olvido de *regret*.
- El PLAN (B.2) dice "1.er lugar de Vilmarest y Goude; 3.er lugar Ziel". **verificado.**

### 1.4 BigDEAL Challenge 2022 (peak diario: magnitud, hora y forma)
- Hubo 78 equipos y 121 participantes de 27 países, y 14 equipos llegaron a la final ex ante. Amperon quedó 1.º en magnitud y 2.º en hora y forma. KIT-IAI ganó hora y forma. **verificado** (blog de Tao Hong, 2022-12-19). https://blog.drhongtao.com/2022/12/bigdeal-challenge-2022-final-leaderboard.html
- "peaky-finders" (Donaldson, Browell y Gilbert, IET Smart Grid 2023/24) concluye que la regresión simple rinde bien en estaciones de baja variabilidad, que los ensambles son mejores en general y que el clima extremo degrada mucho la precisión. **verificado** (abstract). https://eprints.gla.ac.uk/320296/
- IDSIA (Rubattu, Maroni y Corani, arXiv 2305.05575) usó LightGBM probabilístico con selección de variables de temperatura y calendario y jerarquías temporales. Quedó en "posición alta", sin número exacto. **verificado** (abstract).
- El PLAN dice que "la elección de la fuente de clima resultó clave". **no verificado:** no lo encontré en las fuentes leídas (los datos de la final traían 6 estaciones; la selección de estaciones es plausible, pero no lo confirmé).

### 1.5 Competencias 2023–2026 de carga agregada
- **Reto en vivo de 41 días sobre la carga agregada de la red de transmisión alemana** (Bartz-Beielstein et al., arXiv 2608.05018, v4 2026-11-27):
  - El pipeline *spotforecast2-safe* "beats the ENTSO-E baseline".
  - Modelos locales deterministas y baratos ("macl2l") compiten con fundacionales de más de 100 M de parámetros, como Chronos-2.
  - El código y el leaderboard son públicos.

  **verificado** (abstract; sin números en el abstract). https://arxiv.org/abs/2608.05018
- **EnergyBench** (Genov, Martínez Alonso y Bergmeir, arXiv 2611.07784, 2026-11-05) es un benchmark en vivo alineado con la compuerta: 6 zonas europeas, 18 fundacionales, LightGBM y el pronóstico del TSO. Ver §3. **verificado.**
- PG&E/IISE Energy Analytics Challenge 2025: según un preprint de un participante (arXiv 2505.11390), regresiones por hora le ganaron a transformers. **no verificado** (no leí el ranking oficial).

---

## 2. GAM + Kalman, modelos de estados y agregación en línea

### 2.1 Evidencia cuantitativa de la adaptación
| Contexto | Estático | Adaptativo | Mejora | Fuente | Estado |
|---|---|---|---|---|---|
| Ciudad (IEEE DataPort), ene–feb 2021, MAE | GAM offline 22,7 MW | GAM Kalman dynamic big 12,4 MW | −45 % | 2110.00334, Tabla III | verificado |
| **Francia nacional, pre-COVID** (sep 2019 – mar 2020), MAPE | GAM 1,39 % | Kalman Dynamic 1,26 % | **−9 %** | Obst, de Vilmarest y Goude, arXiv 2009.06527, Tabla I | verificado |
| Francia, confinamiento (mar–abr 2020), MAPE | GAM 4,83 % | Kalman Dynamic Break 2,73 %; agregación 2,54 % | −43 % / −47 % | ídem | verificado |
| Francia, posconfinamiento (abr–jun 2020), MAPE | GAM 3,12 % | Kalman Dynamic 1,89 %; agregación 1,44 % | −39 % / −54 % | ídem | verificado |
| **Gran Bretaña, demanda neta regional (con solar embebida)**, nRMSE 2019 / 2020 / 2021 | GAM reentrenado a diario: 0,338 / 0,370 / 0,377 | GAM Kalman dinámico: 0,324 / 0,328 / 0,332 | −4,1 % / −11,4 % / −11,9 % | de Vilmarest et al., "Adaptive probabilistic forecasting of electricity (net-)load", IEEE TPWRS 39(2) 2024, arXiv **2301.10090**, Tabla I | verificado (el texto dice ~4/7/8 %; la tabla da 4,1/11,4/11,9 %) |
| GB, probabilístico (nRPS) | Offline 0,231 / 0,338 / 0,454 | GAM Kalman + QR-OGD con BOA de tasas 0,202 / 0,201 / 0,209 | −12,6 % / −40,5 % / −54 % | ídem, Tabla II | verificado (cálculo propio) |
| 7 ciudades de EE. UU., 2020–21, nRMSE | Incremental diario 0,223 / 0,214 | Kalman dinámico 0,194 / 0,198 | −13 % / −7,5 % | ídem, Tabla III | verificado |

Fuentes: https://arxiv.org/pdf/2110.00334 · https://ar5iv.labs.arxiv.org/html/2009.06527 · https://ar5iv.labs.arxiv.org/html/2301.10090

**Lectura:** en un sistema estable y nacional (Francia, el caso más parecido a un SEN agregado), Kalman le saca **~9 %** de MAPE al GAM estático. Contra un GAM que ya se reentrena a diario, saca **4–12 %**. Las ganancias de 40–50 % solo aparecen con quiebres (COVID). Para Chile, con baterías y solar creciendo, lo razonable es esperar algo entre ambos extremos. **Esto es una inferencia, no una medición.**

### 2.2 Detalles operativos que el PLAN debe copiar
- **Variante y Q.** En TPWRS 2024 y en el paper de Francia, la variante *dynamic* usa Q diagonal y esparsa, elegida por máxima verosimilitud con un procedimiento codicioso sobre la grilla {2^j}, que implementa el paquete `viking`. P₁ y σ² tienen forma cerrada dado Q/σ². Es una estimación en lote sobre el entrenamiento; después el estado se filtra en línea. **verificado.**
- **VIKING no fue la mejor variante en la competencia** (12,7 contra 12,4 MW de dynamic big), aunque quedó cerca, y es la opción que no requiere elegir Q a mano. **verificado.**
- **Probabilístico:** regresión cuantílica sobre los residuos del Kalman, actualizada con descenso de gradiente en línea sobre la pinball. La tasa de aprendizaje no se elige: se agregan con BOA las tasas 10^i, −8 ≤ i ≤ 0 (`opera`, por cuantil). **verificado.** Es exactamente el diseño de H8 del PLAN, con una receta concreta.
- **Paquetes:**
  - `viking` 1.0.2 (CRAN, 2023-10-06): filtro de Kalman y VIKING. **verificado.** https://cran.r-project.org/package=viking
  - `opera` 1.2.0 (CRAN): ML-Poly y BOA. **verificado.** El README de GitHub dice que también está disponible en Python; no confirmé el nombre del paquete en PyPI ni su API (**no verificado**). https://github.com/Dralliag/opera
  - `profoc` 1.3.4 (CRAN, 2026-01-23; Berrisch y Ziel) implementa BOA suavizada con P-splines y base, y *CRPS learning*. **verificado.** https://cloud.r-project.org/web/packages/profoc/index.html

### 2.3 Agregación: cuánto aporta
- Ziel 2021: **~−10 %** de MAE contra el mejor modelo individual (validación, 5 modelos). **verificado.**
- de Vilmarest y Goude 2021: **−2,7 %** contra el mejor experto (28 expertos). **verificado.**
- Francia: en el posconfinamiento, la agregación da 1,44 % contra 1,59 % del mejor Kalman (−9 %, cálculo propio). En el período estable no gana: 1,28 % contra 1,26 %. **verificado.**
- EnergyBench: los ensambles de mediana de modelos con covariables encabezan el ranking global. **verificado.**
- **Conclusión:** la agregación aporta poco en régimen estable y mucho cuando hay cambios. En ambos casos protege contra elegir mal el modelo.

---

## 3. Modelos fundacionales con covariables

| Estudio | Contexto | Resultado clave | Estado |
|---|---|---|---|
| **EnergyBench** (arXiv 2611.07784, 2026-11) | En vivo, 6 zonas europeas, carga day-ahead cada 15 min, 3 NWP congeladas, 32 días | **Carga:** las covariables de clima cambian el error de los fundacionales con covariables nativas en **−13 % a +4 %** (Chronos-2 −4 %, TimesFM 3.0 −1 %). TimesFM 2.5 con covariables por ridge empeora +31 %. Error relativo contra el ingenuo semanal en carga: ensamble híbrido 0,546; Chronos-2 con covariables 0,637; **LightGBM con 2 años 0,685**; **TSO pre-compuerta 0,605**. Los mejores modelos tienen 1–11 % menos error que el TSO en BE, NL y DE-LU, pero **41–59 % más en FR**. En las carreras compartidas, Chronos-2 tiene +8 % de error contra el TSO y LightGBM +22 %. LightGBM entrenado con solo 28 días fracasa (1,026). TabPFN-TS no aparece en carga. | verificado (texto y tablas 5–7) |
| **Kaljevic, Arzola y Zhang** (arXiv 2610.07232, 2026-10) | ISO-NE, NAU, CAISO, day-ahead, ruido sintético λ en las covariables | Con covariables perfectas, Chronos-2 mejora el MAE **9 % (CAISO) a 46 % (ISO-NE)** zero-shot y 16–51 % con ajuste fino (cálculo propio). Con ruido λ = 1, el MAE de Chronos-2 FT en ISO-NE sube +47 %; con λ = 5 sube +329 %. TimesNet degrada menos (+14 % / +168 %). El ajuste fino gana ~13–14 % con covariables y 4–6 % sin ellas. No incluye LightGBM ni TabPFN-TS. | verificado (tablas IV–V) |
| **Hertel et al.** (arXiv 2604.28149, 2026-04) | TransnetBW (~14 GW de peak), day-ahead, oct 2024 – sep 2025, **clima ERA5 (perfecto)** | MAPE: Chronos-2 con covariables 2,44 %, TabPFN-TS con covariables 2,55 %, Transformer con 8,75 años 2,34 %, ingenuo 5,24 %. Las covariables mejoran el MAE 27 % (Chronos-2) y 31,5 % (TabPFN-TS). | verificado (Tabla 1) |
| **Hertel et al.** (arXiv 2607.15705, 2026-07) | TSO, alimentadores de baja tensión y consumidores finales | Los transformers reducen el error 6,6–10,7 %. Chronos-2 compite zero-shot, pero **"missed special events in the TSO data"**. Contexto largo, covariables y reentrenamiento continuo importan. | verificado (abstract) |
| Meyer et al. (arXiv 2410.09487, IEEE Access 2025) | Hogares | Los fundacionales igualan a transformers entrenados desde cero. No aplica a carga agregada. | verificado (abstract) |
| Kim et al. (arXiv 2609.29096, 2026-09) | 7 zonas europeas, corrección de pronósticos publicados | Ver §4. | verificado |

**Lectura:**
- (a) **El PLAN acierta a medias.** Dice que "en carga eléctrica las covariables le aportan poco (≤ 10 %)". Eso vale en EnergyBench (cargas europeas agregadas, clima pronosticado real). Pero con clima perfecto el aporte llega a 27–50 %, y depende de cuán sensible al clima sea la carga. **contradice el PLAN (parcialmente).** Para Chile, con más de 60 % de carga minera plana, es plausible que el aporte esté en la parte baja, pero es una inferencia.
- (b) **Ninguna fuente muestra que un fundacional zero-shot le gane a un GAM o LightGBM bien ajustado con años de historia y clima.** En TransnetBW, el Transformer entrenado le gana a Chronos-2. En EnergyBench, LightGBM con 2 años queda cerca de Chronos-2 (0,685 contra 0,637). **verificado.**
- (c) Chronos-2 sí sirve **como experto diverso** dentro de un ensamble: los ensambles de mediana lideran EnergyBench.

---

## 4. Corrección y combinación con el pronóstico del operador

- **Aclaración de fuentes.** arXiv **2302.11017 no es Kazmi y Tao**: es Möbius, Watermeyer, Grothe y Müsgens, "Enhancing Energy System Models Using Better Load Forecasts" (2023-02-21). Kazmi y Tao es otro paper: "How good are TSO load and renewable generation forecasts", Applied Energy 323 (2022), con 16 países y 5 años. Concluye que el error crece de forma lineal con la demanda y que la mayoría de los TSO tiene margen de mejora; en el abstract no hay un modelo de corrección con números. **verificado.** https://ideas.repec.org/a/eee/appene/v323y2022ics0306261922008753.html
- **Möbius et al. (DE-LU, 2017–2019):**
  - **Modelo:** el error del TSO se modela como la media de los errores pasados por hora de la semana (168 valores) más un SARMA(1,1)(1,1)₂₄. Usa ventana móvil de 1 año, **sin clima** y solo datos hasta la última hora de ayer.
  - **Resultado:** el MAE baja de 1.691 a 1.254 MWh (**−25,9 %**), el RMSE −21,5 % y el MSE −38,4 %. El sesgo pasa de +656 a −99 MWh. La mejora es mayor en las horas 2–5 y 16–20 y en días laborales.
  - El texto de la introducción dice "26 % de MSE", pero la tabla da 38 % (el 26 % coincide con el MAE). **verificado** (Tabla 2). https://ar5iv.labs.arxiv.org/html/2302.11017
- **Kim, Byun, Lee y Jang (arXiv 2609.29096, 2026-09):**
  - **Método:** combinan en el símplex el pronóstico publicado, un corrector estático y uno en línea, y aprenden solo de pérdidas ya disponibles.
  - **Resultado:** en 7 zonas europeas baja el MSE medio en las 7. En cambio, **los correctores individuales suben el MSE hasta +102 % en las zonas donde el pronóstico publicado es más preciso**.
  - **Datos provisorios:** aprender con el dato provisorio solo mejora 4 de 7 zonas; con el dato definitivo mejora las 7.

  **verificado** (abstract). https://arxiv.org/abs/2609.29096
- **EnergyBench:** el TSO solo es fuerte en Francia. En BE, NL y DE-LU, los mejores modelos lo superan por 1–11 %. **verificado** (el PLAN lo dice y se confirma; las cifras por zona solo están en figuras).
- **Implicancia para Chile.** El oficial (MAPE mensual de 1,9–3,8 %) se parece más a un "operador razonable" que al TSO alemán de 2017–19. Un corrector simple puede empeorarlo. Se necesita **control de pérdida**: combinación convexa con el oficial como ancla, o agregación que lo incluya como experto. **Esto es una inferencia.**

---

## 5. Sistemas que cambian: solar detrás del medidor y baterías

- Lo más cercano con evidencia es la **demanda neta regional de GB con solar embebida** (TPWRS 2024): el Kalman dinámico mantiene el nRMSE casi constante (0,324 → 0,332) mientras el GAM offline se degrada (0,356 → 0,635) entre 2019 y 2021. Hay material suplementario y datos en Zenodo y Bristol. **verificado.** https://zenodo.org/records/7849665
- PNNL VRN3P / "Forte" (2026): red recurrente variacional para demanda neta day-ahead con alta penetración solar, de código abierto. **no verificado** (resumen de búsqueda). https://www.osti.gov/servlets/purl/3012343
- **No encontré papers con código que modelen la carga de baterías dentro de la demanda agregada day-ahead.** **no verificado** (búsqueda negativa). La parte de H3 sobre baterías queda sin referencia publicada: es aporte propio y es riesgo.
- Lecciones transversales:
  - Reentrenamiento continuo y contextos largos (2607.15705). **verificado.**
  - Ventanas cortas y largas en el mismo pool (Ziel). **verificado.**
  - Fundacionales que fallan en eventos especiales (2607.15705), lo que respalda H9. **verificado.**

---

## 6. Ranking: qué da el mayor salto

Ordenado por mejora esperada y evidencia, en el contexto de un SEN agregado con compuerta a las 08:00 de D−1.

1. **GAM con efectos congelados + Kalman dinámico (Q por máxima verosimilitud codiciosa, `viking`) + corrección AR intradía de residuos con los últimos datos disponibles.**
   - Evidencia: −9 % de MAPE en Francia estable; −4 a −12 % contra un GAM reentrenado a diario (GB, demanda neta); −45 % en régimen de quiebre.
   - La corrección intradía aporta −7 % en régimen estable y hasta −57 % en régimen cambiante.
   - Es el núcleo del ganador de 2021, con la misma compuerta.
2. **Agregación en línea por hora (ML-Poly / BOA suavizada en los 24 horizontes) de un pool pequeño y diverso (5–10 expertos, elegidos de forma codiciosa).**
   - Evidencia: −10 % contra el mejor individual (Ziel); −2,7 % (EDF); −9 % en posconfinamiento (Francia).
   - Más expertos no es mejor.
3. **Incluir el pronóstico oficial como experto o ancla, con un corrector de sesgo por hora de la semana + SARMA, combinado bajo control de pérdida.**
   - Evidencia: −26 % de MAE sobre el TSO alemán (Möbius).
   - Riesgo documentado: +102 % de MSE si se corrige sin control frente a un operador preciso (Kim et al.).
4. **Corrección estadística del clima pronosticado (AR sobre los residuos de la NWP) antes de alimentar los modelos.**
   - Evidencia: −44 % de MAE en temperatura (EDF 2021).
   - Se conecta con el hallazgo de 2610.07232 de que el ruido de las covariables destruye la ventaja de Chronos-2.

**No entra en el top:** fundacionales zero-shot como modelo principal. La evidencia es que igualan, pero no superan, a modelos bien entrenados. Su aporte de clima en carga agregada real es pequeño (EnergyBench) y fallan en eventos especiales. Sirven como experto del pool.

---

## Qué cambia en el plan

1. **B.7 Nivel 2 (GAM adaptativo).**
   - Precisar que el Kalman **no actualiza los coeficientes de los splines de `pygam`**: congela los efectos del GAM y usa como regresores los efectos ya evaluados (unos 10–20 por modelo horario). Eso deja el estado en baja dimensión y estable.
   - Estimar Q como en `viking`: diagonal, grilla {2^j}, codicioso por máxima verosimilitud; **no usar EM**.
   - Probar también "Q ∝ I calibrada con el último año" (dynamic big) y VIKING. Elegir con el último mes de validación.
   - Reemplazar "partiendo por la variante dinámica" por "comparar static, dynamic, dynamic big y VIKING, y agregarlas todas como expertos".
2. **Agregar al Nivel 2 la corrección AR intradía de residuos.** Un AR por horizonte con las últimas horas disponibles a las 08:00 de D−1. Hoy está implícita en H7 y en el Nivel 6, pero en la competencia fue la segunda fuente de mejora. Debe ir **en el núcleo**, no como extensión.
3. **Agregar a B.4.2 / H2 un corrector del pronóstico meteorológico** (AR sobre los residuos de la NWP contra la observación, por variable y zona) antes de las variables de B.6.
4. **H5 / Nivel 4:**
   - Limitar el pool a 5–10 expertos con selección codiciosa.
   - Usar ML-Poly por hora y BOA suavizada en el horizonte (`profoc`), con olvido de unos 100 días.
   - **Congelar el procedimiento**, sin cambios manuales día a día; en la competencia los cambios manuales empeoraron el MAE de 10,51 a 10,84 MW.
5. **Corrector del oficial (Nivel 4):**
   - Especificarlo como media por hora de la semana + SARMA(1,1)(1,1)₂₄, siguiendo a Möbius et al.
   - Combinarlo con **control de pérdida** (símplex {oficial, corrector estático, corrector en línea}), siguiendo a Kim et al. 2026.
   - Entrenarlo con el dato **definitivo** de demanda, no con el provisorio.
   - Corregir la cita: 2302.11017 es Möbius et al.; Kazmi y Tao 2022 es otro paper, sin modelo de corrección.
6. **Nivel 5 (H8):** adoptar la receta de TPWRS 2024, regresión cuantílica sobre los residuos del Kalman con descenso de gradiente en línea y tasas agregadas con BOA, antes de ACI. Compararla contra los cuantiles gaussianos del propio Kalman.
7. **B.2, fila de modelos fundacionales:** reescribir la frase "≤ 10 %". Las covariables aportan −13 % a +4 % en carga agregada real con NWP (EnergyBench) y hasta 27–50 % con clima perfecto (2604.28149, 2610.07232). Agregar que Chronos-2 falla en eventos especiales del TSO (2607.15705). Mantener a Chronos-2 solo como experto.
8. **B.2, fila de BigDEAL:** marcar "la fuente de clima fue clave" como no verificado o quitarlo. El hallazgo verificado es que los ensambles ganan en general, la regresión simple rinde en estaciones tranquilas y el clima extremo domina el error.
9. **B.8:** agregar la referencia externa de magnitud. En sistemas estables, Kalman contra GAM estático rinde ~9 % y la agregación entre 0 y 10 %. Una mejora mucho mayor en el backtest 2023–2024 debe tratarse como sospecha de fuga de información.
10. **Riesgo nuevo (H3, baterías):** no hay literatura con código sobre la carga de baterías dentro de la demanda agregada day-ahead. Es aporte original y requiere ablación propia.
