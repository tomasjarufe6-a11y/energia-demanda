# 11 — Inventario crítico de modelos en operación (operadores y productos comerciales)

Fecha de la investigación: 2026-12-13. Todas las URL se consultaron en esa fecha.
Estados: **verificado** (lo leí en la fuente primaria o en su texto extraído), **parcial** (solo en el resumen o extracto de un buscador, o fuente secundaria), **no verificado** (no encontré la fuente), **contradice el PLAN** / **matiza el PLAN**.

Advertencia general: casi ningún operador publica su modelo con detalle ni un MAPE day-ahead comparable. Muchas cifras de "precisión" vienen de **proveedores comerciales que se comparan contra el ISO en episodios que eligieron ellos**. Las anoto, pero no sirven como vara.

---

## Parte 1. Fichas

### 1. Coordinador Eléctrico Nacional (Chile), el rival
- **Método:** no publicado. Los reportes declaran como insumos la historia, el tipo de cliente, el tipo de día, la estación y el clima, y que el vector es de 168 h. Fuente: PLAN B.1.1, a partir de la NT y los reportes mensuales. **Verificado contra el PLAN**; no encontré en la web ningún documento nuevo del Coordinador sobre el método (búsqueda del 2026-12-13 sin resultados en coordinador.cl).
- **Insumos propios:** proyecciones de distribuidoras y clientes libres hasta las 08:00 (NT 2-15). Es una ventaja informativa real.
- **Probabilístico:** no; no publica intervalos.
- **Precisión:** MAPE mensual de 1,9–3,8 %; peores días de 4–10 % (tabla B.1.5 del PLAN).
- **Baterías y PV en techos:** los reportes no los mencionan (PLAN B.1.4).
- **Qué le falta:** intervalos, transparencia, tratamiento explícito de la carga de baterías y del PV distribuido, y días atípicos (lo reconoce él mismo).
- **Pieza para robar:** su sistema de reportes mensuales con peor hora, peor día y causa. Es el formato que hay que replicar y superar.

### 2. ONS (Brasil): PrevCargaDESSEM (CEPEL)
- **Método (verificado):** según la presentación del workshop del ONS del 16/07/2019 (resumen Thymos/Abraceel), separa los días normales de los especiales:
  - **Día normal:** la demanda media diaria se predice con una red neuronal feedforward (1 capa oculta, tanh) o con SVM. El perfil en p.u. se predice con **24 SVM, una por hora**. Hay algoritmos para temperaturas atípicas y para corregir saltos entre días.
  - **Día especial:** el perfil se predice por **similaridad** con días análogos.
  - **Combinación:** el ONS agregó una combinación de 12 configuraciones por regresión stepwise.
  - **Salida:** 4 subsistemas y 24 áreas, hasta 168 h, semihoraria las primeras 48 h.
  - Fuente: https://abraceel.com.br/wp-content/uploads/2019/08/Resumo-Thymos-do-Workshop-sobre-a-Metodologia-de-Previsão-de-Carga1.pdf
- **Insumos (verificado, misma fuente):** generación despachada, intercambio, generación no supervisada, temperatura verificada y prevista, y lista de feriados, días especiales y horario de verano. La "carga global" se define como generación supervisada − intercambio + generación no supervisada, igual que la demanda derivada de la generación en Chile.
- **Historia reveladora (verificado):** hasta 2019 la previsión diaria era "varios modelos + decisión de especialistas", y su "falta de reproducibilidad" llevó a los agentes a pedir un modelo. La operación sombra usó **ANNSTLF (EPRI)** con heurísticas. En 2018–19 PrevCargaDESSEM "aún no alcanza los criterios de exactitud" de la programación diaria, y en las pruebas de 65 días hábiles de 2018 quedó por debajo de ANNSTLF. Fuente: la misma.
- **Novedad (parcial; nota de prensa):** ONS y CCEE aprobaron el **PrevCargaDESSEM 3.0** para el PMO de febrero de 2027.
  - En pruebas con dos años de datos, el desvío medio del SIN bajó de **2,13 % a 1,53 %**.
  - Mejora el modelado de la MMGD (generación distribuida) y la coherencia entre regiones y nación.
  - Es de **código abierto con documentación pública**.
  - Fuente: https://cenarioenergia.com.br/2026/12/10/ons-ccee-aprovam-prevcargadessem-3-0-pmo-fevereiro-2027/ (10-12-2026). No dice la métrica exacta ("desvio médio" parece un MAPE), el horizonte ni si es probabilístico.
- **MMGD (parcial):** cartas ONS/CCEE de 2024 documentan errores operativos en el tratamiento de la MMGD prevista: irradiancia ECMWF mal procesada y 115 MW ignorados en un intervalo nocturno. Fuente: listado de documentos CCEE en https://ccee.org.br (búsqueda; no leí cada carta).
- **Qué le falta:** no es probabilístico (no consta); depende mucho de la temperatura prevista (lo declara el ONS); históricamente necesitó ajuste manual.
- **Pieza para robar:** (a) separar **nivel diario × perfil horario normalizado**, con un modelo especial por **similaridad** para feriados (H9); (b) **combinar configuraciones con pesos según error** (H5); (c) **código abierto** como estándar de transparencia regional. Es el comparador latinoamericano más cercano.

