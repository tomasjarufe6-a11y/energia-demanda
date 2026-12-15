# 03 · Parámetros realistas de una batería LFP a escala de red

Proyecto C, optimizador de baterías. Investigación al 2026-12-15.

**Cómo leer las marcas**
- **verificado**: el número lo leí en la fuente primaria o en la nota original que se cita.
- **no verificado**: el número viene de un extracto del buscador o de una fuente secundaria que no pude abrir entera, o de un cálculo propio.
- **contradice el plan**: el número choca con algún supuesto del plan.

Los cálculos propios se marcan *(cálculo propio)* y siempre llevan sus entradas a la vista.

---

## Fuentes principales

| Id | Fuente | Fecha | URL |
|---|---|---|---|
| EMB | Ember, *How cheap is battery storage?* (Rangelova y Jones) | 2025-12-11 | https://ember-energy.org/app/uploads/2025/12/How-cheap-is-battery-storage.pdf |
| ATB24 | NREL (hoy NLR) Annual Technology Baseline 2024, *Utility-Scale Battery Storage* | 2024 | https://atb.nlr.gov/electricity/2024/utility-scale_battery_storage |
| ATB25 | NREL/NLR ATB 2025, mismo capítulo | 2025 | https://atb.nlr.gov/electricity/2025/utility-scale_battery_storage |
| BNEF26 | BloombergNEF, *Energy storage costs 2026* (encuesta de sistemas llave en mano) | 2026-12-09 | https://about.bnef.com/insights/commodities/energy-storage-costs-2026/ |
| CNE-EE | Energía Estratégica, «BESS desde 722 US$/kW…» (cifras atribuidas a la CNE) | 2026-06-09 | https://www.energiaestrategica.com/es/notes/bess-desde-722-us-kw-cuanto-cuesta-hoy-instalar-almacenamiento-en-baterias-en-chile |
| EE-10GW | Energía Estratégica, «Chile va por 10 GW BESS…» | 2026-08-03 | https://www.energiaestrategica.com/es/notes/chile-va-por-10-gw-bess-y-el-sector-propone-nuevas-reglas-para-despacharlos-el-20-de-la-demanda-se-gestionara-con-storage |
| ACERA-DS62 | Ministerio de Energía, consolidado de observaciones a la modificación del Reglamento de Transferencias de Potencia (DS 62) | ~2023 | https://energia.gob.cl/sites/default/files/documentos/consolidado_observaciones_ds_62_2023.pdf |
| XU21 | B. Xu, *Dynamic Valuation of Battery Lifetime*, arXiv:2011.08425v2 | 2021-07-27 | https://arxiv.org/pdf/2011.08425v2 |
| XU17 | B. Xu, J. Zhao, T. Zheng, E. Litvinov, D. Kirschen, *Factoring the Cycle Aging Cost of Batteries Participating in Electricity Markets*, arXiv:1707.04567 | 2017 | https://arxiv.org/abs/1707.04567 |
| LAZ26 | ESS News sobre el Lazard LCOE+ 2026 | 2026-07-13 | https://www.ess-news.com/2026/07/13/battery-storage-costs-up-27-since-2020-says-lazard/ |

Accesos fallidos: atb.nrel.gov y docs.nrel.gov no resolvieron por DNS (el laboratorio pasó a nlr.gov). research-hub.nlr.gov, energy-storage.news y el informe NREL *Cost Projections for Utility-Scale Battery Storage: 2025 Update* (TP-6A40-93281) respondieron 403 o no cargaron. La página LFP de PNNL tampoco dio cifras porque sus tablas son interactivas.

---

## 1. Eficiencia de ida y vuelta (RTE)

