# 05 · Particularidades del SEN que afectan el pronóstico de demanda

Investigación hecha el 2026-12-13, solo con lectura de documentos y web. Cada afirmación lleva su fuente y uno de tres estados:
- **verificado:** lo leí en la fuente primaria o en un documento oficial;
- **no verificado:** viene de prensa o de una fuente secundaria, o es una inferencia mía;
- **contradice el PLAN:** corrige algo escrito en `PLAN.md` (B.1.3, B.1.4, B.4.3, B.5).

---

## 1. ¿La "demanda real" del Coordinador incluye la carga de las baterías?

### 1.1 La definición oficial escrita

| Afirmación | Fuente | Estado |
|---|---|---|
| El reporte del pronóstico centralizado define la **"Estimación de demanda agregada real"** como "una aproximación de los MWh que consumen los clientes libres y regulados", y dice que "corresponde a la **generación bruta de todas las centrales del sistema** informada a través de la plataforma Operación Real (OpReal) **menos los flujos en diversas subestaciones del país**". | Reporte Pronóstico Centralizado de Demanda, agosto 2025, p. 2. https://www.coordinador.cl/wp-content/uploads/2025/09/Reporte_mensual_demanda_Ago.pdf (leído 2026-12-13) | **verificado** |
| La definición no menciona almacenamiento, baterías, retiros de BESS, consumos propios ni pérdidas. No dice qué "flujos en subestaciones" se restan. | Mismo documento | **verificado** (la omisión) |
| El pronóstico oficial se basa en el art. 77 del DS 125/2019 ("proyección centralizada de demanda de Clientes Libres y Regulados") y el art. 83 (índices de desviación). | Mismo documento; DS 125 https://www.bcn.cl/leychile/navegar?idNorma=1140253 | **verificado** |
| El DS 125 permite que los sistemas de almacenamiento hagan retiros para almacenar energía, y esos retiros no pagan cargos de cliente final. | Resultado de búsqueda sobre el DS 125, arts. 91, 95 y 97 (no leí el texto completo) | **no verificado** |

**Conclusión sobre la definición:** si la demanda se calcula como generación bruta menos algunos flujos, la energía solar que carga una batería ya está contada como generación. Cuando la batería descarga, esa energía vuelve a contarse como generación de la central BESS. Si el Coordinador no resta explícitamente los retiros de las BESS, la carga queda dentro de la "demanda real". Ningún documento lo dice de forma explícita: es una **inferencia**.

### 1.2 Evidencia indirecta (fuerte)

| Hecho | Fuente | Estado |
|---|---|---|
| Según el informe mensual de operación del CEN (junio 2026), el máximo de **demanda horaria** de junio de 2026 fue el **miércoles 10 de junio a las 13:00**: 14.157,5 MWh/h, **+17,2 % interanual**. Las ventas de energía del mes crecieron solo +4,0 %. | Reporte Minero, 04-08-2026, citando el informe mensual del CEN. https://www.reporteminero.cl/noticia/noticias/2026/08/capacidad-instalada-sen-40400-mw-baterias-bess-2026 | **no verificado** (prensa que cita al CEN) |
| Máximo de demanda horaria de julio de 2026: **lunes 6 de julio a las 13:00**, 13.994,8 MWh/h (+16,0 %). Las ventas de energía crecieron +2,0 %. | Reporte Minero, 25-08-2026. https://www.reporteminero.cl/noticia/noticias/2026/08/coordinador-electrico-nacional-informe-julio-2026-bess-capacidad-instalada | **no verificado** |
| El boletín de Generadoras de Chile (agosto 2026, datos SPEC/CEN) informa un "Peak demanda" de **17.627 MW el 28 de agosto a las 11:00**. | https://generadoras.cl/wp-content/uploads/2026/10/Boletinpdf_agosto.pdf, p. 4 | **verificado** (el número del boletín; su definición de "demanda" no está escrita, el glosario de la p. 14 solo dice "valor máximo de generación/demanda") |
| La UMC del Coordinador observa que las baterías "concentraron sus retiros (carga) durante el bloque solar" y descargan después de la puesta de sol. | Resumen de búsqueda sobre el Informe Semestral UMC (no leí el informe) | **no verificado** |
| En la simulación 2027 del estudio de horas punta (CNE/Ohmio), la "Demanda simulada" y la "BESS carga" aparecen como **series separadas**, y la carga llega a ~4–5 GW al mediodía. | ITP CNE, septiembre 2026, figs. 10 y 13, pp. 46–48. https://www.cne.cl/wp-content/uploads/2026/09/ITP-Metodologia-para-la-determinacion-del-periodo-de-control-de-punta-en-el-SEN.pdf | **verificado** (eso es el modelo de la CNE, no la estadística operativa del CEN) |

**Lectura:** en el SEN el máximo de invierno siempre ocurría en la tarde-noche. Un máximo de invierno a las 13:00 que crece 16–17 % en un año, mientras la energía vendida crece 2–4 %, solo se explica si la métrica de "demanda" del informe de operación incluye la carga de las BESS. Eso pasa en las estadísticas de operación. **No está demostrado para la serie `demanda_sistema_real` del pronóstico centralizado**, que se calcula de otra forma (generación bruta menos flujos). El PLAN da como máximo horario de 2025 12.397,5 MWh/h. Con los +16–17 % de arriba, el máximo de 2025 en la métrica del informe de operación habría sido ~12.070–12.080. Las dos métricas probablemente no son la misma serie.

**Estado de la pregunta crítica:** **no verificado. La evidencia indirecta apunta a que sí** (al menos en las estadísticas de operación del CEN). Hay que resolverlo con datos el primer día (ver §8).

