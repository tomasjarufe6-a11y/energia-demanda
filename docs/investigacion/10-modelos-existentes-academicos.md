# 10 — Inventario crítico de modelos existentes (académicos, open source, competencias)

Fecha de consulta de todas las fuentes: 2026-12-13. Estados: **verificado** (leído en la fuente primaria o en su HTML), **no verificado** (solo resumen secundario, snippet o memoria), **contradice el PLAN**.
Contexto: PLAN.md B.2, B.3 (H1–H10) y B.7. Problema: demanda horaria agregada SEN, emisión 08:00 de D−1, horizonte 16–40 h, intervalos, rival = pronóstico del Coordinador.

---

## 0. Resumen en 6 líneas

1. Lo mejor documentado para *exactamente nuestro problema* (16–40 h, compuerta 08:00 D−1, sistema que cambia) sigue siendo **GAM/lineal + filtro de Kalman + corrección intradía de residuos + agregación en línea** (de Vilmarest & Goude 2021; Ziel 2021; Doumèche et al. 2023). Verificado.
2. En Francia 2022–23 (shock de sobriedad), Kalman llevó un GAM de 3,5 % a 1,9 % MAPE; la agregación quedó en 1,8 %. Verificado.
3. En el benchmark vivo y con compuerta EnergyBench (nov-2026) el operador solo es claramente fuerte en Francia; el mejor ítem de carga es una **mediana de modelos con covariables**; LightGBM necesita historia larga. Verificado.
4. Corregir el pronóstico del operador con un modelo simple funciona, pero **un corrector solo puede empeorar mucho donde el operador es bueno** (+102 % MSE); la combinación convexa "con piso" lo evita. Verificado (abstract).
5. Los fundacionales (Chronos-2, TabPFN-TS) son expertos válidos pero fallan en eventos especiales y se degradan con clima pronosticado ruidoso. Verificado (abstracts).
6. Nadie publica: compuerta honesta + clima archivado + componentes (BTM solar, baterías, industria) + reglas tarifarias locales + comparación continua contra el operador. Esa es la oportunidad.

---

## 1. Fichas

### F1. de Vilmarest & Goude (EDF) — ganador IEEE DataPort post-COVID (2021)
- **Fuente:** arXiv 2110.00334, HTML ar5iv https://ar5iv.labs.arxiv.org/html/2110.00334 ; versión revista IEEE OAJPE vol. 9, pp. 192–201 (2022), DOI 10.1109/OAJPE.2022.3141883. Código: https://gitlab.com/JosephdeVilmarest/state-space-post-covid-forecasting . **Verificado.**
- **Qué es:** expertos AR estacional, lineal, GAM gaussiano, RF, RF sobre residuos del GAM y MLP (15-10 neuronas); cada uno adaptado con filtro de Kalman (static, static break, dynamic, dynamic break, dynamic big) o VIKING; corrección intradía AR sobre residuos de las últimas 24 h; agregación ML-Poly (opera) por hora del día.
- **Datos:** carga de ~1,1 GW (sitio no revelado), entrenamiento desde 2017-03-18, evaluación 2021-01-18 a 2021-02-16 (30 días), MAE. Sin datos externos permitidos.
- **Compuerta:** idéntica a la nuestra: se pronostica D con datos hasta las 08:00 de D−1; antes de las 08:00 el último dato de carga tiene un día, después dos; pronósticos meteorológicos a 48 h fijos. **Verificado.**
- **Adaptación:** Kalman sobre los coeficientes (efectos del GAM como regresores lineales). La mejor variante fue "Dynamic big" (σ²=1, Q∝I); VIKING casi igual.
- **Probabilístico:** no (punto, MAE).
- **Resultados (MW, MAE, Tabla III/IV):** GAM offline 22,7 → GAM Kalman dynamic big 12,4; Lineal 22,8 → 11,2; agregación de todos 10,9; envío final 10,84 MW. Corrección intradía: −57 % MAE en el MLP. **Verificado.** Corrección meteo (Tabla I): MAE de temperatura pronosticada 3,00 °C → 1,69 °C corrigiéndola con sus propios rezagos. **Verificado.**
- **Aviso:** un resumen secundario (sobre arXiv 2502.10485) habló de "10,9 GW"; es **MW** (carga de 1,1 GW). El paper 2502.10485 no lo menciona en su abstract. **No verificado / error de la fuente secundaria.**
- **Qué le falta (Chile):** 30 días de evaluación (los 3 primeros no difieren significativamente, según Ziel); sin intervalos; sin componentes; sin reglas tarifarias (horas punta); sin solar detrás del medidor ni baterías; serie sin industria minera con caídas bruscas; no hay operador contra quien comparar.
- **Pieza a robar:** (a) Kalman "dynamic" con Q grande sobre efectos de GAM; (b) **corrección intradía de residuos** con el último dato disponible (= H7); (c) **corrección estadística del pronóstico meteorológico** con su error pasado (nuevo para H2); (d) agregación por hora del día.

