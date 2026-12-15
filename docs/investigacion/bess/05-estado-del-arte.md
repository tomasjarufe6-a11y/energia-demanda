# 05 — Estado del arte: arbitraje con baterías bajo incertidumbre de precios (2018–2026)

Proyecto C — Optimizador de baterías (SEN, Chile). Investigación hecha el 2026-12-15 por el subagente `investigador`.

**Estados:** **verificado** = leí la fuente (abstract, README o texto) y el número aparece ahí. **No verificado** = solo lo vi en el resumen de un buscador, o la fuente no muestra el número. **Contradice el plan** = choca con una decisión actual del Proyecto C.
Todas las fuentes se consultaron el 2026-12-15.

---

## 1. Qué existe hoy (la vara)

### 1.1 Qué % del techo de información perfecta se captura

| Estudio | Mercado / periodo | Estrategia | % del techo | Estado |
|---|---|---|---|---|
| Sioshansi, Denholm, Jenkin, Weiss (2009), *Energy Economics* 31:269-277 — [PDF](https://www.cmu.edu/ceic/people/rsioshan/docs/pjm_arbitrage.pdf) | PJM 2002–2007, dispositivo de 12 h | "Backcast": se optimiza con los precios de las 2 semanas anteriores y se liquida con los reales | "about 85% or more" cada año (Fig. 6: entre ~84 % y ~90 %) | **verificado** (sección 3, p. 6–7) |
| Fiori Maccioni et al. (2025), *Energies* 18(13):3309 — [MDPI](https://www.mdpi.com/1996-1073/18/13/3309) | Italia, zona Cerdeña, MGP 2020–2024, 4 MWh / 1 MW, sin pérdidas | SSA 98 %; media móvil de 30 días 90,5 %; ARIMA/SARIMA ~89–90 %; RF global 86,9 %; RF horario 74,7 % | 75–98 % | **verificado**. Ojo: sin pérdidas ni costo de desgaste y con una batería de 4 h; eso infla el %. |
| pedroborges-melo/nem-battery-arbitrage (repo, 2024) — [GitHub](https://github.com/pedroborges-melo/nem-battery-arbitrage) | NEM, Australia del Sur 2024, 100 MW / 200 MWh, RTE 85 %, desgaste 10 AUD/MWh | LightGBM 47 %; mediana de 7 días 44 %; misma hora de la semana anterior 33 %; ayer 29 %. Con 4 h: 56–57 %. En QLD, LightGBM 83 % | 28–83 % | **verificado** (README; es un repo, no un paper revisado por pares) |
| Zheng, Jaworski, Xu (2022), *IEEE TPWRS*, DOI 10.1109/TPWRS.2022.3154353 — [arXiv 2108.06000](https://arxiv.org/abs/2108.06000) | NYISO en tiempo real, 4 zonas | Programación dinámica estocástica analítica (precio markoviano, valor futuro lineal por tramos) | 50–90 % | **no verificado** (resumen del buscador; no abrí el abstract) |
| Zheng, Liu, Xu, Shi (2022) — [arXiv 2211.07797](https://arxiv.org/abs/2211.07797) | Nueva York | Red neuronal que predice el valor de oportunidad por SoC, más un control basado en modelo | "65% to 90%" | **verificado** (abstract) |
| Modo Energy, ERCOT 2025 — [nota](https://modoenergy.com/research/ercot-capture-rates-benchmarking-optimizer-performance-jupiter-power-hunt-energy-network-smt) | ERCOT, flota real, varios optimizadores comerciales | "Capture rate" = ingreso neto / spread TBx (techo por nodo) | de 38 % (enero) a 85 % (mayo) de 2025 | **no verificado** (resumen del buscador; está tras un muro de pago). Incluye servicios complementarios, así que no es arbitraje puro. |
| Griffith Univ., arbitraje sensible al riesgo con pre-despacho AEMO — [repo](https://research-repository.griffith.edu.au/server/api/core/bitstreams/972f9d26-e69a-412e-836b-5386814e15ed/content) | NEM | Estrategia híbrida con ajuste por cuantiles | ~60–61 % | **no verificado** (403 al abrir) |
| Repos de portafolio: DE-LU con LightGBM por cuantiles y MILP ([HRafiq](https://github.com/HRafiq/energy-price-forecasting-trading)); ERCOT ([aymanazeem](https://github.com/aymanazeem/Ercot-Battery-Arbitrage)); NZ ([Dev-Tiwari06](https://github.com/Dev-Tiwari06/nz-battery-arbitrage)) | DE / ERCOT / NZ | Pronóstico + LP o MILP | DE 90,1 % (con precios de ayer 77,6 %); ERCOT 92 % en el día mediano; NZ 31 % (base de "día típico" 29,5 %) | **no verificado** (resumen del buscador; son repos personales) |

**Lectura de la vara (síntesis propia):**
- En mercados con forma diaria estable y spreads moderados (PJM histórico, Italia, Alemania en el day-ahead), un pronóstico ingenuo ya captura **~75–90 %** y uno bueno **~90–98 %**.
- En mercados con picos raros y extremos (Australia del Sur, NZ, ERCOT en tiempo real), el techo lo dominan pocos eventos imposibles de prever, y la captura cae a **~30–60 %**.
- El % depende mucho de cuatro cosas: (a) la **duración** de la batería (más horas, más captura; NEM 1 h 37 % contra 4 h 56 %); (b) si se incluyen pérdidas y costo de desgaste; (c) si el denominador es el beneficio total o el beneficio sobre una base; (d) si el techo es diario (24 h) o de horizonte largo.
- Para el SEN, la forma diaria es "pato" solar y muy repetitiva (CMg ~0 de día en el norte, alto de noche). Es de esperar que se parezca más al primer grupo, **salvo** en días con desacoples, con CMg cero nocturno o con fallas. Esto es una inferencia, todavía **sin dato chileno publicado**.

### 1.2 Métodos (de menor a mayor sofisticación)

1. **Predict-then-optimize (PTO)** con un pronóstico puntual entrenado por MAE/MSE y un LP determinista. Es el estándar de la industria y de casi todos los repos. Defendible, pero ya no es "lo moderno".
2. **Horizonte rodante / MPC con valor terminal.** El almacenamiento es un problema de horizonte infinito, y truncarlo a 24 h exige fijar el SoC final o darle un valor.
   - [arXiv 2511.12029](https://arxiv.org/abs/2511.12029) (Ofoe, Wang, Wu, 2025): en Nord Pool DK1 hicieron falta **60 h** de horizonte para reproducir exactamente la secuencia global. **Verificado** (abstract).
   - [arXiv 2405.14719](https://arxiv.org/pdf/2405.14719): "SoC final = inicial" es solo una aproximación, y la alternativa es valorar la energía remanente. **No verificado** (resumen del buscador).
3. **Programación estocástica con escenarios / SDDP.**
   - Krishnamurthy, Uckun, Zhou, Thimmapuram, Botterud, *IEEE TPWRS* (arbitraje DA + RT con escenarios) — [OSTI](https://www.osti.gov/biblio/1358239). **No verificado** en año y números.
   - Tesis UChile 2024, SDDP con representación markoviana: según su resumen supera en ≥15 % al modelo multietapa independiente en arbitraje puro ([repositorio UChile](https://repositorio.uchile.cl/)). **No verificado** (resumen del buscador; no localicé el handle exacto).
4. **Programación dinámica con función de valor del SoC.** Zheng & Xu (arriba) y su variante aprendida (2211.07797, 65–90 %). Es elegante y rápida (<1 s/día según el resumen), pero está pensada para tiempo real. En un mercado horario day-ahead aporta sobre todo la idea del **valor terminal del SoC**.
5. **Decision-focused learning (DFL) / Smart Predict-then-Optimize (SPO+).** El pronóstico se entrena con la pérdida de la decisión (regret), no con el MSE.
   - Base teórica: Elmachtoub & Grigas, "Smart 'Predict, then Optimize'", *Management Science* (2022). **No verificado en esta sesión** (lo cito de memoria; confirmar el DOI antes de usarlo).
   - Sang et al., [arXiv 2305.00362](https://arxiv.org/abs/2305.00362): pérdida híbrida (error de predicción + error de decisión) para arbitraje. **No verificado** (resumen del buscador).
   - Smets, Delarue, Toubeau, Dolanyi, Bruninx, EEM 2025 — [TU Delft](https://repository.tudelft.nl/record/uuid:f2019705-86c1-4954-a039-7884feac3021): SPO+ extendido a redes neuronales, con entrenamiento por punto interior contra el sobreajuste. Dicen superar a los benchmarks tradicionales y a los DFL "in terms of obtained ESS profits", sin números en el abstract. **Verificado** (abstract).
   - Yi et al., [arXiv 2505.01551](https://arxiv.org/abs/2505.01551), "predict-then-bid": el arbitraje depende de identificar **picos y valles**. **No verificado** (resumen del buscador).
   - Riesgos conocidos: sobreajuste, costo de entrenar (hay que diferenciar el LP; existen librerías como `cvxpylayers` o PyEPO) y ganancias que dependen del mercado.
6. **Aprendizaje por refuerzo (RL).** La evidencia honesta es **mixta**:
   - El benchmark de Leiden (Schonenberg, Plaat, Moerland et al., [PDF](https://liacs.leidenuniv.nl/~plaata1/papers/IEEE_benchmarking_deep_RL_battery_dispatch.pdf)) usa un MILP con información perfecta como techo, y su mejor RL (MDQL) queda por debajo de él. **No verificado** en números (no pude extraer el texto).
   - El Hajj Chehade et al. 2024, [arXiv 2407.15313](https://arxiv.org/abs/2407.15313): PPO frente a MPC con LP. El RL es robusto pero "more time-consuming" de entrenar, y los autores señalan la falta de benchmarks. **Verificado** (abstract, cualitativo).
   - No encontré ningún paper que muestre que un RL **supere a un LP con buen pronóstico** en arbitraje day-ahead puro con un protocolo limpio (mismo pronóstico, misma liquidación, fuera de muestra). Las victorias del RL aparecen cuando el LP ignora la degradación no lineal o usa un MPC débil. **Conclusión propia:** para un mercado horario day-ahead, el RL no se justifica como estrategia principal. A lo más, como comparación negativa.
7. **Modelos fundacionales de series (Chronos, TimesFM, Moirai, TabPFN).**
   - Hornek et al. 2025, [arXiv 2506.08113](https://arxiv.org/abs/2506.08113) (DE, FR, NL, AT, BE; 2024): "Chronos-Bolt and Time-MoE … performing on par with traditional models", y **ningún TSFM supera estadísticamente al MSTL**. **Verificado** (abstract).
   - Lipiecki & Weron 2026, [arXiv 2609.00089](https://arxiv.org/abs/2609.00089) (DE, PL, ES; 2021–2025; incluye arbitraje con BESS): solo TabPFN supera a los benchmarks en métricas estadísticas. En lo económico, el DNN es más rentable con baja tolerancia al riesgo, y concluyen que "foundation models cannot universally replace market-specific models". **Verificado** (abstract).
   - Implicación: Chronos o TimesFM en zero-shot son una **base barata y moderna**, no una ventaja asegurada.

### 1.3 Detalles de modelado que suelen fallar

- **SoC al final del día.**
  - Con "SoC libre", el LP vacía la batería en la última hora (efecto de fin de horizonte) e infla tanto el techo como la estrategia.
  - Con "SoC final = inicial", el error es conservador; es lo que usa el repo NEM (s₄₈ = s₀, **verificado**).
  - La opción más defendible es un **horizonte de 48 h (D + D+1) donde se ejecutan solo las primeras 24 h**, o un valor terminal (por ejemplo, el SoC final valorado a la mediana del CMg nocturno esperado × η).
  - El techo y la estrategia **deben usar la misma regla**. Si no, el % capturado no es comparable.
- **Carga y descarga simultáneas.** En un LP sin binarias, cargar y descargar a la vez solo "conviene" si disipar energía da plata, es decir, con precios negativos o con energía que hay que botar. Prat, Lusby, Pinson 2025 ([arXiv 2508.12999](https://arxiv.org/abs/2508.12999)) dan condiciones a priori, ligadas a la duración de carga, para que el LP sea exacto incluso con precios negativos. **Verificado** (abstract).
  - En el SEN los CMg son ≥ 0, así que con η < 1 y costo de desgaste > 0 el LP no lo hace. No hace falta binaria; basta **verificar ex post** que min(c_t, d_t) = 0 en todas las horas y reportarlo.
  - energy-py-linear ofrece la binaria apagada por defecto porque "slows optimization". **Verificado** vía [ecosyste.ms / PyPI](https://pypi.org/project/energypylinear/).
- **Desgaste.**
  - Lo mínimo es un costo lineal por MWh descargado (USD/MWh de throughput).
  - Lo correcto en la literatura es el costo de ciclo **lineal por tramos según la profundidad de descarga**: Xu, Zhao, Zheng, Litvinov, Kirschen, *IEEE TPWRS* 33(2):2248–2259, [arXiv 1707.04567](https://arxiv.org/abs/1707.04567). **No verificado** en el detalle de los tramos.
  - Para un proyecto horario de 1 ciclo/día, el lineal más un análisis de sensibilidad (0, 5, 10, 20 USD/MWh) es suficiente y honesto.
- **Horizonte de 24 vs 48 h.** No encontré ninguna comparación directa publicada de 24 contra 48 h. El caso DK1 pidió 60 h para la exactitud ([2511.12029](https://arxiv.org/abs/2511.12029)), y [arXiv 2002.01524](https://arxiv.org/abs/2002.01524) reporta que el look-ahead necesario depende de la eficiencia y del ratio potencia/energía (~9–15,5 h en sus casos; **no verificado**). En el SEN, con ciclo diario solar, 48 h con ejecución de 24 h debería bastar. **Hipótesis a medir, no dato.**

### 1.4 Pronóstico de precios day-ahead: benchmark y métricas

- **Benchmark estándar:** Lago, Marcjasz, De Schutter, Weron (2021), *Applied Energy* 293:116983, [arXiv 2008.08004](https://arxiv.org/abs/2008.08004), con la librería **epftoolbox** ([GitHub](https://github.com/jeslago/epftoolbox)). Incluye dos modelos de referencia (**LEAR**, un autorregresivo con LASSO, y un **DNN**), 5 mercados (NP, PJM, EPEX-FR, BE, DE) de ~6 años cada uno, las métricas MAE, sMAPE y MASE, y los tests Diebold-Mariano y Giacomini-White. **Verificado** (README). Ojo: el README menciona AGPL-3.0 y la barra lateral Apache-2.0; las dependencias de TensorFlow piden Python 3.9–3.11.
- **rMAE** (MAE relativo a un naive estacional) aparece en la literatura de Lago/Weron como métrica preferida, pero **no figura en el README** del toolbox (**no verificado** ahí). Se implementa en 3 líneas.
- **Para arbitraje importa el orden, no el nivel:**
  - Maciejowska, Lipiecki, Uniejewski, *Energy Conversion and Management* 356:121408 (2026), [arXiv 2511.13616](https://arxiv.org/abs/2511.13616): "traditional accuracy metrics are only weakly correlated with BESS income". Las medidas de dispersión intradía, de asociación (correlación pronóstico–real) y de acierto en los extremos diarios capturan mejor el valor económico. **Verificado** (abstract).
  - Repo NEM: el acuerdo de **forma** (correlación de rango intradía) con el ranking de ingresos es 0,51, contra 0,33 del MAE (diferencia 0,19, IC 95 % 0,13–0,24). **Verificado** (README).
  - Métricas recomendadas: Spearman/Kendall intradía, acierto de la hora mínima y de la máxima (±1 h), top-k overlap (k = horas de la batería), y el **regret** en USD (beneficio del techo − beneficio realizado), que es la métrica final.

### 1.5 Chile

- **Capacidad y canibalización.** Energía Estratégica, 12-nov-2026, con la keynote de Aurora Energy Research ([nota](https://www.energiaestrategica.com/es/notes/el-exito-de-las-baterias-amenaza-su-propio-negocio-chile-suma-3-7-gw-y-las-horas-con-precios-cero-podrian-triplicarse)): 3,7 GW de BESS a octubre de 2026 (contra ~200 MW a inicios de 2024), ≈ 1/3 de la demanda punta.
  - Las horas nocturnas con CMg cero "podrían triplicarse" en algunas regiones.
  - En Crucero, el 14–15 de octubre, el CMg nocturno estuvo mayormente en 0–3 USD/MWh.
  - Las baterías comprimen el spread: bajan el precio nocturno y suben un poco el diurno.
  - Hoy la energía almacenada se valora al costo promedio de carga, que puede ser cero.
  - **Verificado** (es prensa basada en un consultor, no un paper).
- **Despacho de baterías.** Energía Estratégica, 16-nov-2026, estudio "Vinken Ex Post" presentado por M. Negrete-Pincetic (PUC) ([nota](https://www.energiaestrategica.com/es/notes/chile-registra-brecha-de-38-usd-mwh-en-el-despacho-electrico-y-pone-en-evidencia-las-limitaciones-para-operar-baterias)): el 13-oct-2026, de 19 a 23 h, el CMg real promedió 3 USD/MWh contra 41 USD/MWh en una simulación optimizada (brecha de 38).
  - Las baterías siguen un programa fijo y entran al CMg como "demanda negativa", sin su costo de oportunidad.
  - El **DS 32 (17-jun-2026)** obliga al Coordinador a calcular y usar el costo de oportunidad del almacenamiento.
  - **Verificado.**
  - **Contradice el plan (parcialmente):** el plan supone que la batería es tomadora de precio y que el CMg real es el precio de liquidación. En 2026 las baterías ya *forman* el CMg nocturno, el techo calculado con el CMg histórico sobrestima lo capturable por una batería adicional, y el CMg nocturno de 2026 puede ser ~0 en días hídricos. La batería del proyecto debe presentarse como **pequeña y marginal**, y el periodo de prueba debe declararse explícitamente.
- **Desacople por zonas.** Presentación FEN-UChile, 2025 ([PDF](https://fen.uchile.cl/wp-content/uploads/2025/06/com_Rodriguez_panel-1_compressed.pdf)): en el norte, en hora solar, el CMg va de 0 a 20 USD/MWh; en el centro, de 20 a 40; en el sur, sobre 100. **No verificado** (resumen del buscador). Implicación: **la barra importa** (Crucero o Kimal contra Quillota contra el sur).
- **Tesis:**
  - Aguad Abarca (2025, UChile, guía F. Tobar): BESS en clientes libres con arbitraje de CMg y gestión de punta; la zona norte es la más favorable (VAN 176,2 MM CLP, TIR > 15 %) ([repositorio](https://repositorio.uchile.cl/handle/2250/205128)). **Verificado.**
  - UChile 2024, SDDP markoviano (≥ 15 % sobre el modelo independiente). **No verificado.**
  - USM 2024, arbitraje en el norte con proyección a 2026 ([PDF](https://repositorio.usm.cl/bitstreams/1d44fdf3-e655-43f1-aa30-c221da7cb23b/download)). **No verificado.**
  - UChile 2018, BESS en parques ERNC ([handle 152522](https://repositorio.uchile.cl/handle/2250/152522)). **No verificado.**
- **Vacío:** no encontré **ningún estudio publicado con el "% del techo capturado con pronóstico" para el SEN**, ni un conteo oficial de horas con CMg = 0 por barra en 2025–2026. Eso es justamente la **contribución diferencial** del Proyecto C, y el conteo de horas cero puede calcularse con los datos del Coordinador.

### 1.6 Repos abiertos (Python)

| Repo | Qué hace | Calidad | Estado |
|---|---|---|---|
| [ADGEfficiency/energy-py-linear](https://github.com/ADGEfficiency/energy-py-linear) | MILP de baterías, CHP, VE y renovables; binaria opcional | El más maduro como librería: PyPI v1.4.x, GPL-3.0, ~98★, último push feb-2026 | **no verificado** en el detalle (vía ecosyste.ms) |
| [jeslago/epftoolbox](https://github.com/jeslago/epftoolbox) | Benchmark de pronóstico (LEAR, DNN) | Estándar académico; poco mantenido (TF con Python ≤ 3.11; docs incompletas) | **verificado** |
| [pedroborges-melo/nem-battery-arbitrage](https://github.com/pedroborges-melo/nem-battery-arbitrage) | MILP + 5 pronósticos + métricas de forma contra MAE, por duración y región | Mejor ejemplo de **diseño experimental** para un portafolio; lo más parecido al Proyecto C | **verificado** |
| [HRafiq/energy-price-forecasting-trading](https://github.com/HRafiq/energy-price-forecasting-trading), [Nkster1/energy-trading-playground](https://github.com/Nkster1/energy-trading-playground), [aymanazeem/Ercot-Battery-Arbitrage](https://github.com/aymanazeem/Ercot-Battery-Arbitrage) | Pronóstico + MILP + backtest walk-forward | Repos personales; sirven como referencia de lo que ya hacen otros portafolios (la vara de la competencia) | **no verificado** |

---

## 2. Qué cambia en el plan

1. **Techo y estrategia con la misma física.** Ambos usan 48 h con ejecución de 24 h (o la misma regla de SoC final), las mismas pérdidas y el mismo desgaste. Hay que reportar también el techo "24 h con SoC final = inicial" como sensibilidad.
2. **No usar binaria.** Se verifica ex post que no haya carga y descarga simultáneas (CMg ≥ 0, η < 1, desgaste > 0) y se documenta citando Prat et al. 2025.
3. **El desgaste es un parámetro de sensibilidad** (0 / 5 / 10 / 20 USD/MWh), no un número fijo. El costo por tramos según profundidad (Xu et al.) se menciona como trabajo futuro.
4. **Añadir dos bases** a la regla solar: "precios de ayer" y "misma hora de la semana anterior". Sin ellas, el % de "mi estrategia" no tiene contexto.
5. **Pronóstico por escalones:** naive estacional → LEAR (vía epftoolbox o reimplementado) → LightGBM con la demanda del modelo propio → Chronos-Bolt en zero-shot. Se reportan **MAE, rMAE y métricas de orden** (Spearman intradía, acierto de la hora mínima y máxima) junto al % del techo.
6. **Estrategia moderna y defendible (el "plus"):** **decision-focused fine-tuning**. El mismo LightGBM o la misma red se ajusta con una pérdida híbrida MSE + regret (estilo SPO+ o Sang et al.), usando un LP diferenciable o una pérdida sustituta. Un revisor respeta esto más que un RL. El RL queda fuera o, como mucho, como un párrafo de "por qué no".
7. **Contexto chileno explícito:** batería tomadora de precio y marginal; barra elegida (norte contra centro) justificada; periodo dividido en pre y post masificación de BESS (2024 contra 2025–2026) para mostrar la **canibalización del spread**. El DS 32 y el cambio de valorización van como amenaza a la validez.

### Hipótesis propuestas

- **H1 (techo):** el beneficio con información perfecta en una barra del norte (por ejemplo, Crucero o Kimal) cae entre 2024 y 2026 por la compresión del spread nocturno. *Medible con el CMg histórico.*
- **H2 (base):** la regla "cargar con sol, descargar de noche" ya captura una fracción alta del techo en el SEN (por la forma solar repetitiva), más alta que en el NEM. *Umbral creíble: ≥ 60 %; sin dato chileno previo.*
- **H3 (pronóstico simple):** "misma hora y tipo de día de semanas anteriores" supera a la regla solar en ≥ 3–5 puntos de % del techo. *Creíble por Sioshansi (~85 % con backcast de 2 semanas en PJM).*
- **H4 (modelo con demanda):** el pronóstico con demanda y ML mejora el % del techo sobre H3 y mejora más las métricas de orden que el MAE. *Umbral creíble: +2 a +8 puntos; en mercados estables la mejora marginal sobre un buen naive es chica (Italia: 90,5 % → 98 %).*
- **H5 (orden > nivel):** la correlación de rango intradía explica mejor el beneficio diario que el MAE (replicar el 0,51 contra 0,33 del NEM y lo de Maciejowska et al.).
- **H6 (DFL):** el ajuste con pérdida de decisión reduce el regret frente al mismo modelo entrenado con MSE, aunque empeore el MAE. *Umbral creíble: reducción del regret ≥ 10 % relativo; si no se logra, se reporta como resultado negativo.*
- **H7 (horizonte y SoC):** 48 h con ejecución de 24 h captura más que 24 h con SoC final = inicial. *Umbral: ≥ 1–3 puntos; incierto.*
- **H8 (canibalización):** el % del techo capturado por pronóstico **baja** en días con CMg nocturno ≈ 0, cuando el spread es chico y el ruido relativo grande.

### Umbrales de éxito creíbles (para escribir en el README)

| Estrategia | Umbral SEN (propuesta) | Respaldo |
|---|---|---|
| Regla solar | reportar, sin umbral (es la base) | — |
| Naive estacional | ≥ 70 % del techo | Sioshansi ~85 % (PJM), media móvil 90,5 % (Italia); NEM 33 % como caso pesimista |
| "Mi estrategia" (con demanda) | ≥ 80 % del techo **y** ≥ naive + 3 pts | Italia 87–98 %, DE 90 % (repo), NY 65–90 % |
| DFL | regret ≤ 0,9 × regret del modelo MSE | Smets et al. 2025 (cualitativo), Sang et al. 2023 |

Estos umbrales son **propuestas propias**, no números de la literatura para Chile. Si el CMg nocturno de 2026 es ≈ 0 muchos días, el techo cae y el % puede ser volátil: conviene reportar también el **regret absoluto en USD/MW-día**.

### Pendientes de verificación

Faltan: el DOI de Elmachtoub & Grigas; los números de Krishnamurthy et al.; el resultado de Lipiecki & Weron 2026 en % del techo (está en el texto completo); los números del benchmark RL de Leiden; el handle de la tesis SDDP de UChile; y el conteo de horas con CMg = 0 por barra (calcularlo con los datos del Coordinador).