### 1.3 Capacidad de baterías (BESS) por mes

No encontré una serie mensual oficial y continua 2022–2026 en un solo archivo. Estos son puntos con fuente; cada fuente usa criterios distintos (operación comercial, pruebas, neta o bruta):

| Fecha del dato | MW en operación | MWh | Otros | Fuente | Estado |
|---|---|---|---|---|---|
| may-2024 | 404 | 1.602 | "neta instalada en operación" | Min. Energía, Reporte de Proyectos mayo 2024. https://energia.gob.cl/sites/default/files/documentos/reporte_de_proyectos_-_mayo_2024.pdf | no verificado (resumen de búsqueda) |
| jul-2024 | 738 | — | "instalados o en puesta en servicio" | CNE, Reporte Ciudadano ago-2024. https://www.cne.cl/wp-content/uploads/2024/08/RCiudadano_v202408.pdf | no verificado |
| sep-2024 | 477 | — | 400 MW en pruebas, 1.949 MW en construcción | DF, citando a Generadoras. https://www.df.cl/aniversario-36-anos/los-protagonistas-de-la-revolucion-del-almacenamiento-de-energia-en-el-pais | no verificado |
| dic-2025 | 1.575 | 6.384 | ACERA | Energía Estratégica. https://www.energiaestrategica.com/es/notes/chile-duplica-su-almacenamiento-operativo-en-2026-mientras-la-cartera-de-proyectos-ya-roza-los-40-gw | no verificado |
| dic-2025 | 1.896 | 7.644 | 462 MW en pruebas, 6.902 MW en construcción (Generadoras) | Revista EI, 03-02-2026. https://www.revistaei.cl/boletin-generadoras-de-chile-72-de-la-generacion-electrica-nacional-proviene-de-fuentes-renovables/ | no verificado |
| may-2026 | ~2.000 | — | 2,4 GW en pruebas, 5,7 GW en construcción (ACERA) | Reporte Minero, jun-2026. https://www.reporteminero.cl/noticia/noticias/2026/06/acera-renovables-almacenamiento-generacion-electrica-chile-2026 | no verificado |
| ago-2026 | 3.116 | 13.522 | 2.686 MW en pruebas (ACERA) | Energía Estratégica (misma nota de arriba) | no verificado |
| ago-2026 | 3.510 | 16.002 | 2.113 MW (9.176 MWh) en pruebas; 5.134 MW (22.004 MWh) en construcción; por región: Antofagasta 1.960 MW en operación | Boletín Generadoras ago-2026, p. 6 | **verificado** |
| oct-2026 | 3.672 | 17.202 | 4.837 MW en construcción (ACERA) | Reporte Minero, dic-2026. https://www.reporteminero.cl/noticia/energias-limpias/2026/12/chile-generacion-energias-renovables-acera-octubre-2026 | no verificado (coincide con el PLAN) |