### F2. Ziel — smoothed BOA, 3.º en IEEE DataPort post-COVID (2021)
- **Fuente:** arXiv 2107.06268 (HTML v1), IEEE OAJPE 2022, DOI 10.1109/OAJPE.2022.3160933; agregador en R `profoc` (https://github.com/BerriJ/profoc). **Verificado.**
- **Qué es:** preprocesamiento robusto (`tsrobprep`), **ajuste de feriados** (lasso sobre log-carga con dummies de feriado escaladas por la amplitud reciente; luego se fijan a cero para "limpiar" la serie), base de modelos STL+ETS, AR(p≤528), 2 GAM (mgcv) por bloque de horizonte, lasso por horizonte con ventanas 28–1123 días; combinación **BOA completamente adaptativa, suavizada con P-splines a través de los horizontes 17–40**, λ elegido cada día por MAE descontado (ρ=0,01 ≈ 3 meses).
- **Compuerta:** la misma de la competencia; meteo a 48 h. **Verificado.**
- **Resultado:** 3.º; los tres primeros no difieren significativamente; en un día de validación la combinación bajó ~10 % el MAE frente al mejor individual. El **lasso fue el mejor modelo individual**; GBM y redes no mejoraron la combinación. Ensamble final: 3 lasso + 1 GAM + 1 STL+ETS. **Verificado.** No reporta MAE absoluto en esa página.
- **Qué le falta:** sin intervalos en esta versión; sin reglas locales ni componentes; elecciones ad hoc (ρ, 60 días de validación) que el autor admite.
- **Robar:** ajuste/limpieza de feriados como preprocesamiento (H9); **mezclar ventanas cortas y largas** del mismo modelo como expertos distintos (las cortas pesan más en horizontes largos); suavizar pesos entre horas; `profoc` (también hace CRPS/cuantiles).

### F3. Doumèche, Allioux, Goude, Rubrichi — Francia en la crisis de 2022 (EDF/Orange, 2023)
- **Fuente:** arXiv 2309.16238 (HTML), código https://github.com/NathanDoumeche/Mobility_data_assimilation . **Verificado.**
- **Qué es:** benchmark público de carga nacional francesa 2013–2023: persistencia, SARIMA, GAM, Kalman estático/dinámico, Viking, agregación, GAM boosting, RF; con y sin índices de movilidad de telefonía móvil.
- **Resultado (período de sobriedad 2022-01-09 a 2023-02-28, Tabla 1):** GAM 3,5 % MAPE; Kalman dinámico 1,9 %; Viking 1,8 %; **agregación 1,8 %** (1,6 % con movilidad); RF 3,5 %. Movilidad mejora ~10 %. **Verificado.**
- **Qué le falta:** movilidad de Orange no existe para Chile; sin intervalos; Francia no tiene el peso minero/industrial chileno.
- **Robar:** evidencia fuerte para H4 (Kalman reduce el error a casi la mitad frente al GAM estático en un cambio estructural); y la idea de una **señal exógena de actividad** (en Chile: proxies diarios disponibles a la compuerta, p. ej. generación por zona minera — a investigar).

### F4. Gaillard, Goude, Nedellec — "Tololo", GEFCom2014 (1.º carga y precio)
- **Fuente:** IJF 32(3):1038–1050 (2016), https://econpapers.repec.org/RePEc:eee:intfor:v:32:y:2016:i:3:p:1038-1050 . 1.er lugar según cita secundaria (Fasiolo et al., arXiv 1707.03307). **Método verificado (abstract); ranking no verificado en fuente primaria.**
- **Qué es:** GAM gaussiano para media + GAM para varianza de residuos, luego regresión cuantílica lineal por cuantil sobre los efectos ajustados (quantGAM); agregación robusta.
- **Compuerta:** GEFCom2014 daba temperatura **observada** → no hay incertidumbre meteorológica. **No es honesto para operación.**
- **Qué le falta:** clima perfecto; EE. UU.; sin cambios estructurales fuertes.
- **Robar:** cuantiles en dos pasos (media GAM + escala de residuos + QR) — barato y es la base natural de H8.

### F5. Ziel & Liu — "simple_but_good", GEFCom2017 calificación
- **Fuente:** arXiv 1809.03561 / IJF 35(4) 2019. Overview: Hong, Xie & Black, IJF 35(4):1389–1399. **Verificado (abstract).**
- **Qué es:** log-carga = tendencia de largo plazo + resto; regresión cuantílica (lasso) con temperaturas y calendario.
- **Qué le falta:** jerarquía y horizonte mensual distintos al nuestro; temperatura de escenarios, no pronóstico operativo.
- **Robar:** transformación log y separación tendencia/resto (útil ante crecimiento de demanda y data centers).

### F6. Smyl & Hua — "Orbuculum", GEFCom2017
- **Fuente:** IJF 35(4):1424–1431, https://ideas.repec.org/a/eee/intfor/v35y2019i4p1424-1431.html . **Verificado (abstract).**
- **Qué es:** QRF, gradient boosting, redes, ensamble probabilístico.
- **Robar:** quantile random forest como experto probabilístico distinto (pero ver F2: los ML no lineales aportan poco en agregado).

### F7. Tao Hong "vanilla benchmark" + recency (Wang, Liu, Hong 2016)
- **Fuente:** IJF 32(3):585–597, https://econpapers.repec.org/RePEc:eee:intfor:v:32:y:2016:i:3:p:585-597 ; blog https://blog.drhongtao.com/2015/02/load-forecasting-recency-effect-big-data.html . **Cifras no verificadas en texto completo** (snippets): mejora 18–21 % sobre vanilla en el nivel agregado; MAPE 4,88 % → 3,86 % a un día (GEFCom2012).
- **Qué es:** MLR con tendencia, mes, día×hora, polinomio cúbico de temperatura × hora y × mes; recency = temperaturas rezagadas y medias móviles.
- **Compuerta:** usa temperatura observada (ex post). Sin rezagos de carga.
- **Qué le falta:** clima perfecto, sin adaptación, sin feriados especiales.
- **Robar:** baseline obligatorio de Nivel 1 (ya está en el PLAN) y las variables de recency (medias móviles 24/48/72 h ya están en B.6).

### F8. BigDEAL Challenge 2022 (peak: magnitud, hora, forma)
- **Fuente:** leaderboard https://blog.drhongtao.com/2022/12/bigdeal-challenge-2022-final-leaderboard.html (verificado): 78 equipos, 14 finalistas; Amperon 1.º en magnitud y top-2 en los tres; KIT-IAI ganó hora y forma; solo 4 equipos batieron el "recency benchmark" en todas las rondas.
- Un equipo bien ubicado: Rubattu, Maroni, Corani, arXiv 2305.05575 — LightGBM probabilístico + selección de variables por permutación de clusters de temperatura + **jerarquías temporales**. **Verificado (abstract).**
- **PLAN dice** "la elección de la fuente de clima resultó clave": **no verificado** (no aparece en las fuentes leídas).
- **Qué le falta:** EE. UU.; clima del organizador; sin operador.
- **Robar:** métricas de peak (hora, magnitud, forma) → H8; reconciliación de **jerarquías temporales** (horario ↔ diario) como mejora barata.

### F9. Repo `Crisvela67/pronostico-demanda-chile`
- **Fuente:** https://github.com/Crisvela67/pronostico-demanda-chile . **Verificado.**
- **Qué es:** LightGBM, rezagos 24/48/168 h, grados-día, feriados (`holidays`), temperatura Open-Meteo ponderada de Santiago, Antofagasta, Concepción. **Objetivo = generación bruta** (aproximación de demanda). Período 2018–2024; partición **no declarada**. MAPE 2,25 % vs. 3,48 % (semana anterior) y 4,26 % (ayer).
- **Compuerta:** rezago de 24 h para horizonte 24 h → **más información que el oficial** (que ve D−1 08:00 para 16–40 h); temperatura de "ayer", no pronóstico. Sin intervalos; sin comparación contra el Coordinador (está en "próximos pasos").
- **Robar:** nada técnico nuevo; sirve como **réplica justa** (Nivel 1) para mostrar cuánto se infla el MAPE sin compuerta.

### F10. OpenSTEF 4.0 (Alliander / LF Energy)
- **Fuente:** https://github.com/OpenSTEF/openstef , docs https://openstef.github.io/openstef/ , componentes https://openstef.github.io/openstef/user_guide/concepts/component_splitting.html . MPL-2.0. **Verificado (páginas de inicio y componentes).**
- **Qué es:** framework Python (≥3.12) modular: `openstef-models` (LightGBM, XGBoost, Chronos-2 vía `openstef-foundation-models` en ONNX), `openstef-beam` (backtesting y métricas), `openstef-meta` (meta-learning/selección), pronóstico probabilístico (en v3: regresión cuantílica y desviación estándar — no verificado para v4), **component splitting** solar/eólico/resto (splitter lineal preentrenado de v3.4.24, no reentrenable; invariante solar+eólico+otro = total). Horizonte 48 h; uso real en congestión de red de distribución.
- **Compuerta:** no verificada en la documentación leída (cómo restringe rezagos según publicación).
- **Qué le falta:** diseñado para alimentadores DSO neerlandeses; sin adaptación en línea tipo Kalman; sin agregación de expertos; el splitter no se puede reentrenar; sin reglas tarifarias chilenas.
- **Robar:** **arquitectura de backtest (BEAM)** y la idea de *component splitting* con invariante de suma (H3); posible rival "de producción" barato si su pipeline corre en Python.

### F11. EnergyBench (Genov, Martinez Alonso, Bergmeir, nov-2026)
- **Fuente:** arXiv 2611.07784 (HTML), sitio vivo energybench.foretec.co. **Verificado.**
- **Qué es:** benchmark vivo con compuerta para BE, NL, FR, DE-LU, DK1/DK2: precio, eólica, solar, carga; 43 entradas (18 fundacionales de 11 familias, lineales, LightGBM, ensambles).
- **Compuerta (modelo a copiar):** foto de datos a las 11:30; pronóstico bloqueado antes de 12:00 o se descarta; carga real hasta corte − 1 h; corridas NWP admitidas solo si se inicializaron con su retardo de publicación (3,5 h ICON-EU; 7 h GFS e IFS); el pronóstico del TSO no se entrega a los modelos de carga.
- **Resultados de carga (Rel. MAE vs. ingenuo, 2-oct a 2-nov-2026):** mediana-ensamble con covariables 0,546 (mejor); Chronos-2 con covariables 0,637; LightGBM "prod" (2 años, vida media 120 días, reentreno diario) 0,685; LightGBM con 28 días 1,026. En carreras pareadas: mejores modelos +4 % a +8 % más error que los operadores en total; el operador es **fuerte solo en Francia** (modelos 41–59 % peores allí; 1–11 % mejores en BE, NL, DE-LU). Covariables cambian Chronos-2 en −4 % en carga. **Verificado.** → **Confirma el PLAN B.2** (filas ENTSO-E y fundacionales).
- **Qué le falta:** un mes de evaluación en vivo; sin componentes; Europa.
- **Robar:** el **protocolo de compuerta para NWP** (retardo de publicación por modelo), la **mediana de expertos** como rival simple de BOA, y LightGBM con historia larga + ponderación por recencia (vida media) + reentreno diario.

### F12. Chronos-2 aplicado a carga
- **Fuentes:** paper del modelo arXiv 2510.15821 (covariables pasadas y futuras conocidas; **verificado**). Kaljevic, Arzola, Zhang, arXiv 2610.07232 (oct-2026): con covariables exactas o poco ruidosas Chronos-2 ajustado fue el mejor; con ruido severo, TimesNet fue más robusto (**verificado, abstract**; datasets no nombrados). Hertel et al., arXiv 2604.28149 (TSO de Baden-Württemberg): Chronos-2 y TabPFN-TS cero-disparo competitivos con un Transformer entrenado; covariables −27 % MAE en Chronos-2 (**cifra no verificada**, snippet) ; SHAP adaptado. Simeone, arXiv 2602.10848 (ERCOT 2020–24, CPU): MASE ≈ 0,31 (−47 % vs. ingenuo estacional); Chronos-2 ~95 % de cobertura en intervalo de 90 % (sobrecubre); Moirai-2 y Prophet ~70 % (**verificado, abstract**).
- **Qué le falta:** reglas locales, eventos especiales (ver F14), calibración no garantizada; sensible a clima pronosticado ruidoso.
- **Robar:** experto cero-disparo barato con covariables; su sobrecobertura se corrige con conformal (H8).

### F13. TabPFN-TS
- **Fuente:** arXiv 2501.02945 (TabPFN-v2 + featurización temporal, cero-disparo; **verificado por snippet**); comparativas 2604.28149 y 2607.01966: suele quedar detrás de Chronos-2 (**no verificado en texto**).
- **Qué le falta / robar:** mismo rol que Chronos-2 pero más débil en estacionalidad con poco contexto. Coincide con el PLAN (dejarlo fuera salvo tiempo).

### F14. Transformers a través de niveles de red (Hertel et al., KIT, jul-2026)
- **Fuente:** arXiv 2607.15705. **Verificado (abstract).**
- **Resultado:** 10 métodos, 3 datasets (área de control de un TSO, alimentadores BT, consumidores). Transformers bajan el error 6,6–10,7 % frente a métodos establecidos; el Transformer estándar supera a su variante; **Chronos-2 cero-disparo no captura eventos especiales en los datos del TSO**; contexto largo, covariables y **reentrenamiento continuo** importan.
- **Qué le falta:** sin compuerta documentada en el abstract; sin intervalos; sin operador como rival.
- **Robar:** confirma que una red entrenada en el propio sistema es un experto que vale la pena (N-HiTS/Transformer en Nivel 3), y que hay que reentrenarla seguido.

### F15. N-BEATS / N-HiTS / TFT / PatchTST en carga
- **N-BEATS:** Oreshkin et al., Applied Energy 2021 (arXiv 2009.11961): demanda **mensual** de 35 países europeos, mejor que 10 baselines, pérdida pinball-MAPE. **Verificado (snippet/abstract)** — horizonte mensual, poco transferible.
- **TFT:** Giacomazzi, Haag, Hopf: TFT no superó a un LSTM en day-ahead a nivel de toda la red (sí a niveles finos). **No verificado** (snippet).
- **N-HiTS / PatchTST en carga nacional day-ahead:** no encontré evidencia primaria específica en esta búsqueda. **No verificado.**
- **Robar:** N-HiTS como experto "familia distinta" (PLAN ya lo tiene); no esperar que gane solo.

### F16. Prophet / NeuralProphet
- **Fuentes:** arXiv 2402.13752 (comunidades prosumidoras: Prophet RMSE relativo 0,667, peor que modelos específicos de electricidad 0,543); arXiv 2602.10848 (Prophet falla con contexto de 24 h, MASE > 74; cobertura ~70 %); arXiv 2008.12340 (PJM: método multiestacional supera a Prophet). **Parcialmente verificado** (abstracts/snippets).
- **Qué le falta:** sin compuerta ni clima bien tratado, intervalos sobreconfiados.
- **Robar:** nada. **No incluirlo** como rival serio (solo si se quiere mostrar "lo que haría un analista genérico").

### F17. Correctores del pronóstico del operador
- **Möbius, Watermeyer, Grothe, Müsgens 2023** (arXiv 2302.11017): modelo simple sobre la historia del pronóstico ENTSO-E (que el abstract dice "conocidamente sesgado"), actualizado en línea; reducción de MSE de 26 % **no verificada** (no está en el abstract; solo en resumen secundario).
- **Kazmi & Tao (KU Leuven)**: 5 años, 16 TSO europeos, margen de mejora en la mayoría; descomposición sesgo/varianza. **No verificado** (PDF ilegible).
- **Kim, Byun, Lee, Jang, arXiv 2609.29096 (sep-2026):** combinación convexa de pronóstico congelado + corrector estático + corrector en línea, con control de pérdida; en 7 zonas europeas de carga baja el MSE en todas; **correctores individuales suben el MSE hasta +102 % donde el pronóstico publicado es más preciso**; aprender del dato **provisorio** mejora 4/7 zonas, del dato **definitivo** 7/7. **Verificado (abstract).**
- **Robar:** directo para la versión "con el oficial" de H5 y para H7 (datos revisados).

### F18. Herramientas: `opera`, `viking`, `profoc`
- `opera` (R, CRAN 1.2.0, LGPL; BOA, MLpol; https://github.com/Dralliag/opera). Que exista versión Python: **no verificado**.
- `viking` (R, CRAN 1.0.2, 2023-10-06, de Vilmarest; Kalman + Viking + EM para varianzas). **Verificado.**
- `profoc` (R/C++, BOA suavizado, cuantiles/CRPS). **Verificado (enlace en F2).**
- Implicación: el núcleo de referencia está en R. Para la comparación final conviene **llamar R desde Python (rpy2) o reimplementar** (BOA y Kalman son pocas líneas).

---

## 2. Matriz comparativa (✔ sí, ~ parcial, ✘ no, ? no verificado)

| Modelo | Compuerta honesta | Adaptación en línea | Probab. calibrado | Componentes | Reglas locales | Clima pronosticado | Combinación expertos | Días atípicos | Explicable | Cómputo |
|---|---|---|---|---|---|---|---|---|---|---|
| F1 de Vilmarest-Goude | ✔ | ✔ Kalman/Viking | ✘ | ✘ | ✘ | ✔ (+corrección) | ✔ ML-Poly | ~ | ✔ GAM | bajo |
| F2 Ziel sBOA | ✔ | ✔ pesos | ✘ (en esta versión) | ✘ | ✘ | ✔ | ✔ BOA suav. | ✔ ajuste feriados | ✔ | bajo |
| F3 Doumèche Francia | ~ ? | ✔ | ✘ | ✘ | ✘ | ? | ✔ | ~ | ✔ | bajo |
| F4 Tololo GEFCom14 | ✘ temp. observada | ✘ | ✔ quantGAM | ✘ | ✘ | ✘ | ✔ | ✘ | ✔ | bajo |
| F5/F6 GEFCom17 | ✘ | ✘ | ✔ | ~ jerarquía | ✘ | ✘ | ~ | ✘ | ~ | bajo–medio |
| F7 Vanilla+recency | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✘ | ✔ | mínimo |
| F8 BigDEAL LightGBM | ~ | ✘ | ✔ | ✘ | ✘ | ? | ~ jerarq. temporal | ✘ | ~ | bajo |
| F9 Repo Chile | ✘ | ✘ | ✘ | ✘ | ~ feriados | ✘ | ✘ | ✘ | ~ | bajo |
| F10 OpenSTEF | ? | ~ reentreno | ✔ cuantiles | ~ solar/eólico | ✘ | ✔ | ~ meta | ✘ | ~ | bajo |
| F11 EnergyBench (mejores) | ✔✔ | ~ reentreno diario | ? | ✘ | ✘ | ✔ con retardo NWP | ✔ mediana | ✘ | ✘ | medio |
| F12/13 Chronos-2, TabPFN-TS | depende del usuario | ✘ (contexto) | ~ (sobrecubre) | ✘ | ✘ | ✔ pero frágil | ✘ | ✘ falla eventos | ~ SHAP | medio (CPU ok) |
| F14 Transformer KIT | ? | ~ reentreno | ✘ | ✘ | ✘ | ? | ✘ | ✘ | ✘ | alto (GPU) |
| F15 N-HiTS/TFT | ? | ✘ | ~ | ✘ | ✘ | ? | ✘ | ✘ | ~ | alto |
| F16 Prophet | ✘ | ✘ | ✘ sobreconfiado | ✘ | ~ feriados | ✘ | ✘ | ~ | ✔ | bajo |
| F17 Correctores operador | ✔ | ✔ | ✘ | ✘ | ✘ | ~ | ✔ (Kim) | ✘ | ✔ | mínimo |

---

## 3. Huecos que ningún modelo cubre (= oportunidad)

1. **Compuerta honesta + clima archivado + operador real como rival, a la vez.** EnergyBench tiene las dos primeras en Europa; nadie en Chile; nadie con 2+ años de backtest.
2. **Componentes estructurales que cambian:** solar detrás del medidor y **baterías que cargan al mediodía** dentro de la demanda medida. OpenSTEF separa solar/eólico con un splitter fijo; nadie modela baterías ni las aprende de retiros por barra.
3. **Reglas tarifarias como variable** (horas punta 18–22 h en invierno y su calendario anual). Ningún trabajo revisado las incluye.
4. **Caídas industriales persistentes** (minería): ningún modelo tiene un detector con probabilidad de persistencia.
5. **Intervalos calibrados bajo cambio estructural**: los ganadores adaptativos (F1–F3) son puntuales; los probabilísticos (F4–F6) son estáticos y con clima perfecto. Nadie combina Kalman + conformal adaptativo.
6. **Feriados raros con poca historia** (Fiestas Patrias, interferiados, elecciones): Chronos falla en eventos especiales; solo Ziel hace un ajuste explícito, y no es jerárquico.
7. **Datos reales provisorios que se revisan**: solo Kim et al. lo tratan (y sin componente de carga nacional sudamericana).
8. **Peak**: solo BigDEAL evalúa hora y magnitud del máximo; ninguno lo junta con day-ahead 16–40 h.

---

## 4. Cómo debería verse "el mejor modelo" (piezas robadas)

1. **Insumos con compuerta tipo EnergyBench:** foto a las 08:00 D−1; corridas NWP admitidas según su retardo de publicación; carga real "provisoria" con su fecha de descarga.
2. **Corrección del clima pronosticado** (MOS simple: regresión del error pasado de la temperatura pronosticada por zona) — de F1 (3,00 → 1,69 °C de MAE allí).
3. **Serie limpia de feriados** (F2) para entrenar los expertos base; efecto feriado modelado aparte y de forma jerárquica (H9).
4. **Expertos:** (a) GAM por hora + Kalman dinámico/Viking (F1, F3); (b) lasso por horizonte con ventanas corta y larga (F2); (c) LightGBM con 2+ años, ponderación por recencia y reentreno diario (F11); (d) Chronos-2 con covariables (F12); (e) similar-day; (f) modelos por componente (H3); (g) el oficial y su corrector (solo versión "con oficial").
5. **Corrección intradía de residuos** con la madrugada de D−1 (F1: −57 % en un experto).
6. **Agregación:** BOA suavizado entre horas (F2/`profoc`) con la **mediana de expertos** como rival y piso (F11); en la versión con oficial, combinación convexa con control de pérdida (F17-Kim) para no empeorar donde el oficial es bueno.
7. **Cuantiles:** quantGAM en dos pasos (F4) o QR sobre residuos + **conformal adaptativo** (H8); métricas de peak (F8) y reconciliación horario↔diario (jerarquías temporales).
8. **Capas chilenas propias:** horas punta (H6), baterías/BTM (H3), detector de caídas (H10).

---

## 5. Protocolo de la COMPARACIÓN FINAL

**Reglas comunes:** mismo período intocable (2025–2026), misma compuerta (08:00 D−1, horizonte 16–40 h), mismo archivo de pronósticos meteorológicos (Single Runs/Previous Runs de Open-Meteo), mismo tratamiento de eventos excluidos (apagón 25-feb-2025, etc.), misma serie objetivo y convención horaria, actualización walk-forward diaria; cada rival con su propia validación en 2023–2024 y congelado antes de mirar 2025. Reportar MAE, MAPE, RMSE, pinball/CRPS y cobertura 80/90 % si aplica, error en la hora y magnitud del peak, por hora × mes × tipo de día, y prueba Diebold-Mariano (o MCS) contra el oficial y contra el mejor rival. Cada número en dos versiones: clima perfecto vs. clima pronosticado (H2).

**Rivales, por costo:**

| Tier | Rival | Pieza que representa | Costo | Factible |
|---|---|---|---|---|
| A | Ingenuo semanal y promedio 4 semanas | piso | mínimo | sí |
| A | Pronóstico oficial del Coordinador | operador | descarga | sí |
| A | Vanilla Hong + recency (F7) | baseline clásico | horas | sí |
| A | Réplica F9 (LightGBM mínimo) con y sin compuerta | repo público chileno | horas | sí — mostrar la inflación del MAPE |
| A | Mediana de expertos (F11) | combinación ingenua | minutos | sí |
| A | Corrector del oficial (estilo Möbius) y combinación con piso (Kim) | "ganarle al operador" barato | horas | sí |
| B | Réplica de Vilmarest-Goude: GAM + Kalman dynamic + corrección intradía + ML-Poly (código R en GitLab, `viking`, `opera`) | estado del arte adaptativo | 2–4 días | sí (rpy2 o reimplementación) |
| B | Réplica Ziel: lasso por horizonte + GAM + STL-ETS + sBOA (`profoc`) | estado del arte combinación | 2–3 días | sí |
| B | Chronos-2 cero-disparo con covariables | fundacional | 1 día, CPU | sí |
| B | OpenSTEF 4.0 pipeline por defecto (LightGBM/XGB cuantílico) | producción open source | 1–2 días | probable (verificar compuerta de rezagos) |
| C | N-HiTS (`neuralforecast`) | red profunda | GPU Kaggle | opcional |
| C | Transformer estándar (F14) / TFT | red profunda | GPU | opcional, solo si sobra tiempo |
| ✘ | Prophet | — | — | excluir (evidencia F16) |

Criterio de éxito: el modelo propio independiente debe superar al **mejor de los rivales A+B**, no solo al oficial; y la versión "con oficial" debe no empeorar al oficial en ninguna hora (piso de Kim).

---

## 6. Qué cambia en el plan

1. **B.2, fila IEEE DataPort:** agregar cifras verificadas: GAM offline 22,7 MW → GAM+Kalman 12,4 MW; agregación 10,9 MW; envío 10,84 MW; evaluación de solo 30 días y top-3 no significativamente distintos. Corregir cualquier mención a "GW".
2. **B.2, fila Francia (nueva):** Doumèche et al. 2023: en la crisis 2022–23, GAM 3,5 % → Kalman dinámico 1,9 % → agregación 1,8 % MAPE. Es la mejor evidencia de que H4 funciona en un cambio estructural.
3. **B.2, fila ENTSO-E:** **verificado** que "el operador solo fue fuerte en Francia" (EnergyBench, arXiv 2611.07784). Agregar: la mejor entrada de carga es una mediana de modelos con covariables, y los correctores simples pueden empeorar al operador hasta +102 % MSE donde este es bueno (Kim et al. 2026).
4. **B.2, fila BigDEAL:** "la fuente de clima resultó clave" queda **no verificado**; reemplazar por lo verificado (Amperon/KIT-IAI; jerarquías temporales; métricas de peak).
5. **H2 (clima):** agregar una etapa de **corrección del pronóstico meteorológico** (MOS por zona) y la regla de admisión de corridas NWP según su retardo de publicación (protocolo EnergyBench).
6. **H5 (agregación):** usar BOA **suavizado entre horas** (`profoc`), incluir ventanas corta y larga del mismo modelo como expertos distintos, y la **mediana** como rival/piso. En la versión "con oficial", usar combinación convexa con control de pérdida en vez de un corrector solo.
7. **H7 (nowcast):** subir prioridad: la corrección intradía de residuos fue una de las piezas de mayor impacto del ganador. Aprender de datos definitivos, no provisorios, cuando sea posible (Kim et al.).
8. **H9 (feriados):** agregar el **ajuste/limpieza de feriados** de Ziel como preprocesamiento antes de entrenar los expertos base.
9. **B.7, Nivel 2:** agregar un **lasso por horizonte** (fue el mejor individual de Ziel) y LightGBM con ≥2 años y ponderación por recencia (vida media) con reentreno diario.
10. **B.7, Nivel 3:** mantener Chronos-2, pero no esperar que resuelva feriados (falla en eventos especiales, F14) y corregir su cobertura con conformal. Prophet queda excluido.
11. **B.8 / comparación final:** adoptar el protocolo de la sección 5, con réplicas de de Vilmarest-Goude y de Ziel como rivales obligatorios (tier B), además del oficial y el repo chileno con y sin compuerta.
12. **Herramientas:** la referencia (`viking`, `opera`, `profoc`) está en R; decidir pronto entre rpy2 y reimplementación en Python (la existencia de un port de `opera` en Python no está verificada).