### 3. CAMMESA (Argentina)
- **Método, insumos y precisión:** **no verificado**. No encontré documentación pública del pronóstico de demanda de día siguiente ni de su error (búsqueda del 2026-12-13). Solo hay trabajos académicos que usan su serie.
- **Pieza para robar:** ninguna documentada. Queda fuera de la comparación cuantitativa.

### 4. XM (Colombia)
- **Indicador regulado (verificado):** el Acuerdo CNO 1819 de 2024, numeral 6, mide el **% de períodos en que |real − pronóstico oficial| / real > 5 %**, para el SIN y para cada mercado de comercialización. Las metas son de máximo 35–40 períodos desviados por mes en el SIN (según el mes). Fuente: https://gestornormativo.creg.gov.co/gestor/entorno/docs/acuerdo_cno_1819_2024.htm
- **Método y emisor:** **no verificado**; el acuerdo no dice quién elabora el pronóstico ni con qué método.
- **Qué le falta:** la métrica premia no pasarse del 5 %, no el error medio, y no evalúa intervalos.
- **Pieza para robar:** reportar un **indicador de cola**: % de horas con error > X %. Complementa el MAPE y apunta directo a los "días malos" del Coordinador.

### 5. COES (Perú)
- **Método:** **no verificado**. El PR-01 (Programación de la Operación de Corto Plazo) rige la programación, pero no encontré criterios de error de demanda. Fuente: búsqueda en busquedas.elperuano.pe.
- **Pieza para robar:** ninguna documentada.