- **Patrón de operación:** cargan en el bloque solar y descargan en la tarde-noche (UMC, no verificado). Según la prensa, "cerca del 20 % de la demanda a las 20:00" sale de baterías (https://www.redimin.cl/las-baterias-ya-abastecen-cerca-del-20-de-la-demanda-electrica-de-chile-a-las-ocho-de-la-noche, no verificado). Según el Coordinador, las baterías "están moviendo prácticamente la misma cantidad de energía que los embalses" (https://www.colbun.cl/corporativo/sala-de-prensa/noticias-y-comunicados/detalle/2026/08/31/..., no verificado).
- **Fuente recomendada para la serie propia:** construirla desde los datos del Coordinador (Infotécnica, con fecha de entrada en operación y en pruebas de cada BESS, más generación e inyección horaria por central y retiros por barra de las BESS). Es la única forma de tener MW, MWh y energía cargada por hora, con la misma definición que la demanda. Las cifras de ACERA, Generadoras y el Ministerio sirven solo para validar.
- 2022–2023: no encontré cifras confiables. Eran de decenas de MW, irrelevantes frente a la demanda (no verificado).

---

## 2. Solar distribuido (net billing / Ley 20.571) y PMGD

| Afirmación | Fuente | Estado |
|---|---|---|
| Potencia **acumulada inscrita en la SEC (trámite TE4) a octubre de 2026: 563.087 kW (563,1 MW), +36 % anual**; 46.548 instalaciones (+28 %). En octubre de 2026 se inscribieron 14.674 kW. | CNE, Reporte Mensual ERNC nov-2026 (Vol. 123), p. 9. https://www.cne.cl/wp-content/uploads/2026/11/RMensual_ERNC_v202611.pdf | **verificado** |
| Inscripción mensual oct-2025 → oct-2026 (kW): 9.446; 10.548; 20.391; 14.668; 6.411; 13.605; 11.150; 10.332; 11.191; 16.239; 8.509; 10.683; 14.674. | Mismo documento, p. 9 (gráfico) | **verificado** |
| Acumulado por región a oct-2026 (kW): RM 166.212; Maule 68.204; O'Higgins 64.857; Valparaíso 84.719; Coquimbo 33.633; Biobío 30.534; Los Lagos 27.435; Ñuble 26.592; Los Ríos 18.167; Araucanía 17.069; Atacama 7.794; Antofagasta 6.292; Arica 4.888; Tarapacá 4.874; Aysén 934; Magallanes 882. | Mismo documento, p. 9 | **verificado** |
| El PLAN dice 466,7 MW en abril de 2026 (+42 % en 12 meses). Es coherente con 563 MW en octubre de 2026 (+36 %). | PLAN B.1.4 vs. CNE | **verificado (coherente)** |

**Formato y frecuencia:**
- La CNE publica un PDF **mensual** (Reporte Mensual ERNC) con fuente SEC y datos de Energía Abierta: inscripción **mensual nacional** de los últimos 13 meses y un **corte acumulado por región** del mes. No trae serie mensual por región. Para armarla hay que descargar el reporte de cada mes (hay desde 2016; `RMensual_ERNC_vAAAAMM.pdf`) o encontrar el dataset en energiaabierta.cl (**no verificado**: no encontré el endpoint).
- El título dice "instalaciones **residenciales** inscritas", pero el texto habla de "todo sistema" que se acoja a la ley. Hay que confirmar si incluye instalaciones comerciales (**no verificado**).
- Es potencia **inscrita** (TE4), no conectada ni generada. Hay desfase entre inscripción y conexión (no verificado).
- **PMGD** (≤ 9 MW, inyectan a la red de distribución): sí están en la Infotécnica del Coordinador y su generación se mide. Si la "demanda real" se calcula desde la generación bruta de todas las centrales informadas en OpReal, los PMGD **probablemente** sí suman a la demanda, a diferencia del net billing (**no verificado**). La CNE (Reporte Ciudadano feb-2024) informa 2.994 MW de pequeños medios de generación, ~8 % de la capacidad (https://www.cne.cl/wp-content/uploads/2024/04/RCiudadano_v202404.pdf, no verificado).

---

## 3. Horas punta (período de control de punta)

### 3.1 La regla base

| Afirmación | Fuente | Estado |
|---|---|---|
| Horas de punta: de 18:00 a 22:00, de abril a septiembre, **sin contar sábados, domingos ni festivos**. La fija el Ministerio en el decreto de precios de nudo de corto plazo (PNCP), sobre la base de un informe técnico de la CNE. | Res. Ex. CNE 399/2024 (ITD jul-2024) y DS 1T/2025, citados en el Informe Final Ohmio, pp. 12, 15–16. https://www.cne.cl/wp-content/uploads/2026/09/Informe-Final-Estudio-periodo-de-control-de-punta-1.pdf | **verificado** |
| Para los subsistemas Centro Norte y Sur. En Aysén y Magallanes el período era distinto: 17 a 22 h, y abril no era mes de punta. | Res. 399/2024 (Ohmio p. 16); energia.gob.cl/node/20356 | **verificado** |
| En el estudio, el bloque se trata como 18:00–21:59 hora local. | Ohmio p. 146; ITP p. 48 | **verificado** |
| El art. 63 bis del DS 62 (agregado por el DS 70/2023) obliga a la CNE a revisar el período al menos cada 4 años. | Ohmio p. 14; ITP p. 5 | **verificado** |

### 3.2 Tabla año a año (reutilizable → `data/reference/horas_punta.csv`)

| Año | Meses con control (lun–vie no festivos, 18–22 h) | Excepción y norma | Estado |
|---|---|---|---|
| 2018 | abr–sep | Ninguna encontrada | no verificado (regla histórica según CNE: "históricamente 18–22 h entre abril y septiembre") |
| 2019 | abr–sep | Ninguna encontrada | no verificado |
| **2020** | **solo jun–jul** | Se excluyeron abril y mayo (anuncio del 08-04-2020; DS 104/2020 modifica el DS 2T/2020) y **también agosto y septiembre** (anuncio del 31-07-2020). | **verificado** (comunicados oficiales): https://energia.gob.cl/node/20356 ; https://www.cne.cl/prensa/prensa-2020/07-julio/ministerio-de-energia-elimina-medicion-de-horas-de-punta-en-agosto-y-septiembre — **contradice el PLAN** (el PLAN dice solo abril y mayo) |
| 2021 | solo jun–jul | Suspensión de abril, mayo, agosto y septiembre (anuncio del 09-03-2021; decreto en toma de razón, número no encontrado) | **verificado** (anuncio): https://energia.gob.cl/node/21385 |
| 2022 | abr–sep | Ninguna encontrada | no verificado |
| 2023 | abr–sep | Ninguna encontrada. Ohmio simula 2023 con abril–septiembre. | no verificado |
| 2024 | abr–sep | Res. Ex. CNE 399/2024 | verificado (Ohmio p. 16) |
| 2025 | abr–sep | DS 1T/2025 | verificado (Ohmio p. 15) |
| **2026** | **abr–ago** | Se excluye septiembre de 2026: **DS 13T/2026** (19-08-2026, publicado en el D.O. el 05-09-2026) modifica el DS 4T/2026, según la Res. Ex. CNE 436/2026 (18-08-2026). | **verificado**: https://www.diariooficial.interior.gob.cl/publicaciones/2026/09/05/44543/01/2866512.pdf |
| 2027 | **por definir** | Ver §3.3 | — |

**Notas para modelar:**
- El DS 13T se publicó el **5 de septiembre de 2026**, con septiembre ya iniciado, y fue anunciado el 18 de agosto (Emol: https://www.emol.com/noticias/Economia/2026/08/18/1208835/gobierno-elimina-horario-punta-septiembre.html). Los clientes probablemente cambiaron su conducta desde el 1 de septiembre. Conviene una variable "punta anunciada" además de "punta legal".
- 2020 y 2021 coinciden con la pandemia: el efecto punta se confunde con los confinamientos.
- La punta se mide en hora **local** de reloj. En abril y septiembre conviven con el cambio de hora (§4).

### 3.3 Estudio CNE de septiembre de 2026 (redefinir la punta)

| Afirmación | Fuente | Estado |
|---|---|---|
| La CNE aprobó el ITP "Metodología para la Determinación del Período de Control de Punta en el SEN" con la **Res. Ex. 513 del 17-09-2026**. Se basa en un estudio de Ohmio Energía (contrato aprobado por la Res. Ex. 428 del 22-07-2025). | ITP p. 4; https://www.cne.cl/wp-content/uploads/2026/09/Resolucion-Exenta-513-2026.pdf | **verificado** |
| La metodología: simula la operación (2 años históricos y el año a fijar, con 125 escenarios de estrés más uno base). Calcula LOLP, EENS y margen por hora y arma un SCORE (0,5·LOLP + 0,4·EENS normalizada + 0,1·margen, con γ = 1,2). Corrige la "endogeneidad" del bloque vigente. Evalúa ventanas continuas de 2–4 horas (β = 0,5), elige meses consecutivos (máximo 6) y usa la **misma ventana horaria en todos los meses**. | ITP pp. 39–42 | **verificado** |
| La propuesta del consultor para **2027**: el análisis de varios años concentra el riesgo "entre mayo y septiembre", 18:00–22:00. En la propuesta de la sección 6.4 se compara "abril–septiembre vigente" con "**mayo–septiembre** propuesto". Pero el algoritmo aplicado **solo a 2027** da "**mayo a agosto entre las 18 y las 22 hrs**" (§6.2.3). | Informe Final Ohmio, pp. 144–146 | **verificado** (el texto es internamente inconsistente: mayo–sep vs. mayo–ago) |
| Excluir abril reduce el indicador de los 52 máximos de clientes libres en −2,14 % (2023) y −0,99 % (2024). | Ohmio p. 146, Tabla 24 | **verificado** |
| El consultor recomienda que el período dure al menos 2 años (idealmente 3 o más). | Ohmio p. 145, Tabla 23 | **verificado** |
| Plazo de observaciones: 17-10-2026, ampliado al **29-10-2026** por el Of. Ord. CNE 971/2026, a pedido de Generadoras de Chile y del Consejo Minero. | https://www.cne.cl/wp-content/uploads/2026/10/Oficio-Ordinario-971-2026.pdf | **verificado** |
| **Desde cuándo:** según el art. 63 bis, el período se fija en el informe técnico definitivo PNCP del 2.º semestre y rige para los decretos del año siguiente. La CNE puede modificarlo en el ITD del 1.er semestre (enero, decreto vigente desde el 1 de abril). Al 2026-12-13 **no encontré el informe definitivo** ni el período fijado para 2027. | ITP pp. 5–6; búsqueda sin resultados | **no verificado** (pendiente) |

**Escenarios para 2027:** (a) se mantiene abril–septiembre; (b) **mayo–septiembre** 18–22 h, que es la propuesta textual del consultor; (c) mayo–agosto. La decisión debería aparecer en el ITD PNCP de enero de 2027 y en el decreto que rige desde el 1 de abril de 2027. Hay que revisarlo en ese momento.

---

## 4. Cambio de hora en Chile continental (America/Santiago)

**Regla:** el cambio ocurre el **sábado a las 24:00** hora continental, es decir, el **domingo** en la base tz. Fin del horario de verano: domingo ≥ 2 de abril, a las 03:00 UTC, cuando el reloj vuelve de 00:00 a 23:00 del sábado. Inicio: domingo ≥ 2 de septiembre, a las 04:00 UTC, cuando el reloj salta de 24:00 a 01:00. Hasta 2018, los domingos ≥ 9 de mayo y ≥ 9 de agosto.

- **Fuente:** tzdb `southamerica`, reglas `Rule Chile` (https://raw.githubusercontent.com/eggert/tz/main/southamerica, leído 2026-12-13). Allí se citan el **Decreto 1286/2018** (publicado el 23-11-2018), el **Decreto 224/2022** (publicado el 13-08-2022, posterga el inicio de 2022 al 11 de septiembre por el plebiscito del 4 de septiembre) y el **Decreto 98/2026**, que rige hasta el otoño de 2029. **verificado** (en tzdb).
- **Decreto 98/2026** (Interior), publicado en el D.O. el 02-07-2026: primer adelanto el sábado 5-09-2026 a las 24:00, término el sábado 3-04-2027. Aysén y Magallanes mantienen su horario. Fuentes: https://www.diariooficial.interior.gob.cl/publicaciones/2026/07/02/44489-B/01/2833942.pdf y prensa (Chilevisión, El Desconcierto). **verificado** en tzdb; en el D.O., **no verificado** (no leí el PDF).

| Año | Fin del horario de verano (atrasa 1 h): noche del sábado → domingo | Día de 25 h (domingo) | Inicio del horario de verano (adelanta 1 h): noche del sábado → domingo | Día de 23 h (domingo) | Norma |
|---|---|---|---|---|---|
| 2018 | sáb 12-05 24:00 | **13-05-2018** | sáb 11-08 24:00 | **12-08-2018** | régimen 2016–2018 |
| 2019 | sáb 06-04 | **07-04-2019** | sáb 07-09 | **08-09-2019** | D. 1286/2018 |
| 2020 | sáb 04-04 | **05-04-2020** | sáb 05-09 | **06-09-2020** | D. 1286/2018 |
| 2021 | sáb 03-04 | **04-04-2021** | sáb 04-09 | **05-09-2021** | D. 1286/2018 |
| 2022 | sáb 02-04 | **03-04-2022** | sáb 10-09 | **11-09-2022** (postergado) | D. 224/2022 |
| 2023 | sáb 01-04 | **02-04-2023** | sáb 02-09 | **03-09-2023** | |
| 2024 | sáb 06-04 | **07-04-2024** | sáb 07-09 | **08-09-2024** | |
| 2025 | sáb 05-04 | **06-04-2025** | sáb 06-09 | **07-09-2025** | |
| 2026 | sáb 04-04 | **05-04-2026** | sáb 05-09 | **06-09-2026** | D. 98/2026 (desde sep) |
| 2027 | sáb 03-04 | **04-04-2027** | sáb 04-09 | **05-09-2027** | D. 98/2026 |
| 2028 | sáb 01-04 | **02-04-2028** | sáb 02-09 | **03-09-2028** | D. 98/2026 |
| 2029 | sáb 07-04 | **08-04-2029** | — (el decreto termina) | — | D. 98/2026 |

Estado: las fechas se calcularon desde las reglas de tzdb (**verificado**). Para 2026 y 2027 coinciden con la prensa sobre el D. 98/2026 (**verificado**).

**Implicancias:**
1. En la "hora 1 a 24" del Coordinador, el domingo de abril tiene 25 horas y el de septiembre 23. Hay que confirmar cómo publica el Coordinador esas horas (¿repite la hora 24? ¿hay una "hora 25"?). Queda pendiente (PLAN B.5 punto 1).
2. Windows no trae tzdata: en Python hay que instalar el paquete `tzdata` para que `zoneinfo` funcione. Hay que fijar su versión ≥ 2026b (la que incluye el D. 98/2026; la versión exacta **no está verificada**).
3. La punta de abril (18–22 h local) cambia de posición solar después del primer fin de semana de abril.

---

## 5. Feriados 2018–2027

### 5.1 ¿Está bien la librería `holidays` (país CL)?

Revisé el código fuente de `vacanza/holidays`, rama dev, `holidays/countries/chile.py` (https://raw.githubusercontent.com/vacanza/holidays/dev/holidays/countries/chile.py, leído 2026-12-13):

| Aspecto | Qué hace la librería | Estado |
|---|---|---|
| Feriados fijos y móviles (San Pedro y San Pablo, 12 de octubre, Iglesias Evangélicas, 17 y 20 de septiembre, Pueblos Indígenas según el solsticio desde 2022, 21-06 en 2021) | Implementados con reglas de traslado | **verificado** (código) |
| Feriados especiales 2018–2027 | Solo **16-09-2022**. Tiene censos de 2002 y 2017, pero no de 2018 en adelante. | **verificado** |
| 2 de enero cuando el 1 de enero cae domingo (2023) | No lo confirmé en el extracto del código. Validar con un test. | **no verificado** |
| **Elecciones y plebiscitos** | **No los maneja** | **verificado** → hay que agregarlos a mano |
| Regionales | Solo Arica y Parinacota (7 de junio, desde 2013) y Ñuble (20 de agosto, Chillán y Chillán Viejo, desde 2014) | **verificado** |
| 2026 y 2027 | Mi cálculo con las mismas reglas coincide día a día con feriados.cl 2026 (https://www.feriados.cl/) y 2027 (https://feriados.cl/2027.php) | **verificado** |

**Veredicto:** sirve para los feriados legales. **Faltan las elecciones**, que son feriado legal, casi siempre en domingo y en general irrenunciables para el comercio, así que cierra el retail. También faltan las marcas de "feriado irrenunciable" y los eventos no legales (estallido social, Fiestas Patrias ampliadas de facto). Hay que fijar la versión de la librería y tener un test contra la tabla de abajo.

### 5.2 Tabla de feriados nacionales (reutilizable → `data/reference/feriados_cl.csv`)

Generada con las reglas legales (Leyes 2.977, 19.668, 19.973, 20.148, 20.299, 20.983, 21.357, etc.). 2026 y 2027 están validados contra feriados.cl; 2022-09-16 contra el código de `holidays`; 2023-01-02 contra prensa. **El resto está calculado por reglas (no verificado fuente por fuente).** (i) = irrenunciable (1-ene, 1-may, 18-sep, 19-sep, 25-dic).

| Año | Feriados (dd-mm día) |
|---|---|
| 2018 | 01-01 lun(i); 30-03 vie; 31-03 sáb; 01-05 mar(i); 21-05 lun; 02-07 lun (San Pedro); 16-07 lun; 15-08 mié; **17-09 lun**; 18-09 mar(i); 19-09 mié(i); 15-10 lun; 01-11 jue; **02-11 vie** (Evangélicas); 08-12 sáb; 25-12 mar(i) |
| 2019 | 01-01 mar(i); 19-04 vie; 20-04 sáb; 01-05 mié(i); 21-05 mar; 29-06 sáb; 16-07 mar; 15-08 jue; 18-09 mié(i); 19-09 jue(i); **20-09 vie**; 12-10 sáb; 31-10 jue; 01-11 vie; 08-12 dom; 25-12 mié(i) |
| 2020 | 01-01 mié(i); 10-04 vie; 11-04 sáb; 01-05 vie(i); 21-05 jue; 29-06 lun; 16-07 jue; 15-08 sáb; 18-09 vie(i); 19-09 sáb(i); 12-10 lun; 31-10 sáb; 01-11 dom; 08-12 mar; 25-12 vie(i) |
| 2021 | 01-01 vie(i); 02-04 vie; 03-04 sáb; 01-05 sáb(i); 21-05 vie; **21-06 lun** (Pueblos Indígenas, primer año); 28-06 lun; 16-07 vie; 15-08 dom; **17-09 vie**; 18-09 sáb(i); 19-09 dom(i); 11-10 lun; 31-10 dom; 01-11 lun; 08-12 mié; 25-12 sáb(i) |
| 2022 | 01-01 sáb(i); 15-04 vie; 16-04 sáb; 01-05 dom(i); 21-05 sáb; 21-06 mar; 27-06 lun; 16-07 sáb; 15-08 lun; **16-09 vie** (especial); 18-09 dom(i); 19-09 lun(i); 10-10 lun; 31-10 lun; 01-11 mar; 08-12 jue; 25-12 dom(i) |
| 2023 | 01-01 dom(i); **02-01 lun** (Ley 20.983; no irrenunciable); 07-04 vie; 08-04 sáb; 01-05 lun(i); 21-05 dom; 21-06 mié; 26-06 lun; 16-07 dom; 15-08 mar; 18-09 lun(i); 19-09 mar(i); 09-10 lun; **27-10 vie** (Evangélicas); 01-11 mié; 08-12 vie; 25-12 lun(i) |
| 2024 | 01-01 lun(i); 29-03 vie; 30-03 sáb; 01-05 mié(i); 21-05 mar; **20-06 jue**; 29-06 sáb; 16-07 mar; 15-08 jue; 18-09 mié(i); 19-09 jue(i); **20-09 vie**; 12-10 sáb; 31-10 jue; 01-11 vie; 08-12 dom; 25-12 mié(i) |
| 2025 | 01-01 mié(i); 18-04 vie; 19-04 sáb; 01-05 jue(i); 21-05 mié; **20-06 vie**; 29-06 dom; 16-07 mié; 15-08 vie; 18-09 jue(i); 19-09 vie(i); 12-10 dom; 31-10 vie; 01-11 sáb; 08-12 lun; 25-12 jue(i) |
| 2026 | 01-01 jue(i); 03-04 vie; 04-04 sáb; 01-05 vie(i); 21-05 jue; 21-06 dom; 29-06 lun; 16-07 jue; 15-08 sáb; 18-09 vie(i); 19-09 sáb(i); 12-10 lun; 31-10 sáb; 01-11 dom; 08-12 mar; 25-12 vie(i) — **verificado** |
| 2027 | 01-01 vie(i); 26-03 vie; 27-03 sáb; 01-05 sáb(i); 21-05 vie; 21-06 lun; 28-06 lun; 16-07 vie; 15-08 dom; **17-09 vie**; 18-09 sáb(i); 19-09 dom(i); 11-10 lun; 31-10 dom; 01-11 lun; 08-12 mié; 25-12 sáb(i) — **verificado** |

Regionales todos los años: 07-06 en Arica y Parinacota (Ley 20.663) y 20-08 en Chillán y Chillán Viejo (Leyes 16.535 y 20.768). Pesan poco en el total del SEN.

### 5.3 Elecciones, plebiscitos y censos (agregar a mano)

Base legal: la Ley 18.700 declara feriado legal el día de la elección (resumen de búsqueda, **no verificado** en el texto).

| Fecha | Evento | Carácter | Estado |
|---|---|---|---|
| 25-10-2020 dom | Plebiscito nacional | feriado legal | no verificado |
| 15-05-2021 sáb y 16-05-2021 dom | Megaelección (constituyentes, municipales, gobernadores) | **ambos días feriado irrenunciable para el comercio** (Ley 21.341, D.O. 12-05-2021) | **verificado**: https://www.t13.cl/noticia/elecciones-2021/politica/diario-oficial-ley-feriado-irrenunciable-15-16-mayo-elecciones-12-05-2021 ; https://www.diariooficial.interior.gob.cl/publicaciones/2021/05/12/42952/01/1943224.pdf |
| 13-06-2021 dom | 2.ª vuelta de gobernadores | feriado legal | no verificado |
| 18-07-2021 dom | Primarias presidenciales | feriado legal | no verificado |
| 21-11-2021 dom | Elección presidencial y parlamentaria | feriado legal | no verificado |
| 19-12-2021 dom | 2.ª vuelta presidencial | feriado legal | no verificado |
| 04-09-2022 dom | Plebiscito de salida (obligatorio) | feriado legal; motivó la postergación del cambio de hora | verificado (tzdb) |
| 07-05-2023 dom | Consejeros constitucionales | feriado legal | no verificado |
| 17-12-2023 dom | Plebiscito constitucional | feriado legal | no verificado |
| 09-06-2024 dom | Primarias municipales | feriado legal | no verificado |
| 26-10-2024 sáb | Elecciones municipales y regionales, día 1 | feriado legal **no irrenunciable**; el comercio abrió | **verificado**: https://www.theclinic.cl/2024/10/24/el-sabado-es-dia-habil-y-domingo-es-feriado-no-irrenunciable-asi-funcionara-el-comercio-durante-las-elecciones-municipales-y-regionales/ ; CNC https://cnc.cl/wp-content/uploads/2024/10/14.-FUNCIONAMIENTO-COMERCIO-EN-ELECCIONES-OCTUBRE-2024-1.pdf |
| 27-10-2024 dom | Elecciones municipales y regionales, día 2 | feriado **irrenunciable para el comercio**; malls cerrados (Ley 21.693, según la prensa) | **verificado** (24horas/CNC) |
| 24-11-2024 dom | 2.ª vuelta de gobernadores | feriado legal | no verificado |
| 29-06-2025 dom | Primarias presidenciales | feriado legal | no verificado |
| 16-11-2025 dom | Elección presidencial y parlamentaria | feriado legal | no verificado |
| 14-12-2025 dom | 2.ª vuelta presidencial | feriado legal | no verificado |
| 2026–2027 | No encontré elecciones nacionales programadas | — | no verificado |
| Censo 2024 | Se hizo en varios meses, **sin feriado** censal | — | no verificado |

---

## 6. Eventos a marcar (tabla `eventos`)

| Fecha | Evento | Efecto esperado | Fuente | Estado |
|---|---|---|---|---|
| 18-10-2019 → nov-2019 | Estallido social: toques de queda, comercio cerrado | Caída de demanda comercial en la tarde-noche | — | no verificado (agregar fuente) |
| mar-2020 → oct-2021 | Pandemia: cuarentenas (Plan Paso a Paso), toque de queda | Cambio de nivel y de forma; punta suspendida (ver §3.2) | — | no verificado (fechas a precisar) |
| 05-02-2025 → | Umbral para ser cliente libre baja de 500 kW a **300 kW** (Res. Ex. MinEnergía 58 del 05-12-2024, D.O. 09-12-2024; Res. Ex. 10 del 31-01-2025). El traspaso exige aviso con 12 meses de anticipación, así que el efecto aparece desde 2026. | Migración regulado→libre (la CNE estima ~4 % del consumo en la franja de 300–500 kW) | https://www.cuatrecasas.com/es/latam/energia-infraestructura/art/umbral-minimo-potencia-conectada-cliente-regulado-libre ; https://www.diariooficial.interior.gob.cl/publicaciones/2024/12/09/44019/01/2581488.pdf | **verificado (fechas de las resoluciones, por fuente secundaria); contradice el PLAN** en la forma: no fue una ley de 2025, sino una resolución de diciembre de 2024 |
| 25-02-2025 15:16 | **Apagón total** de Arica a Los Lagos: 11.066,23 MW desconectados (100 %). Origen: intervención de ISA InterChile en la línea 2×500 kV Nueva Maitencillo–Nueva Pan de Azúcar. | Excluir el día 25 y probablemente el 26 (recuperación) | EAF 089/2025, https://www.ciperchile.cl/wp-content/uploads/EAF-089-2025.pdf ; https://uchile.cl/noticias/231269/... | **verificado** (hora y MW según el EAF citado) |
| 26-02-2025 → 19-03-2025 | Límite de transferencias en Nueva Maitencillo–Nueva Pan de Azúcar | Puede alterar la demanda *registrada* (generación menos flujos) | Resumen DF/La Tercera | no verificado |
| 16-06-2025 | Falla de la línea 500 kV Nueva Pan de Azúcar–Polpaico (InterChile) | Restricción norte–centro | CNE/DF (resumen de búsqueda) | no verificado |
| 26-06-2025 | Limitación de transmisión que redujo la demanda **registrada** en el norte (según el reporte de pronóstico de junio de 2025, citado en el PLAN) | Artefacto de medición | PLAN B.1.5 | no verificado aquí |
| 01-09-2026 → 30-09-2026 | Septiembre sin control de punta (DS 13T/2026) | Más consumo industrial de 18 a 22 h | §3.2 | **verificado** |
| 2025–2026 | Racionamientos regionales (decretos para la zona de Hualañé/Maule, dic-2025 y nov-2026) | Locales; revisar su escala | https://www.cne.cl/wp-content/uploads/2026/11/Informe-Tecnico-Decreto-de-Racionamiento-Zona-de-Hualane.pdf ; https://www.cne.cl/wp-content/uploads/2025/12/Informe-Tecnico-Decreto-de-Racionamiento.pdf | no verificado (no los leí) |
| 2024 → | Entrada masiva de BESS (cambio estructural si la carga entra en la demanda) | Joroba al mediodía y máximo a las 13:00 | §1 | no verificado |
| Tendencia | **Data centers:** el Coordinador proyecta pasar de 325 MW (2025) a ~1.200 MW (1.207 MW según algunas notas) en 2030 | Carga plana creciente, concentrada en la RM | https://www.bnamericas.com/en/opinion/data-centers-and-energy-the-new-stress-test-for-the-chilean-power-grid ; https://www.reporteminero.cl/noticia/noticias/2026/11/chile-desarrollo-data-centers-aumento-demanda-energetica | no verificado (prensa; coincide con el PLAN) |
| Tendencia | **Electromovilidad:** 641 cargadores públicos y 60.646 kW inscritos a oct-2026 (+43 % anual); electroterminales de buses en la RM: 52 terminales, 133.351 kW, 4.379 buses (jul-2026) | Carga nocturna de buses; poco peso en el total | CNE Reporte ERNC nov-2026, pp. 10–11 | **verificado** |

**Fuente para descubrir eventos:** el recurso `energia_no_suministrada` y los EAF (Estudios de Análisis de Falla) del Coordinador.

---

## 7. Clientes libres

| Afirmación | Fuente | Estado |
|---|---|---|
| Junio 2026: ventas de 7.055,3 GWh; libres 4.153,6 GWh (**58,9 %**); regulados 2.901,7 GWh (41,1 %) | Reporte Minero (informe mensual del CEN, jun-2026) | no verificado (prensa) |
| Clientes libres: 2.554 a noviembre de 2024 (de más de 7,5 millones de clientes en total) | UDLA, https://opinion.udla.cl/wp-content/uploads/sites/24/2026/09/clientes-libres.pdf | no verificado |
| PLAN: regulados 38 % en 2025 (30.465 GWh); más de 60 % libres | No encontré la fuente. Es coherente en orden de magnitud con el ~59 % libre de junio de 2026 (la participación cambia por mes) | **no verificado**; "más de 60 %" puede ser alto según el mes |
| La CNE atribuye la sobrecontratación de las distribuidoras al "masivo traspaso de clientes regulados a libres" | Sesión COSOC CNE (resumen de búsqueda) | no verificado |
| Los grupos con más peso en los 52 máximos de punta de los clientes libres: minería y canteras, ~64–66 % del indicador | Ohmio, Tabla 25, p. 148 | **verificado** |

**Mantenciones programadas de grandes clientes:** **no encontré una fuente pública sistemática.**
- `programas_de_mantenimiento` del Coordinador cubre instalaciones de generación y transmisión, no los procesos de los clientes (**no verificado**: hay que revisar el contenido real).
- La información disponible está en comunicados de las mineras, reportes trimestrales de producción (Codelco, BHP/Escondida, Antofagasta Minerals, Collahuasi) y prensa. Su cobertura es irregular.
- La alternativa práctica: detectar las caídas desde los **retiros por barra y por cliente** (con 1–2 meses de desfase) y aprender su duración (H10). Por el DS 125, los clientes libres informan sus proyecciones de consumo al Coordinador para la programación, pero no vi que eso se publique (**no verificado**).

---

## 8. Qué cambia en el plan

1. **B.1.4 punto 1 (horas punta): corregir 2020.** En 2020 rigió **solo junio y julio**, igual que en 2021 (se excluyeron abril, mayo, agosto y septiembre). Agregar **2026: abril–agosto** (DS 13T/2026, septiembre excluido). Hay que cambiar el texto "en 2020 se excluyeron abril y mayo". La tabla `horas_punta.csv` sale de §3.2 y lleva una columna `anunciado_el` además de `rige_desde`.
2. **B.1.4: estudio de la CNE.** La propuesta del consultor para 2027 es **mayo–septiembre de 18 a 22 h** (el texto también menciona mayo–agosto). Es un ITP con observaciones cerradas el 29-10-2026 y **sin decisión publicada** al 13-12-2026. El modelo debe poder cambiar de régimen en abril de 2027 y la variable no puede ser fija.
3. **B.1.4 punto 2 / B.4.1 punto 4 / B.5 punto 6 (baterías): subir la prioridad.** La definición oficial es "generación bruta (OpReal) menos flujos en subestaciones" y no excluye las BESS. Los máximos horarios de 2026 informados por el CEN ocurren a las **13:00 en pleno invierno**, con +16–17 % interanual. Hay que tratar como **hipótesis principal** que la carga de las baterías está en la demanda. Prueba concreta el día 1: (a) ver en qué hora cae el máximo diario de `demanda_sistema_real` en jun–ago de 2026 frente a 2024; (b) calcular la carga horaria de las BESS (retiros por barra de las centrales BESS, o generación BESS negativa si OpReal la informa) y ver si la "joroba" del mediodía 2024→2026 se explica con ella; (c) comparar con la "demanda máxima" del informe mensual de operación. Si se confirma, B.5.6 (dos series) pasa a ser obligatorio y la carga de las BESS se vuelve **un componente a pronosticar** (operación por precio, curtailment y SOC). El pronóstico oficial tendría que pronosticarla también, lo que puede explicar parte del aumento de su error al mediodía en 2026.
4. **B.1.3: el máximo de 2025 (12.397,5 MWh/h) no es comparable** con los "máximos de demanda horaria" del informe de operación del CEN (13.994,8 en jul-2026, 14.157,5 en jun-2026). Hay que documentar qué métrica es cada una y no mezclarlas.
5. **B.4.3 fila 20 (feriados):** `holidays` sirve como base, pero **no trae elecciones**. Agregar la tabla de §5.3 con columnas `irrenunciable_comercio` y `dia` (las elecciones de dos días de 2021 y 2024 tienen sábados con tratamiento distinto). Agregar un test que compare la librería con §5.2 y fijar la versión.
6. **B.4.3 fila 22 / B.5 punto 1 (cambio de hora):** usar la tabla de §4 como test (días de 23 y 25 horas, incluido el **11-09-2022** postergado). En Windows hay que instalar `tzdata` y fijar su versión. Confirmar en los datos cómo el Coordinador numera las horas en esos días.
7. **B.4.3 fila 24 (net billing):** la fuente es el **Reporte Mensual ERNC de la CNE** (PDF mensual, datos SEC/TE4): inscripción mensual nacional y un corte acumulado por región. No hay serie mensual por región lista: hay que armarla leyendo los PDF mes a mes o encontrar el dataset en Energía Abierta. Valor actual: **563,1 MW (oct-2026, +36 %)**. Los PMGD van aparte (Infotécnica) y probablemente sí están dentro de la demanda calculada desde la generación.
8. **B.4.3 fila 25 (baterías):** la fuente principal es la Infotécnica del Coordinador más la generación y los retiros por central. ACERA, Generadoras y el Reporte de Proyectos del Ministerio sirven para validar. Último punto: 3.672 MW / 17.202 MWh (oct-2026, ACERA). Las definiciones (operación vs. pruebas) cambian según la fuente.
9. **B.1.4, otros cambios de fondo (umbral de cliente libre):** fue la **Res. Ex. 58/2024 (D.O. 09-12-2024), ajustada por la Res. Ex. 10/2025**, no una ley de 2025. Por el aviso de 12 meses, el efecto aparece desde 2026.
10. **B.5 punto 4 (anomalías):** agregar a la tabla `eventos` el estallido social (oct–nov 2019), el límite de transferencias posterior al apagón (26-02 a 19-03-2025), la falla del 16-06-2025, septiembre de 2026 sin punta y los racionamientos zonales. El apagón (25-02-2025, 15:16, 11.066 MW desconectados) queda confirmado.
11. **Mantenciones mineras (H10):** no hay una fuente pública sistemática. H10 debe apoyarse en los retiros por barra y en la detección en línea, no en un calendario de mantenciones.