| Afirmación | Valor | Fuente | Estado |
|---|---|---|---|
| RTE de referencia de NREL (2024 y 2025) | **85 %** | ATB24 y ATB25: «assumes a round-trip efficiency of 85%» | verificado |
| RTE AC-AC de sistemas nuevos de proveedores líderes (2025) | **90 %**, «at the upper end of performance» | EMB p. 11 (§2.1.3) | verificado |
| Caso bajo del LCOS de Lazard | 92 % | EMB p. 11, citando a Lazard | no verificado (fuente secundaria) |
| Generaciones anteriores | 80–85 % | EMB p. 11 | verificado |
| El consumo auxiliar (HVAC, control, PCS en espera) resta varios puntos de RTE. En pruebas de PNNL, excluir el auxiliar en reposo sube la RTE 3–5 pp, y excluirlo en todo el ensayo la sube 6–16 pp | — | PNNL-28379 y otras pruebas PNNL (https://www.pnnl.gov/main/publications/external/technical_reports/PNNL-28379.pdf) | no verificado (solo extracto del buscador) |
| A un ciclo diario, el auxiliar de un contenedor de 5 MWh es ≈4,8 % del throughput y es casi fijo, así que pesa más cuando se cicla poco | ≈4,8 % | batterydesign.net (https://www.batterydesign.net/system/battery-energy-storage-systems/bess-enclosures-thermal-management-and-humidity-control/) | no verificado (fuente técnica no primaria) |
| Autodescarga de una celda LFP de 280 Ah | ≤3 %/mes a 25 °C | Ficha EVE LF280N (https://mikrocontroller.net/attachment/572319/LF280-280Ah-product_specification-version-e.pdf) | no verificado (extracto del buscador) |

**DC frente a AC.** La RTE DC (solo celdas) de LFP es mayor que la AC-AC del sistema. Hay que restarle las pérdidas del inversor/PCS y del transformador, en ambos sentidos, más los auxiliares. No encontré una cifra primaria fiable de la RTE DC del sistema, así que no doy número. Para el modelo basta con usar la RTE **AC-AC en el punto de conexión**, porque es la que se liquida al costo marginal.

**Autodescarga.** ≤3 %/mes equivale a menos de 0,005 %/h *(cálculo propio: 3 %/720 h)*. Es despreciable hora a hora. Lo que sí pesa en reposo es el consumo auxiliar. Se puede modelar opcionalmente como una carga fija de 0,5–1 % de la potencia nominal, pero ese valor no está verificado. Recomiendo dejarlo fuera de la versión 1 y absorberlo en la RTE.

**Para el modelo:** η_c = η_d = √RTE. Con RTE = 85 %, η ≈ 0,922 *(cálculo propio)*.

## 2. Vida útil, degradación, garantías y límites de ciclos

| Afirmación | Valor | Fuente | Estado |
|---|---|---|---|
| Vida de diseño estándar de LFP | **20 años** | EMB p. 11 (§2.1.1) | verificado |
| Garantías típicas en ciclos | 10.000–12.000 ciclos o más | EMB p. 11 | verificado |
| Garantías típicas en años | 20 o incluso 25 años | EMB p. 11 | verificado |
| Vida supuesta por NREL | 15 años, con *augmentation* incluido en el O&M fijo para mantener la capacidad nominal | ATB24, ATB25 | verificado |
| Degradación garantizada | ≤2 %/año; tras 20 años queda ≈65 % de la energía útil inicial | EMB p. 12 (§2.1.5) | verificado |
| Lazard costea la degradación como *augmentation* desde el año 3, por 0,66–1,85 % del capex | — | EMB p. 12, citando a Lazard | no verificado (secundaria) |
| Umbral de fin de vida en contratos: baja de 70 % a 65 %, y a veces 60 % | — | Extracto de energy-storage.news / pv-magazine (https://www.energy-storage.news/why-bess-performance-guarantees-are-more-complex-than-they-seem/) | no verificado (403) |
| Límites de ciclos: muchos fabricantes eliminaron el límite diario; la garantía promedia 1,8–2 ciclos/día o usa bandas (1,0 / 1,5 / 2,0) | — | Extracto de energy-storage.news (https://www.energy-storage.news/cycle-limits-are-major-cap-on-revenues-industry-looks-beyond-warranties-as-bess-prices-continue-to-fall/) | no verificado (403) |
| Supuesto de Lazard: 1 ciclo/día durante 350 días/año | 96 % de utilización | EMB p. 11 | no verificado (secundaria) |
| NREL supone ≈1 ciclo/día | — | ATB24 | verificado |
| Los sistemas de ≥4 h rara vez superan 1 ciclo/día | — | EMB p. 11 | verificado |

**Degradación por ciclo** *(cálculo propio)*. Si 2 %/año a 1 ciclo/día se atribuyera entero al ciclado, serían ≈0,0055 %/ciclo. La degradación real tiene además una parte por calendario, de modo que esta cifra sobreestima el componente de ciclo. El rango que dan las garantías, 70 % a 10.000 ciclos, equivale a 0,003 %/ciclo.

**Contradice el plan (leve).** El ejemplo «6.000–8.000 ciclos a 70 %» corresponde a garantías antiguas. En 2025 son habituales 10.000–12.000 ciclos o 20 años, con un fin de vida de 60–70 %. Conviene actualizar el texto de la web.

## 3. Costo de desgaste por MWh descargado

**Método 1: amortización del reemplazo (estándar, lineal).**

c_deg [USD/MWh descargado] = C_rep [USD/kWh] × 1000 / (N_ciclos × DoD)

Aquí N_ciclos son ciclos equivalentes completos hasta el fin de vida. XU21, en la p. 2, lo describe como la práctica común en la literatura y en la industria. Su ejemplo: «the amortized cost of a full cycle could be around $100/MWh if the battery pack cost is $200/kWh, assuming a 2000 rated cycle life» (**verificado**). XU21 advierte que este método no maximiza el beneficio de vida y puede no recuperar el costo del pack. Prefiere valorar la degradación por su costo de oportunidad (**verificado**).

**Valores 2025 con este método** *(cálculo propio, entradas verificadas en EMB)*:

| C_rep | N_ciclos | c_deg |
|---|---|---|
| Equipo central, 75 USD/kWh (EMB p. 4) | 10.000 | **7,5 USD/MWh** |
| Equipo central, 75 USD/kWh | 6.000 | 12,5 USD/MWh |
| Capex total, 125 USD/kWh (EMB p. 2) | 7.300 (20 años × 365) | 17 USD/MWh |
| Capex Chile 4 h, ≈180 USD/kWh (ver §5) | 6.000 | 30 USD/MWh |
| Caso histórico de XU21: 200 USD/kWh | 2.000 | 100 USD/MWh |

El rango razonable para 2025–2026 es **≈5–30 USD/MWh descargado**, con un valor central de ≈10 USD/MWh. Sin el caso histórico de 100 USD/MWh, que corresponde a celdas de hace años, el rango cabe en un deslizador de 0–50.

Sobre el doble conteo: si el simulador ya resta el capex completo en «años para recuperar la inversión», ese capex no debería volver a cobrarse como desgaste. Hay dos lecturas posibles. En la primera, el desgaste es un *costo de despacho* que solo frena ciclos marginales y se usa en la optimización, mientras el payback usa el capex aparte. En la segunda, el desgaste se cuenta dentro del costo. Recomiendo la primera y explicarla en la web.

**Método 2: por profundidad de ciclo.** XU17 modela el envejecimiento con una función de costo lineal por tramos, compatible con los programas de despacho de mercado (**verificado**, resumen de arXiv). La versión LP habitual divide la energía en segmentos de SoC, cada uno con su costo marginal. No lo verifiqué en el texto completo. Lo dejo para la versión 2.

**Formulación lineal recomendada (v1).**

Máx Σ_t [ λ_t·(d_t − c_t) − κ·d_t ]

sujeto a:
- e_t = e_{t−1} + η·c_t − d_t/η
- 0 ≤ c_t, d_t ≤ P
- SoC_min·E ≤ e_t ≤ SoC_max·E
- e_T ≥ e_0
- opcional: Σ_día d_t ≤ N_ciclos/día·E

Con κ > 0 y η < 1, cargar y descargar a la vez nunca mejora el objetivo mientras λ_t ≥ 0, así que no hace falta una variable binaria. Solo con precios negativos convendría «quemar» energía. Hay que comprobar si el costo marginal del SEN puede ser negativo; no lo verifiqué. Si nunca lo es, basta el LP puro.

## 4. SoC, tasa C y duración en Chile

| Afirmación | Valor | Fuente | Estado |
|---|---|---|---|
| Los fabricantes sobredimensionan la capacidad instalada ≥10 % para garantizar un rango operativo de SoC del **0–100 %** de la capacidad útil | — | EMB p. 4 | verificado |
| La duración determina la tasa C: 2 h → 0,5C; 4 h → 0,25C; 8 h → 0,125C | — | Definición (C = P/E) | cálculo propio |
| Duración media del parque chileno proyectado (~10 GW al primer semestre de 2028) | **4,4 h** | EE-10GW | verificado |
| Estado del parque: >2 GW en operación, ~3 GW en pruebas, ~5 GW en construcción | — | EE-10GW | verificado |
| Proyectos que entraron en operación en septiembre de 2025: 308 MW / 1.458 MWh (≈4,7 h) | — | Ministerio de Energía, reporte de proyectos, sept. 2025 (https://energia.gob.cl/sites/default/files/documentos/reporte_de_proyectos_-_septiembre_2025.pdf) | no verificado (extracto del buscador) |
| Potencia de suficiencia: según ACERA, la norma técnica exige sostener la potencia máxima durante **5 horas**, de modo que una batería de 1 h queda con 1/5 de su potencia de suficiencia preliminar | — | ACERA-DS62 | no verificado (extracto del buscador del documento oficial; en las 2 páginas que leí no estaba el pasaje) |
| ACERA: ~20 % de la capacidad disponible no se puede integrar (vertimiento y congestión en el norte) | — | EE-10GW | verificado |

**Por qué 4–5 h en Chile.** La explicación es en parte inferencia. Pesan dos cosas:
1. La remuneración por potencia de suficiencia premia sostener la potencia unas 5 h (no verificado en la norma misma).
2. El valle solar de costo marginal cero dura unas 8–10 h y el pico nocturno unas 4–5 h. Una batería de 4–5 h llena en el valle y vacía en el pico con un ciclo diario.

Además, EMB p. 5 indica que el costo por kWh baja 10–15 % al pasar a ≥4 h porque parte del equipo se dimensiona por MW, y que más allá de 4 h el ahorro marginal es cada vez menor (**verificado**).

**SoC recomendado para el modelo:** 0–100 % de la energía *útil* nominal (EMB). Opcionalmente, 5–95 % como margen conservador, aunque esto no está verificado como práctica contractual.

## 5. Capex, O&M y vida económica

| Afirmación | Valor | Fuente | Estado |
|---|---|---|---|
| Capex total (*all-in*) de un BESS largo (≥4 h) fuera de China y EE. UU., octubre de 2025 | **125 USD/kWh**: ≈75 de equipo y ≈50 de EPC y conexión | EMB pp. 2, 4 | verificado |
| La conexión a red varía de 30 a 100 USD/kWh | — | EMB p. 5 | verificado |
| Arabia Saudita (Tabuk y Hail, ago. 2025): equipo a 73–75 USD/kWh y EPC a 47–48 USD/kWh | — | EMB p. 6 | verificado |
| Precio promedio global de un sistema llave en mano, 2026 | **109 USD/kWh** (2 h: 110; 4 h: 108); China 75; India 124 | BNEF26 | verificado |
| Precio llave en mano 2025 | 117 USD/kWh, reexpresado luego como 120 | Extracto del buscador sobre BNEF | no verificado |
| **Chile, CNE: BESS standalone de 4 h** | **722 USD/kW** (rango 616–879) | CNE-EE | verificado en la nota; **no verificado** en el documento CNE original, que no ubiqué |
| Chile, CNE: 5 h | 805 USD/kW (723–987) | CNE-EE | ídem |
| Chile, CNE: 6 h | 935 USD/kW | CNE-EE | ídem |
| Chile, CNE: solar + 4–5 h | 1.404 USD/kW | CNE-EE | ídem |
| Chile, CNE: O&M fijo | **1–2 % de la inversión por año** | CNE-EE | ídem |
| NREL: O&M fijo | 2,5 % del capex en ATB 2024; **4 %** en ATB 2025, en ambos casos con *augmentation* incluido | ATB24, ATB25 | verificado |
| Ember: O&M | 2 % del capex (≈2,5 USD/kWh-año), sin *augmentation* | EMB p. 12 | verificado |
| Estructura de costo de NREL: costo ($/kW) = pack ($/kWh) × h + BOS ($/kW) | — | ATB24 | verificado |
| Tasa de descuento: 5–7 % para proyectos contratados; 10–15 % para merchant | — | EMB p. 11 | verificado |
| LCOS de Ember (sin costo de carga) | 65 USD/MWh | EMB p. 2 | verificado |
| LCOS de Lazard 2026, 100 MW / 4 h, EE. UU. | 210–292 USD/MWh | LAZ26 | verificado (nota de prensa) |

**Capex de Chile por duración** *(cálculo propio, ajuste lineal a CNE 4 h y 6 h)*:

capex(USD/kW) ≈ 296 + 106,5 × h

| Duración | USD/kW | USD/kWh | Estado |
|---|---|---|---|
| 2 h | 509 | 255 | extrapolación, no verificado |
| 4 h | 722 | 180 | dato CNE |
| 5 h | 829 (CNE: 805) | 161–166 | dato CNE |
| 6 h | 935 | 156 | dato CNE |
| 8 h | 1.148 | 144 | extrapolación, no verificado |

**Contradice el plan (a vigilar).** El capex de Chile (≈180 USD/kWh a 4 h) queda ~45 % sobre el de Ember (125) y ~65 % sobre el de BNEF (108). La CNE incluye costos locales, conexión y desarrollo. La web debería ofrecer los dos escenarios: «Chile CNE» y «global 2025–2026».

**Vida económica:** 20 años en el caso central (EMB) y 15 años en el conservador (ATB).

## 6. Valores por defecto para el simulador

**Años para recuperar la inversión** *(cálculo propio)*:

payback = capex_total / (margen_arbitraje_anual − O&M_anual)

- capex_total = capex_USD/kWh × E
- margen = Σ λ·(d − c) − κ·Σ d

Se puede mostrar también el VAN al 10 % como dato secundario.

## Tabla final

| Parámetro | Valor por defecto | Rango del deslizador | Fuente | Estado |
|---|---|---|---|---|
| Potencia | 100 MW | 10–500 MW | Escala de proyecto tipo; Lazard y Ember usan 100 MW / 400 MWh (EMB p. 12) | verificado (escala de referencia) |
| Duración | **4 h** | 1–8 h | Promedio del parque chileno 4,4 h (EE-10GW); CNE 4–6 h (CNE-EE) | verificado |
| Eficiencia de ida y vuelta (AC-AC) | **85 %** | 70–95 % | ATB24/25: 85 %; EMB: 90 % en equipos nuevos, 80–85 % en los antiguos | verificado |
| Costo de desgaste | **10 USD/MWh descargado** | 0–50 USD/MWh | Amortización con 75–125 USD/kWh y 6.000–10.000 ciclos (EMB + XU21) | no verificado (cálculo propio con entradas verificadas) |
| SoC mín / máx | **0 % / 100 % de la energía útil** | mín 0–20 %, máx 80–100 % | EMB p. 4 (sobredimensionamiento ≥10 %) | verificado |
| Ciclos máximos por día | **1** | 0,5–2 | ATB24 (≈1/día); EMB (≥4 h rara vez >1); garantías de 1,8–2 de promedio | verificado / no verificado |
| Capex | **180 USD/kWh** (CNE 4 h) | 100–300 USD/kWh | CNE-EE 722 USD/kW ÷ 4; BNEF26 108; EMB 125 | verificado en la nota (la división es propia) |
| O&M fijo | **2 % del capex por año** | 1–4 % | CNE-EE 1–2 %; EMB 2 %; ATB25 4 % | verificado |
| Vida económica | **20 años** | 10–20 | EMB 20; ATB 15 | verificado |
| Tasa de descuento (si hay VAN) | **10 %** (merchant) | 5–15 % | EMB p. 11 | verificado |
| Degradación de capacidad | 2 %/año (solo informativa) | 1–3 % | EMB p. 12 | verificado |
| Autodescarga | 0 (despreciable) | — | ≤3 %/mes por celda (ficha EVE) | no verificado |
| Barra / período | Valores que defina el plan; sin parámetro físico | — | — | — |

## Qué cambia en el plan

1. **Restar el desgaste solo de la descarga.** El término de desgaste debe ser κ·d_t en USD/MWh descargado, no «por ciclo», y el rango del deslizador debe ser 0–50 con 10 por defecto. Las garantías de 6.000–8.000 ciclos a 70 % están desactualizadas; en 2025 son habituales 10.000–12.000 ciclos o 20 años, con fin de vida de 60–70 %.
2. **No hace falta variable binaria** para «no cargar y descargar a la vez» si κ > 0, η < 1 y λ ≥ 0. Falta verificar si el costo marginal del SEN puede ser negativo. Si puede, hay que añadir una restricción c_t + d_t ≤ P o una binaria.
3. **Añadir un parámetro de ciclos por día** (1 por defecto). Es como se escriben las garantías y evita que el LP sobrecicle con diferenciales pequeños.
4. **Capex en dos escenarios.** Usar «Chile CNE» (~180 USD/kWh a 4 h, que baja con la duración según capex ≈ 296 + 106,5·h USD/kW) y «global» (110–125 USD/kWh). Así el payback no depende de un solo número.
5. **Separar el capex del desgaste en el payback** para no contar dos veces: el desgaste es una señal de despacho y el capex, la inversión. Hay que explicarlo en la web.
6. **SoC entre 0 y 100 % de la energía útil.** La energía nominal que el usuario elige es la útil.
7. **Duración por defecto de 4 h.** Explicar 4–5 h por la potencia de suficiencia (exigencia de 5 h según ACERA, pendiente de verificar en la norma técnica) y por la forma del valle solar.
8. **Pendientes de verificación:** el documento CNE original con 722/805/935 USD/kW; el texto de la norma técnica de 5 h; la ficha completa de la ATB con el capex numérico; y la cifra de consumo auxiliar de las pruebas PNNL.