### 6. RTE (Francia) y EDF R&D
- **Qué publica (verificado):** eCO2mix trae las columnas "Prévision J-1" y "Prévision J", en MW cada 15 min. La previsión J-1 se publica hacia el mediodía del día anterior. Fuentes: especificación eCO2mix (https://assets.rte-france.com/preprod/public/2025-06/Eco2mix%20-%20Sp%C3%A9cifications%20des%20fichiers%20en%20puissance.pdf) y data.gouv.
- **Método:** "a partir de históricos de consumo y previsiones meteorológicas" (data.gouv, **parcial**). La literatura de EDF R&D (Goude y otros) usa GAM y GAM adaptado con Kalman, pero **no encontré un documento de RTE que diga que su J-1 operativo es un GAM** (**no verificado**).
- **Precisión (verificado, EnergyBench):** en el benchmark en vivo de octubre de 2026, el pronóstico pre-gate del operador para carga en **Francia tiene un MAE relativo al ingenuo estacional de 0,31**. En BE es 0,83, en NL 0,62 y en DE-LU 0,85. El texto dice: "the grid operators' pre-gate load forecast is strong only in France". Fuente: arXiv 2611.07784 (Genov, Martínez Alonso y Bergmeir, 5-11-2026), https://arxiv.org/abs/2611.07784 (texto extraído). **Confirma el PLAN B.2.**
- **Qué le falta:** no publica intervalos ni método. Tiene episodios de error grande en frío extremo (una nota de prensa sobre diciembre de 2026 habla de varios GW; **parcial**, https://www.jechange.fr/energie/electricite/news/consommation-electricite-7000-mw-plus-que-prevu-rte-jamais-vu-hiver-depuis-2013).
- **Pieza para robar:** es el mejor operador documentado del benchmark europeo, y lo hace en un sistema **muy termosensible**, como el invierno chileno. Hay que robarle el modelado fino de la temperatura y de la inercia térmica (temperatura suavizada y rezagada), que es el núcleo de los GAM de EDF.

### 7. NESO (Gran Bretaña, ex National Grid ESO)
- **Métrica (parcial; extractos de los informes mensuales de NESO):** la métrica 1B ("Day-Ahead National Demand Forecasting") se reporta en MW. Valores leídos en los extractos:
  - feb-2026: 717 MW; mar-2026: **985 MW**; abr-2026: 753 MW; may-2026: 735 MW; oct-2026: 731 MW;
  - otro informe compara 606 MW contra un benchmark indicativo de 651 MW, y otro 578 contra 559 (fechas no confirmadas).
  - NESO admite que el desempeño de 1B ha estado "below standard". Ofgem no evalúa contra el benchmark; lo informa como contexto.
  - Fuentes: https://www.neso.energy/neso1-may-2026-monthly-reporting y documentos de https://www.neso.energy/document/… (403 al descargarlos; no leí las tablas completas).
  - Un esquema antiguo exigía el pronóstico DA a las 9:00 y ponderaba el **sesgo** en un 25 % del incentivo (**parcial**).
- **Método (parcial):** la Platform for Energy Forecasting (PEF), en Azure, está en producción desde noviembre de 2024. Hubo un "New National Demand model" en febrero de 2025 y se prueba un **transformer probabilístico** (también XGBoost, TFT y LSTM). La salida del primer modelo de ML estaba planeada para **diciembre de 2026**. Fuentes: documentos NESO (búsqueda) y https://www.neso.energy/news/eso-and-alan-turing-institute-use-machine-learning-help-balance-gb-electricity-grid
- **Open Climate Fix (verificado):** su trabajo de demanda es con **NGED** (distribuidora), con pronósticos probabilísticos para 1.161 subestaciones y hasta 14 días. **No publica precisión.** Con NESO, OCF trabaja en **PV nowcasting** (solar), no en demanda. Fuente: https://www.openclimatefix.org/work/demand-forecasting. **Matiza la premisa del encargo**: no hay una "plataforma de ML de demanda NESO–OCF" con resultados publicados.
- **Qué le falta:** errores de cientos de MW que no mejoran de forma sostenida; el modelo nuevo se demoró ~2 años en llegar a producción.
- **Pieza para robar:** (a) un **incentivo explícito al sesgo**: reportar el sesgo como métrica de primer nivel, como ya pide la NT chilena; (b) la lección organizacional de que migrar a ML lleva años y no garantiza ganancia.

### 8. AEMO (Australia, NEM)
- **Método (verificado; SO_OP_3710 v25, 30-05-2023):** el Demand Forecasting System (DFS) usa **modelos estadísticos automáticos** que corren **cada media hora**. Insumos:
  - carga histórica y SCADA en tiempo real;
  - temperatura y **humedad**, previstas e históricas, de **varias estaciones por región** (p. ej., 13 en NSW);
  - pronósticos de solar a gran escala (ASEFS) y de **PV en techos (ASEFS2)**;
  - tipo de día, vacaciones escolares, feriados y horario de verano;
  - calendario de RERT y respuesta a la demanda mayorista estimada.
  - El pronóstico del día siguiente sale antes de las 12:30.
  - Fuente: https://www.aemo.com.au/-/media/files/electricity/nem/security_and_reliability/power_system_ops/procedures/so_op_3710-load-forecasting.pdf
- **Probabilístico (verificado):** entrega POE 10/50/90, pero **POE10 y POE90 se obtienen multiplicando el POE50 por factores de escala** por media hora, calibrados sobre la historia. Es un intervalo rudimentario: no depende del clima del día.
- **Control de calidad (verificado):** revisión diaria de razonabilidad y **ajuste manual**. Cada región tiene un umbral de error (p. ej., QLD 100 MW, NSW 150 MW); si se supera dos medias horas seguidas, se revisa el pronóstico.
- **PV en techos (verificado):** ASEFS2 pronostica la PV de menos de 100 kW con **NWP de varios proveedores**, mediciones de sistemas de muestra (PVOutput.org y Solar Analytics) y la **capacidad instalada por código postal** (Clean Energy Regulator). El pronóstico llega a 40 h, en pasos de 30 min.
- **Debilidades (parcial; WattClarity, 9-12-2025):**
  - en 7 veranos de QLD, los errores de peak se ensanchan en los extremos, con **sub-pronóstico persistente** en peaks altos y un verano 2023–24 atípico;
  - la PV detrás del medidor (estimada de ~1,5 a ~5 GW) enmascara la demanda subyacente;
  - el 22-01-2024 el P30 subestimó hasta 750 MW;
  - hubo un error de EMS (Incident 60) que subestimó la demanda de NSW entre enero y marzo de 2024.
  - Fuentes: https://wattclarity.com.au/?p=44195 y https://wattclarity.com.au/?p=43612
- **Precisión DA publicada:** **no encontrada**. Los Forecast Accuracy Reports anuales evalúan el ESOO (largo plazo), no el day-ahead.
- **Pieza para robar (la más valiosa para Chile):**
  - la arquitectura **"demanda operacional = subyacente − PV en techos pronosticada"**, con PV estimada desde **capacidad por comuna × irradiancia NWP multi-proveedor × sistemas de muestra**, que es H3;
  - **varias estaciones meteorológicas por región**, más **humedad**;
  - **umbrales de error automáticos** para el nowcast (H7).

### 9. ERCOT (Texas)
- **Método (parcial; presentación al Board del 11-06-2024, 403 al descargar):** combina **modelos internos + 2 modelos del EMS + un pronóstico de proveedor** que se agregaba ese mes. Es en la práctica un ensamble multi-fuente. Fuente: https://www.ercot.com/files/docs/2024/06/11/7%20Board%20Education%20%E2%80%93%20Load%20Forecasting.pdf
- **Precisión:** ERCOT publica un gráfico mensual de MAPE del MTLF a 3 h, 6 h y day-ahead (https://www.ercot.com/gridinfo/load/forecast; 403, sin valores). Según un proveedor (**parcial, sesgado**), el MAPE DA del ISO fue de **1,86 % en septiembre de 2025** (Enverus 1,56 %), y en otro mes no identificado fue 2,20 % (Enverus 1,66 %). Fuente: https://www.enverus.com/blog/enverus-load-forecast-nails-every-ercot-coincident-peak-in-august-and-september-2025/
- **Qué le falta:** las grandes cargas flexibles (minería cripto, data centers) y la PV distribuida son retos que se mencionan en la prensa (**no verificado** en fuente ERCOT).
- **Pieza para robar:** **ensamble de modelos heterogéneos con al menos un pronóstico externo** (H5) y reporte mensual público del MAPE por horizonte.

### 10. PJM
- **Precisión (parcial; extracto de una presentación al LAS del 29-05-2024):** de septiembre de 2023 a febrero de 2024, MAPE del peak diario RTO **1,78 %**, MAPE horario **1,9 %** y MPE horario 0,7 % (sesgo a sobrestimar). Es del modelo de pronóstico de carga 2024, **no necesariamente del pronóstico bid-close**. Fuente: https://ftp.pjm.com/-/media/committees-groups/subcommittees/las/2024/20240529/20240529-item-04--1-forecasted-vs-actual-loads-fall-winter-2023-2024.ashx (no accesible; dato del extracto).
- **Debilidad (parcial, proveedor):** en 5 peaks de 2024, el pronóstico de PJM acertó la hora del peak exacta 1 vez y fue **adelantado** 4 veces (Yes Energy). En la ola de calor de junio de 2024, Yes Energy afirma un MAPE 22 % menor que el de PJM. Fuentes: https://www.yesenergy.com/blog/how-to-evaluate-power-demand-forecasts y https://www.yesenergy.com/blog/pjm-tesla-load-forecasts
- **Pieza para robar:** evaluar la **hora del peak** (win rate de timing y sesgo de timing), además de la magnitud (H8).

### 11. CAISO
- **Precisión:** no encontré el MAPE DA anual del DMM; el informe anual de 2024 tiene una sección de carga que no pude leer. Hay un dato secundario: **4,55 % de MAPE DA en la ola de calor del 4 al 12 de julio de 2024** (citado en arXiv 2601.01410; **parcial**).
- **Qué le falta (parcial):** el DMM describe **ajustes manuales de carga** (load/RUC adjustments) para cubrir la incertidumbre de la carga neta. Es decir, el pronóstico puntual se corrige a mano en la operación. Fuente: https://www.caiso.com/documents/presentation-2024-annual-report-on-market-issues-and-performance.pdf
- **Pieza para robar:** **cuantificar formalmente el sesgo y la incertidumbre en lugar de ajustes manuales**; un intervalo calibrado (H8) es el sustituto disciplinado del "load bias" del operador.

### 12. MISO y NYISO
- **MISO (parcial, proveedor):** en una helada tardía, Enverus reporta un MAPE de **1,25 % propio vs. 5,26 % del ISO en horas peak** (1,03 % vs. 3,71 % en todas las horas). La fecha del evento no está clara. Fuente: https://www.enverus.com/blog/enverus-load-forecast-outperforms-iso-with-1-25-in-misos-late-season-freeze. El ISO publica MAPE del pronóstico DA de mediano plazo en sus informes de mercado (índice citado en https://ferc.gov/media/advancing-miso-day-ahead-load-forecasting; **parcial**).
- **NYISO (verificado):** los Operations Reports mensuales definen el "Day-Ahead Average Hourly Error %" como un MAPE horario mensual y lo grafican (no extraje los valores; solo están en el gráfico). Fuente: https://www.nyiso.com/documents/20142/46069587/Operations_Report_202406_v1.pdf/bfbd11b6-e7c3-57ac-c5eb-5613773b3964. Según Yes Energy (**parcial**), el MAPE del peak de NYISO en junio–agosto de 2024 fue **3,32 %**, y **4,82 % en los 20 peores días**. Fuente: https://www.yesenergy.com/blog/dialing-in-your-nyiso-peak-load-forecasts
- **Pieza para robar:** el reporte mensual estandarizado de NYISO (error medio en MW, sobre y sub-pronóstico máximos y MAPE DA) es un buen formato para el marcador H1.

### 13. Elia (Bélgica)
- **Verificado:** el pronóstico day-ahead es un **snapshot del D+1 tomado a las 8:45**. Además publica uno semanal y un "most recent" que se actualiza cada 15 min. Fuente: https://elia.be/grid-data/load-and-load-forecasts
- **Precisión (verificado, EnergyBench):** MAE relativo al ingenuo de **0,83** en carga, es decir, solo un 17 % mejor que repetir la semana anterior. El mejor modelo fundacional con covariables (Chronos-2) logra 0,80.
- **Pieza para robar:** que el **snapshot sea fechado y archivado a una hora fija** es justo la disciplina de compuerta (B.1.2). Elia muestra que un operador puede ser apenas mejor que el ingenuo, y eso solo se ve cuando se mide el skill.

### 14. Fingrid (Finlandia)
- **Verificado:** el pronóstico a 24 h usa mediciones del sistema de control en tiempo real más historia y pronóstico de temperatura. Se **publica a las 12:00 EET del día anterior**. Hay otro pronóstico a 72 h que se actualiza cada 15 min. Datos abiertos por API. Fuentes: https://data.fingrid.fi/en/datasets/165 y https://fingrid.fi/en/electricity-market-information/load-and-generation-forecasts
- **Precisión:** **no publicada** (no encontrada).
- **Pieza para robar:** publicar en datos abiertos los pronósticos archivados junto a lo real. Es lo que habría que pedirle al Coordinador.

### 15. REE (España)
- **Método (parcial):** **sistema híbrido: combinación lineal optimizada de una red neuronal y un modelo autorregresivo**, con carga, meteorología y clasificación de días por calendario (TFG UMH). El trabajo de base es de Cancelo, Espasa y Grafe (IJF 2008), con modelos desde 1988. Fuentes: https://dspace.umh.es/jspui/bitstream/11000/36998/1/TFG-Bell%c3%b3n%20Ibarra%2c%20Pedro%20Jos%c3%a9.pdf y https://e-archivo.uc3m.es/bitstream/10016/9022/1/forecasting_espasa_IJF_2008_ps.pdf
- **Precisión (parcial):** "por debajo de 2 % de MAPE a un día" para la península, según un resumen en ProQuest (https://www.proquest.com/docview/2424827459). Año no confirmado.
- **Pieza para robar:** la clasificación fina de días especiales de Cancelo y Espasa: decenas de tipos de feriado, puentes y vísperas modelados explícitamente (H6 y H9).

### 16. TSO alemanes (ENTSO-E), referencia de error y sesgo
- **Verificado (resumen arXiv; cifra del extracto):** en Alemania-Luxemburgo, entre 2016 y 2019, el pronóstico DA del TSO tiene un MAE de **1.776 MWh, 3,14 % de la carga media**. Además está **sesgado, con estructura estacional y alta autocorrelación**, así que un modelo autorregresivo sobre la historia del pronóstico lo mejora. Fuente: Möbius, Watermeyer, Grothe y Müsgens, arXiv 2302.11017, https://arxiv.org/abs/2302.11017
- **EnergyBench, octubre de 2026 (verificado):** DE-LU tiene un MAE relativo al ingenuo de 0,85.
- **Pieza para robar:** el **corrector de errores del operador** (la versión "con el oficial como experto" de H5) tiene respaldo empírico directo. Ojo con los datos: la carga "provisoria" de la plataforma difiere de la liquidada entre un 0,6 % (HU) y un 9,4 % (IT) según arXiv 2609.29096 (**parcial**). Es la misma advertencia del PLAN sobre las revisiones de la demanda real.

### 17. Itron MetrixND / MetrixIDR y EPRI ANNSTLF
- **Itron (parcial; páginas comerciales):** MetrixIDR System Operations combina **redes neuronales y regresión** con un "Dynamic Learning Algorithm" que ajusta a la carga reciente, para horizontes de 15 min a 24 h. Itron dice tener "cientos de utilities, ISOs" como usuarios, sin nombrarlos. Fuente: https://aunz.itron.com/products/metrixidr-system-operations
- **ANNSTLF (verificado en registros OSTI):** neurored de EPRI, de 1 a 168 h, con errores de "2 a 4 % según el tamaño de la utility". Lo usaban de 20 a 32 utilities en EE. UU. y Canadá en los años 90. **El ONS lo usó como referencia en 2017–19** (ver ficha 2). Fuente: https://www.osti.gov/biblio/117796
- **Qué le falta:** opacidad; la "adaptación" es un ajuste propietario no documentado.
- **Pieza para robar:** la combinación **red + regresión con corrección por error reciente** es el patrón de la industria desde hace 30 años. El GAM-Kalman (H4) es su versión moderna y explícita.

### 18. Amperon
- **Método (parcial; entrevista y folleto):** de 4 a 6 modelos de ML ponderados según su desempeño. Usa de 4 a 5 proveedores meteorológicos (WSI, DTN, NBM de NWS y Spire), cada uno con su ensamble, y hace un **pronóstico bottom-up desde medidores (AMI)**. Fuentes: https://powermag.com/ai-powered-energy-forecasting-how-accurate-predictions-could-save-your-power-company y https://www.climatechange.ai/papers/icml2019/30
- **Precisión:** afirma ser "25 % más preciso que el ISO" en demanda neta, **sin definir la métrica** (**no verificable**). Fuente: https://prnewswire.com/news-releases/amperon-launches-25-more-accurate-net-demand-forecasts-301851077.html
- **Pieza para robar:** **varios proveedores meteorológicos como expertos separados.** Es lo mismo que el hallazgo del BigDEAL ("la fuente de clima es clave"). Para Chile: Open-Meteo con ECMWF, GFS, ICON y otros como entradas paralelas.

### 19. Enverus y Yes Energy (pronósticos comerciales de carga)
- **Verificado (blog de Yes Energy):** proponen evaluar con **RMSE en MW, win rate, sesgo y timing del peak**, y advierten que el MAPE sobrepondera las horas de baja demanda. Dicen que los MAPE bid-close típicos van de 1 a 10 % y que en mercados grandes se ubican entre 2 y 4 % en períodos largos. Fuente: https://www.yesenergy.com/blog/how-to-evaluate-power-demand-forecasts
- **Qué le falta:** comparan episodios elegidos por ellos (olas de calor o heladas) en los que el ISO falló. Es un **sesgo de selección** evidente.
- **Pieza para robar:** el **win rate horario contra el oficial** como métrica de marcador, y el análisis condicionado a "días en que el oficial se equivocó por más de X %".

### 20. OpenSTEF (Alliander / LF Energy)
- **Verificado:** paquete Python abierto. Usa XGBoost (y otros) **multi-cuantil** con pinball loss ponderada por magnitud, y luego un **calibrador isotónico de cuantiles**. Tiene rezagos de ayer y de la semana pasada y se usa en la gestión de congestión de Alliander. Fuentes: https://openstef.github.io/openstef/user_guide/guides/probabilistic_forecasting.html y https://lfenergy.org/projects/openstef/
- **Precisión:** no publica una vara del sistema agregado.
- **Qué le falta:** pensado para subestaciones; los rezagos de "ayer" violan la compuerta si no se configuran con cuidado.
- **Pieza para robar:** el **pipeline de cuantiles con calibración posterior**, listo como línea base de H8, y su estructura de MLOps (reentrenamiento y monitoreo).

### 21. Modelos fundacionales: TimeGPT (Nixtla) y la generación de EnergyBench
- **TimeGPT (parcial):** en un tutorial de PJM, Nixtla reporta un MAE 18,6 % menor que N-HiTS (sMAPE ≈ 2 %). Es una afirmación del proveedor (https://www.nixtla.io/docs/use-cases-forecasting_energy_demand). Liao y otros (arXiv 2404.04885) encuentran ventaja con pocos datos y horizontes cortos, pero **advierten que no está garantizada**.
- **EnergyBench (verificado):**
  - en carga, los modelos fundacionales con covariables quedan cerca de los operadores pero **ligeramente por detrás** en el pooled;
  - el efecto de las covariables sobre la carga es pequeño (**−13 % a +4 %**);
  - las medianas de ensambles quedan en lo más alto;
  - Fuente: arXiv 2611.07784.
  - **Matiza el PLAN B.2**: el PLAN dice "≤ 10 %"; el rango medido llega a 13 % de mejora.
- **Pieza para robar:** usarlos como **experto más** del ensamble (H5), no como modelo principal.

### Sin información pública útil
**Aurora/DNV, Tesla (Autobidder) y Fluence**: no encontré productos de pronóstico de **carga agregada de sistema** con método o precisión públicos; sus herramientas apuntan a precios y despacho de activos. **No verificado**. Quedan fuera del catálogo.

---

## Parte 2. Tabla comparativa de precisión pública

| Sistema | Métrica | Valor | Período | Estado | Fuente |
|---|---|---|---|---|---|
| Coordinador (Chile) | MAPE mensual 24 h | 1,9–3,8 % | 2024–2026 | verificado (PLAN) | Reportes CEN, PLAN B.1.5 |
| ONS (Brasil), PrevCarga 3.0 en prueba | "desvío medio" SIN | 2,13 % → 1,53 % | 2 años de prueba | parcial | Cenário Energia, 10-12-2026 |
| PJM | MAPE horario / peak | 1,9 % / 1,78 % | sep-2023 a feb-2024 | parcial | PJM LAS, 29-05-2024 |
| ERCOT | MAPE DA mensual (según proveedor) | 1,86 %; 2,20 % | sep-2025; mes n/d | parcial, sesgado | Enverus |
| NYISO | MAPE del peak (según proveedor) | 3,32 % (4,82 % en los 20 peores días) | jun–ago 2024 | parcial, sesgado | Yes Energy |
| CAISO | MAPE DA en ola de calor | 4,55 % | 4–12 jul 2024 | parcial | arXiv 2601.01410 |
| MISO | MAPE en evento de helada | 3,71 % (todas las horas), 5,26 % (peak) | evento puntual | parcial, sesgado | Enverus |
| REE (España) | MAPE a 1 día | < 2 % | n/d | parcial | ProQuest |
| TSO DE-LU | MAE / carga media | 3,14 % | 2016–2019 | verificado (extracto) | arXiv 2302.11017 |
| NESO (GB) | Error DA (métrica 1B) | 578–985 MW | 2025–2026 | parcial | Informes NESO |
| RTE / Elia / TenneT-NL / DE-LU | MAE relativo al ingenuo semanal | FR 0,31; NL 0,62; BE 0,83; DE-LU 0,85 | 2-oct a 2-nov 2026 | verificado | EnergyBench |
| ANNSTLF (histórico) | error | 2–4 % | años 90 | verificado | OSTI |

**Advertencias de comparabilidad (críticas):**
1. **Tamaño y agregación:** los errores porcentuales caen con el tamaño del sistema y la diversidad de la carga. PJM (~150 GW de peak) o el SIN brasileño no se comparan en MAPE crudo con el SEN (~12 GW).
2. **Mezcla de clientes:** en Chile más del 60 % es industrial y casi plano. Eso **facilita** el MAPE en días normales, pero mete choques no meteorológicos (caídas mineras). En un sistema residencial-termosensible (Francia, Texas) pasa lo contrario.
3. **Horizonte y compuerta:** el oficial chileno se emite antes de las 09:00 de D−1. Elia lo hace a las 8:45, RTE ~12:00, Fingrid 12:00 EET, AEMO antes de las 12:30 y NESO a las 9:00 (esquema antiguo). PJM y ERCOT "bid-close" y los proveedores no siempre declaran la hora. Un pronóstico emitido 4 h más tarde ya tiene otra corrida meteorológica.
4. **Definición de la "demanda real":** derivada de la generación (Chile, Brasil), operacional neta de PV (AEMO), "national demand" sin embebida (NESO) o carga provisoria vs. liquidada (ENTSO-E). Cambia el objetivo.
5. **Selección de episodios:** las cifras de proveedores son de eventos elegidos; **no sirven como vara**.
6. **Métrica:** MAPE vs. MAE en MW vs. % de horas sobre un umbral (XM). No son intercambiables.

---

## Parte 3. Qué hacen los mejores operadores que el Coordinador probablemente no hace

Según los reportes del Coordinador resumidos en el PLAN, que no mencionan ninguno de estos puntos:

1. **PV detrás del medidor modelada explícitamente** desde capacidad instalada × NWP × sistemas de muestra (AEMO ASEFS2; ONS 3.0 refina la MMGD). Los reportes chilenos no mencionan el PV distribuido ni las baterías, y la peor hora se movió al mediodía en 2026.
2. **Intervalos publicados** (AEMO POE10/50/90; transformer probabilístico de NESO). El Coordinador no publica ninguno.
3. **Métrica de sesgo con peso propio** (incentivo de NESO). La NT chilena define el BIAS, pero los reportes lo muestran solo como gráfico.
4. **Múltiples fuentes meteorológicas y estaciones** (AEMO: 13 estaciones en NSW, más humedad; Amperon: 4–5 proveedores). El Coordinador solo declara "temperatura y precipitación".
5. **Ensamble con pronóstico externo** (ERCOT añadió el de un proveedor; ONS combina configuraciones).
6. **Umbrales automáticos de revisión intradía** (AEMO).
7. **Modelo abierto y reproducible** (PrevCargaDESSEM 3.0, OpenSTEF). Es una presión de transparencia que Brasil ya resolvió y Chile no.
8. **Datos abiertos de pronóstico archivado vs. real** (Fingrid, RTE eCO2mix, Elia, ENTSO-E y EIA-930). Lo del Coordinador existe por norma, pero hay que reconstruirlo.

---

## Parte 4. Huecos comunes = oportunidad

- **Casi nadie publica intervalos calibrados.** AEMO los obtiene escalando el POE50, no con incertidumbre condicional al clima. **H8 es diferenciador incluso a nivel mundial.**
- **Sesgo persistente y autocorrelado** en los TSO (DE-LU), sub-pronóstico de peaks extremos (AEMO QLD), sobrestimación sistemática (PJM, MPE +0,7 %) y peaks adelantados (PJM). **Un corrector en línea de errores (H4/H5) tiene respaldo empírico.**
- **Días extremos:** todos fallan en olas de calor y frío (CAISO 4,55 %, MISO 5,26 % en peaks, NYISO 4,82 % en los peores días, RTE varios GW). Es lo mismo que en Chile (feriado + frío, mayo de 2026). **Hay que medir aparte el desempeño en la cola.**
- **Ajuste manual opaco** (AEMO, CAISO, ONS histórico). Un modelo automático, auditable y con compuerta es una ventaja de gobernanza.
- **PV distribuido y baterías como cambio estructural**: casi ningún operador lo resolvió bien (AEMO es el más avanzado y aún sufre). **H3 apunta justo aquí.**
- **Evaluación por skill vs. ingenuo, casi inexistente** en los reportes de operadores. Solo EnergyBench la hace, y revela que operadores grandes (Elia, DE-LU) apenas superan al ingenuo semanal.

---

## Parte 5. Propuesta para la COMPARACIÓN FINAL del proyecto

**Principio:** comparar **skill**, no MAPE crudo. Para cada sistema *s*, con el mismo período, la misma compuerta y la misma métrica:

`skill_s = 1 − MAE(pronóstico) / MAE(ingenuo estacional semanal con la misma compuerta)`

Es la normalización de EnergyBench: el pronóstico ingenuo semanal no usa información posterior a la compuerta y absorbe la dificultad intrínseca de cada sistema (ciclos, volatilidad).

**Niveles de comparación (de más a menos honesto):**

1. **Contra el Coordinador, el mismo día y la misma hora (principal):**
   - MAE, MAPE, RMSE y sesgo por hora y por mes;
   - **win rate horario y diario**;
   - test de Diebold-Mariano con bloques por día;
   - % de horas con error > 5 % (indicador tipo XM);
   - error en la **hora y magnitud del peak** (estilo Yes Energy);
   - para la versión probabilística: cobertura de los intervalos y pinball/CRPS frente al oficial convertido en distribución con sus residuos históricos.
   - Reportar por separado las versiones **independiente** y **con el oficial como experto** (H5).
2. **Skill relativo internacional (contexto, no ranking):**
   - **Europa:** calcular nosotros el skill vs. ingenuo de RTE, REE, Elia, DE-LU y Fingrid con los datos de ENTSO-E (pronóstico DA A65 + carga real), en el mismo período del backtest. EnergyBench sirve de control cruzado para octubre de 2026 (FR 0,31; NL 0,62; BE 0,83; DE-LU 0,85).
   - **EE. UU.:** EIA-930 publica el pronóstico day-ahead de demanda de cada BA (código DF) junto a la demanda real (https://www.eia.gov/electricity/930-content/about.html; **parcial**). Eso permite calcular el skill de ERCOT, PJM, CAISO, MISO y NYISO con un solo método. **Ojo:** la hora de emisión del DF varía por BA y no está estandarizada, así que hay que marcarlo como "compuerta no verificada".
   - **Brasil:** cuando entre en operación PrevCargaDESSEM 3.0 (febrero de 2027), y si sus salidas son públicas, es el comparador regional más parecido (demanda derivada de la generación, MMGD creciente).
   - Presentar **el skill de Chile-oficial y de Chile-nuestro dentro de esa distribución internacional**. La frase honesta es "el oficial chileno tiene skill X, comparable a Y; nuestro modelo lo lleva a Z", no "tenemos menor MAPE que PJM".
3. **Controles de honestidad obligatorios:**
   - misma compuerta y misma corrida meteorológica archivada (H2);
   - la **misma versión de la demanda real** para ambos, con un análisis de sensibilidad a la revisión provisoria → definitiva;
   - período fuera de muestra **fijado antes** de mirar resultados, con al menos 12 meses para cubrir las dos estaciones;
   - mostrar los meses en que perdemos;
   - no elegir episodios (el anti-patrón de los proveedores);
   - declarar la ventaja informativa del Coordinador (proyecciones de clientes) y, si aplica, la nuestra (fuentes meteorológicas múltiples);
   - intervalos bootstrap por día para todas las diferencias.

---

## Qué cambia en el plan

1. **B.2, tabla "Qué existe hoy":** agregar las filas **ONS / PrevCargaDESSEM** (código abierto, 3.0 desde febrero de 2027, desvío de 2,13 % → 1,53 % en prueba), **AEMO** (PV en techos vía ASEFS2; POE por factor de escala) y **NESO** (ML probabilístico en despliegue; métrica 1B de 600–985 MW, "below standard"). Corregir la idea de una "plataforma NESO–OCF de demanda": OCF trabaja demanda con NGED y solar con NESO (**matiza la premisa**).
2. **B.2, fila de modelos fundacionales:** cambiar "≤ 10 %" por "entre −13 % y +4 % según EnergyBench, octubre de 2026" (**matiza el PLAN**). Mantener la frase de que el operador solo es fuerte en Francia (**verificado**: FR 0,31 vs. 0,62–0,85).
3. **H1:** el marcador incluye **skill vs. ingenuo semanal con compuerta**, **win rate**, **% de horas con error > 5 %** y **timing del peak**. Se agrega un **benchmark internacional de skill** con ENTSO-E y EIA-930 (nueva tarea de datos en B.4).
4. **H3:** adoptar explícitamente el diseño de **ASEFS2**: PV detrás del medidor = capacidad por comuna (SEC/CNE) × irradiancia de varios NWP, calibrada si se consiguen sistemas de muestra.
5. **H5:** incluir **varias fuentes meteorológicas como expertos separados** (patrón Amperon/BigDEAL) y el **corrector autorregresivo de errores del oficial** (respaldo de Möbius et al., 2023).
6. **H6/H9:** incorporar el enfoque **nivel diario × perfil normalizado + similaridad para días especiales** (PrevCargaDESSEM) y la tipología fina de días especiales de REE (Cancelo y Espasa) como línea base de H9.
7. **H8:** documentar que el estándar de la industria (AEMO) es un **POE escalado**. Nuestro intervalo condicional y conformal debe compararse contra esa línea base (oficial + cuantiles empíricos de sus residuos) y no solo contra la nada. Usar OpenSTEF (XGBoost multi-cuantil + calibración isotónica) como línea base probabilística.
8. **Nuevo riesgo:** el Coordinador podría adoptar un modelo tipo ONS 3.0 (abierto, con MMGD). El rival mejora (ya lo dice B.1.1); el marcador debe versionar el "oficial" por período.
