# REVISIÓN de la ola de investigación (informes 01–11)

Revisor estadístico · 2026-12-13 · solo lectura. Leí completos los informes 01 a 11 (el 05 llegó al final y está incluido), `PLAN.md` (Proyecto B) y `SESION_ENERGIA.md` (secciones 4 y 5). No abrí fuentes web: todo lo que sigue sale de contrastar los informes entre sí y de rehacer su aritmética.

**Veredicto global: se acepta con reservas.** La investigación es buena y honesta con sus estados, pero deja cuatro bloqueos que impiden empezar a modelar tal como está el PLAN:

1. La variable objetivo cambió de definición el 7-10-2025 y ya no se publica agregada en la API viva.
2. Nadie verificó de dónde sale el histórico del pronóstico oficial "tal como se emitió en D−1".
3. La partición 2023–2024 / 2025–2026 no calza con el clima archivado ni con el quiebre de definición.
4. Los criterios de B.10 no discriminan (Plata) o no declaran su lectura (Oro).

Los cálculos de potencia del informe 06 los rehíce y están bien (SE 2,9 %, MDE 8,1 % con un año; cota ACI 2,07 puntos); sus insumos son supuestos, no mediciones.

---

## 1. Contradicciones entre informes

### 1.1 Las que cambian el diseño

| # | Tema | Informe A | Informe B | Cuál parece correcta |
|---|---|---|---|---|
| C1 | ¿Los reportes mencionan las baterías? | **02 §4**: sí. R-2025-10 dice que se quita la carga de SAE del dato real; rige desde el 7-10-2025 | **05 §1.1–1.2**: "ningún documento lo dice de forma explícita", pregunta "no verificada". **11 ficha 1 y Parte 3**: "los reportes no los mencionan" | **02**. Cita textual de fuente primaria. El 05 leyó el reporte de agosto de 2025 (anterior al cambio) y el 11 copió el PLAN |
| C2 | Cómo tratar la carga de BESS al reconstruir la demanda | **01 §8.4**: "tratando la carga de BESS (Retiro) como consumo según la definición oficial" | **02 §4**: desde el 7-10-2025 la definición la **excluye** | **02** para la serie que evalúa al oficial. La receta del 01 solo vale hasta el 6-10-2025 |
| C3 | Qué "demanda" es cada cifra en 2026 | **05 §1.2**: máximos horarios de jun y jul 2026 a las **13:00**, +16–17 % interanual (informe de operación, vía prensa) | **02 §3.5**: el reporte de pronóstico de jun-2026 trabaja con una demanda sin SAE; el peor día se explica por frío | **Ambas pueden ser ciertas**: en 2026 conviven dos series ("operación", con BESS; "programación", sin BESS). Nadie verificó cuál de las dos es la del v1 `demandasistemareal`. Es el punto más peligroso del proyecto |
| C4 | Disponibilidad de la demanda real | **06 §4.2, §8 y §9**; **02 §3–4**: razonan con `demanda_sistema_real` en versiones provisoria y definitiva | **01 §2–3**: no hay ruta viva; v1 congelado el 2026-05-13 | **01** (con evidencia de terceros). El protocolo del 06 ("versión definitiva / provisoria vigente en D+1") hay que reescribirlo |
| C5 | Hora y versión del pronóstico oficial | **02 §1.1**: se emite entre 08:00 y 09:00 de D−1; "un solo valor por fecha y hora" | **01 §2–3**: la guía 2023 dice "actualizada de forma diaria (4 am)"; el v4 "se reemite" | **Sin resolver.** Si se publica a las 04:00, o es el pronóstico de la mañana anterior cargado tarde, o no usa las proyecciones de las 08:00. Si se reemite, la API puede entregar una versión con más información que la de D−1. Ver §3c |
| C6 | Rango y nivel del MAPE oficial | **02 §3.4**: 1,3–4,3 % (2020–2026); promedio anual 2,1–2,3 % en 2020–2024 y 2,66 % en 2025 | **08 §4 y §5** y **11 ficha 1 y Parte 2**: "1,9–3,8 %", "~2,5 % anual" | **02**. Los otros repiten el PLAN |
| C7 | Clima archivado admisible | **04 §1.2–1.3**: Historical Forecast filtra; `previous_day1` filtra; solo `previous_day2` o Single Runs 00z | **08 §6.7**: test que exija clima de "*previous-runs* o *historical-forecast*". **10 §5**: "Single Runs/Previous Runs" sin la salvedad | **04**. El test del 08 dejaría pasar una fuga |
| C8 | Período con clima pronosticado | **04 §5**: fiel solo desde 2024-03-14 | **10 §5**: "cada rival con su propia validación en 2023–2024", con el mismo archivo de pronósticos | **04**. En 2023 solo existe temperatura de GFS, con un hueco dic-23/ene-24 |
| C9 | Días de 23 y 25 horas | **05 §4**: el cambio es sábado 24:00; el día anómalo es el **domingo** (07-09-2025, 05-04-2026, 06-09-2026) | **06 §8 fila 6**: da 06-09-2025, 04-04-2026 y 05-09-2026 | **05** (reglas de tzdb). El análisis de sensibilidad del 06 excluiría los días equivocados. Además, **01 §4**: la API entrega siempre 24 horas, con una hora fantasma; choca con la unidad "día con H_d = 23/24/25" del 06 y hay que resolverlo en la ingesta |
| C10 | Qué adapta el Kalman | **03 §1.3 y "Qué cambia" 1**: congela los efectos del GAM y adapta 10–20 pesos; "no usar EM" | **07 §3–4**: "el estado θ_t son los coeficientes de la base" de splines; EM como opción; Q estimada en validación | **03** (leyó el paper). El diseño del 07 tiene un estado de alta dimensión y más riesgo de sobreajuste |
| C11 | `opera` en Python y uso de R | **07 §5**: no existe port; `opera` de PyPI es otra cosa; descartar `rpy2` | **03 §2.2** y **10 F18**: "disponible en Python (no verificado)"; **10 §5**: réplicas vía `rpy2` | **07**. Decidir: reimplementar y validar contra salidas de R exportadas una vez |
| C12 | Sello del pronóstico | **09 §3.6**: commit "anterior a la medianoche del día pronosticado"; ejemplo "Fijado 14:02" | PLAN B.1.2 y **07 "Qué cambia" 7**: antes de las 08:00 de D−1 | **PLAN/07**. Un sello a las 14:02 de D−1 ya vio la corrida 06z y seis horas más de demanda |

### 1.2 Menores (corregir el texto, no cambian el diseño)

| # | Tema | Discrepancia | Correcta |
|---|---|---|---|
| m1 | Repo Crisvela67 | **10 F9**: partición "no declarada", temperatura "de ayer". **08 §2.1**: test de 365 días (~2024) en `settings.yaml`; temperatura **observada de la misma hora** | 08 (leyó el código) |
| m2 | Möbius et al. | **03 §4**: MAE −25,9 %, MSE −38,4 %, sesgo +656 MWh (2017–19). **08 §3.2**: sesgo +881 MWh (2016–19). **10 F17**: "26 % de MSE, no verificada". **11 ficha 16**: "verificado (extracto)" | 03 y 08 son compatibles (períodos distintos). El 26 % es de MAE. Citar siempre el período |
| m3 | Kazmi y Tao | **08 §3.1**: preprint leído completo. **03 §4**: solo abstract. **10 F17**: PDF ilegible | 08 |
| m4 | EnergyBench | **03 §3**: "cifras por zona solo en figuras". **11 ficha 6**: FR 0,31, NL 0,62, BE 0,83, DE-LU 0,85 "verificado". El promedio simple de esas cuatro (0,65) no da el 0,605 agregado de 03 y 08. Zonas de carga: 4 (08), 6 (03 y 10) | Sin resolver. Citar solo el agregado y "fuerte solo en Francia" |
| m5 | Hertel 2604.28149 | **03**: −27 % "verificado (Tabla 1)". **10 F12**: "no verificada (snippet)" | 03 |
| m6 | Kaljevic 2610.07232 | **03**: ISO-NE, NAU, CAISO. **10 F12**: "datasets no nombrados" | 03 |
| m7 | Ziel 2021 | Ventanas 76–1122 días (03) vs. 28–1123 (10) | Irrelevante; no citar el número |
| m8 | Reportes leídos | **02 §3.2** dice "leí 15"; §3.3 lista 19 URL; "otros 59" (= 78 − 19) y "otros 63" (= 78 − 15) en el mismo informe | Inconsistencia interna. Aclarar cuántos se leyeron de verdad |
| m9 | Formato de los PDF | **02**: capa de texto, `pdftotext`. **06 §4.1**: "leída como imagen" | Compatibles, pero la extracción automática de las 24 etiquetas horarias no está probada |
| m10 | Clientes libres | "> 60 %" (PLAN, 04, 08, 11) vs. 58,9 % en jun-2026 (**05 §7**, prensa) | Decir "~60 %, varía por mes" |
| m11 | Límite de la API | 60 consultas/hora (guía 2023) vs. una cada 3–4 s medida (**01 §1 y §4**) | Ambas ciertas; la primera es el límite **documentado**. Ver §3e |
| m12 | Chronos | **07 §6**: Chronos-3 salió el 4-12-2026. 03, 10 y 11 no lo conocen | 07 |
| m13 | Kalman en Python | **07 §4**: existe `viking-kalman` 0.1.0. **10 F18**: la referencia solo está en R | 07 |
| m14 | Horas punta 2020 | **05 §3.2**: solo junio–julio. PLAN: se excluyeron abril y mayo | 05. Además, 2026 fue abril–agosto |

### 1.3 Una coincidencia que nadie vio

El peor día de noviembre de 2025 según el oficial fue el **domingo 16** (5,34 %), atribuido a una mínima de 9 °C (02 §3.5). El 05 §5.3 registra ese domingo como la **elección presidencial y parlamentaria**. Las causas declaradas en los reportes no son una lista confiable de causas: sirven de pista, no de etiqueta.

---

## 2. Afirmaciones importantes sin fuente o "verificadas" con evidencia débil

| # | Afirmación | Informe | Por qué la evidencia es débil | Qué hacer |
|---|---|---|---|---|
| V1 | "MAPE mensual = promedio simple de todos los errores horarios" (verificado) | 02 §2 | Suma 30 y 24 números leídos de las etiquetas de un PDF, de **un solo mes**. Las dos agregaciones candidatas dan 2,32, así que la prueba no distingue entre ellas, y no dice nada sobre la serie, la versión ni el etiquetado horario | Rebajar a "consistente". La verificación real es reproducir la huella con datos (06 §4.2) |
| V2 | Toda la API viva: rutas v3/v4, campos, márgenes de estabilización, "historia desde al menos 2018", subtipo BESS "Retiro/Inyección" | 01 §1–4 | "Verificado" significa "lo dice código o un README de terceros". No se hizo ni una llamada | Día 1 con la clave: Swagger y un día por endpoint |
| V3 | "No hay demanda real agregada en la API viva" | 01 §2 | Es un hallazgo negativo, sin leer el Swagger ni el portal | No rediseñar hasta ver el Swagger; puede existir otra ruta |
| V4 | Congelamiento del v1 el 2026-05-13 | 01 §1.1 | Un issue de un proyecto externo. No se sabe si las fechas antiguas siguen sirviéndose | Probar y, si responde, descargar esa serie el primer día (son ~9 páginas) |
| V5 | Profundidad histórica del pronóstico oficial en v4 | 01 §3 | **No hay dato.** Solo "llega hasta mañana" y "se reemite" | Bloqueante: sin histórico del rival no hay backtest contra el oficial |
| V6 | "Hasta el 6-10-2025 la demanda incluía la carga de SAE; desde el 7 se excluye" | 02 §4 | Verificado para el texto de un reporte. No se sabe desde cuándo pesaba, si se recalculó hacia atrás, si el v1 cambió igual ni si el objetivo interno del pronóstico cambió el mismo día | Prueba con datos: salto del mediodía alrededor del 7-10-2025 |
| V7 | Máximos a las 13:00 con +16–17 % | 05 §1.2 | Prensa que cita al CEN; el 05 lo marca "no verificado" pero lo usa como "evidencia fuerte" | Bajar a indicio. La evidencia fuerte es la del 02 |
| V8 | Tabla de potencia (MDE 8,1 % y 5,7 %) | 06 §6 | La aritmética es correcta, pero CV = 0,45 sale "a ojo" de un mes (dic-2024), y ρ = 0,5 y VIF = 1,5 son supuestos. Con colas de 5–10 % el CV real puede ser mayor | Medir CV y ACF del error diario del oficial en B3; ρ recién en B5 |
| V9 | "Con ACI la banda 88–92 % es casi automática" | 06 §5.4 | La cota es 2,07 puntos, **mayor** que los 2 de la banda, y con retroalimentación retrasada se afloja a 2,6–2,9 (o 5,8 por hora). La garantía formal no implica caer en la banda con un año. El argumento cualitativo sí vale | Redactar "no discrimina", no "automática". Con dos años la cota baja a 1,03 |
| V10 | Horizonte 2 en días, cota de ACI con retraso, fórmula HLN | 06 §1.2, §1.3 y §5.4 | Derivaciones propias o de memoria, marcadas [NV]. El protocolo se apoya en ellas | Aceptables. Implementar con tests y no citarlas como literatura |
| V11 | "Contra un operador bueno, el modelo independiente pierde (1,58 % vs. 0,93 %)" | 08 §1, §3.3 y §5 | Mahood 2026: resumen extendido, revista poco conocida, datos con 528 fechas transpuestas. Está en el resumen ejecutivo | Quitar del resumen. EnergyBench sostiene la misma idea |
| V12 | EnergyBench como base de "el operador solo es fuerte en Francia" | 03, 08, 10, 11 | Un preprint, 32 días, 141 carreras pareadas, IC que incluyen el cero | Usarlo como contexto. No calibrar umbrales con él |
| V13 | "El oficial sobreestimó el 63 % del tiempo en agosto de 2025" | 08 §5.2 | Resumen de un buscador | No usar hasta leer el reporte |
| V14 | Regla "00z de D−1 siempre está disponible a las 08:00" | 04 §1.6 | Latencia medida un solo día; calendario de ECMWF no leído en la fuente primaria | Guardar `last_run_availability_time` desde el primer día; regla de respaldo escrita |
| V15 | Cifras de operadores (ERCOT, PJM, NYISO, MISO, NESO, ONS 2,13 → 1,53 %) | 11 Parte 2 | "Parcial": extractos, proveedores, prensa | No usarlas como vara (el 11 ya lo advierte) |
| V16 | Tabla de feriados 2018–2025 y elecciones | 05 §5.2–5.3 | Calculada por reglas; elecciones "no verificado" en su mayoría | Test contra `holidays` y revisión manual de las fechas que caen en validación y prueba |
| V17 | Ganancias esperadas del Kalman (−9 %) y de la agregación (0–10 %) para Chile | 03 §2.1 | Trasladadas de Francia y Gran Bretaña; el propio informe dice que es inferencia | Sirven como alarma de fuga (una mejora mucho mayor es sospechosa), no como efecto esperado para la potencia |

---

## 3. Riesgos para el diseño

### 3a. Particiones

**Problema.** El PLAN fija ajuste 2018–2022, validación 2023–2024 y prueba 2025–2026. Con lo investigado, eso tiene cinco defectos:

1. Solo 293 días de la validación (2024-03-14 → 2024-12-31) tienen clima pronosticado fiel, y no cubren enero a mediados de marzo. Todo lo que se elija en 2023 se elige con clima perfecto, lo que favorece a los modelos más sensibles al clima y deja intervalos angostos.
2. La prueba 2025–2026 mezcla dos definiciones de demanda (quiebre del 7-10-2025), un mes contaminado (octubre de 2025: falla en Charrúa y desfase en Ancoa hasta comienzos de noviembre), el apagón del 25-02-2025 con tres semanas de límite de transferencias, y el cambio de fuente del dato real (v1 congelado el 2026-05-13).
3. En enero–septiembre de 2025 el "real" venía cada vez más inflado al mediodía por la carga de baterías. Ganarle ahí al oficial puede ser ganarle a un artefacto de medición.
4. La prueba no está tan intacta como parece: la tabla B.1.5 del PLAN sale casi entera de reportes de dic-2024 a jun-2026, y H6, H10 y la hipótesis del mediodía se diseñaron mirando los peores días del oficial en ese período. No es fuga de datos propios, pero es diseño informado por el período de prueba.
5. Faltan los reportes oficiales de jul–nov de 2026, así que la reproducción del MAPE solo se puede hacer hasta junio de 2026.

**Esquema que recomiendo (A).** Se declara en `SINTESIS.md` y en la bitácora **antes de descargar un solo dato de demanda**.

| Tramo | Fechas | Días | Clima | Definición de demanda | Uso |
|---|---|---|---|---|---|
| Ajuste | 2018-01-01 → 2024-03-13 | ~2.260 | Observado (ERA5). 2022–2023 también con temperatura GFS `previous_day2`, como aproximación | Con SAE (irrelevante antes de 2024) | Entrenar, prototipar, hiperparámetros gruesos. Todo número se etiqueta "clima perfecto" |
| Validación-selección | 2024-03-14 → 2025-03-31 | 383 | **Single Runs ECMWF 00z de D−1** | Con SAE | Walk-forward diario. Aquí se elige todo. Se excluyen las horas del apagón; del 26-02 al 19-03-2025 se marca como evento |
| Ensayo general (pseudo-prueba) | 2025-04-01 → 2025-09-30 | 183 | Igual | Con SAE | Una sola mirada por candidato, con el protocolo completo de 4.3. Mide el optimismo de la selección |
| Embargo | 2025-10-01 → 2025-11-30 | 61 | — | Transición | No se puntúa ni se usa para elegir. Los estados en línea (Kalman, pesos, ACI) corren sobre él para asentarse en la definición nueva |
| **Prueba final intocable** | **2025-12-01 → 2026-11-30** | **365** | Igual | **Sin SAE, una sola definición** | Una mirada por versión |
| Vivo | Desde el primer sello | — | Single Runs del día | La vigente | Platino. Muestra confirmatoria de H6 y H10 |

Por qué es creíble:
- Cumple la regla 3 del PLAN ("los últimos 12 meses").
- Todo lo que decide tiene clima pronosticado fiel de la misma fuente.
- La prueba tiene una sola definición y las cuatro estaciones.
- Sus últimos cinco meses (jul–nov de 2026) no tienen reporte oficial publicado: nadie los vio, ni siquiera del rival.
- El cambio de partición se hace cuando no existe ninguna predicción propia.

Lo que cuesta, con los supuestos del 06 (hay que medirlos):

| Muestra | n | MDE vs. el oficial | MDE entre modelos propios |
|---|---|---|---|
| Validación-selección | 383 | ≈ 7,9 % | ≈ 3,3 % |
| Ensayo general | 183 | ≈ 11,5 % | ≈ 4,7 % |
| Prueba final | 365 | ≈ 8,1 % | ≈ 3,4 % |
| Prueba 2025–2026 del PLAN | 730 | ≈ 5,7 % | ≈ 2,4 % |

Se pierde potencia (8,1 % en vez de 5,7 %). Se compensa pre-registrando un análisis agrupado de prueba más vivo a los 12 meses de vivo (n ≈ 730).

Detalles que hay que fijar con el esquema:
- La construcción de la serie objetivo y de la serie del rival en el período de prueba es inevitable (hay que reproducir los MAPE de dic-2025 a jun-2026). Se permite porque no involucra predicciones propias. Se registra en `miradas.json` como "mirada R (solo rival)" y la serie queda congelada con SHA **antes** de B5.
- `dev_limit()` = 2025-09-30 para todo lo que entrena o predice.
- El ciclo IFS 50R1 (2026-05-12) cae dentro de la prueba: es un desglose descriptivo, no un motivo de exclusión.
- Septiembre de 2026 sin control de punta, con anuncio el 18-08 y decreto el 05-09 (05 §3.2), cae en la prueba. La variable debe usar `anunciado_el`, que respeta la compuerta.
- La degradación de clima perfecto a pronosticado se estima en validación-selección, corriendo los mismos modelos con ERA5.

**Alternativa (B), si se quiere mantener 2025–2026 como prueba:** validación = 2024-03-14 → 2024-12-31 (293 días con clima fiel; 2023 solo como apoyo con clima perfecto). El veredicto se da por estratos pre-declarados (hasta el 30-09-2025 con SAE; desde el 01-12-2025 sin SAE), con octubre y noviembre de 2025 excluidos y el estrato posterior como decisivo. No la recomiendo: elige todo en nueve meses y medio sin verano, y el estrato decisivo termina siendo el mismo año del esquema A.

### 3b. Quiebre de baterías del 7-10-2025

Riesgos:
1. **Magnitud.** Con 3,5 GW de BESS operando en 2026 y simulaciones de 4–5 GW de carga al mediodía en 2027 (05 §1.2–1.3), la diferencia entre las dos definiciones al mediodía es de un orden de magnitud mayor que el error del oficial. Equivocarse de serie invalida todo.
2. **No se sabe qué serie es cuál.** Reportes de pronóstico: sin SAE desde el 7-10-2025. Informe de operación de 2026: aparentemente con SAE. El v1 `demandasistemareal` (hasta 2026-05-13): desconocido. Tampoco se sabe si hubo recálculo hacia atrás.
3. **El objetivo del rival también cambió**, quizá no el mismo día.
4. **La resta de SAE desde `generacion-real` puede ser incompleta.** El R-2025-10 habla de retiros "desde la red" y "desde la componente de generación de centrales con almacenamiento". La segunda parte (centrales híbridas) no tiene por qué verse como fila "Retiro".

Mitigación:
- Construir **dos series para toda la historia**: `demanda_con_sae` y `demanda_sin_sae` = con SAE − carga de BESS. Se modela `sin_sae` más un componente de carga de BESS (B.5.6 pasa de condicional a obligatorio).
- Contra el oficial se puntúa con la **definición vigente en cada fecha**: con SAE hasta el 6-10-2025, sin SAE después.
- Primera prueba de datos, antes que cualquier modelo: (i) hora del máximo diario en jun–ago de 2024, 2025 y 2026 en cada serie candidata; (ii) salto del perfil de las 11–15 h entre las semanas previas y posteriores al 7-10-2025; (iii) MAPE del oficial contra cada candidata en sep-2025, dic-2025 y mar-2026. La candidata correcta reproduce 3,1 / 2,4 / 1,8.
- Octubre de 2025 no se usa para reproducir nada (4,3 % es un artefacto, 02 §3.6).
- La reproducción de Bronce se exige por separado antes y después del quiebre.

### 3c. Demanda real y pronóstico oficial fuera de la API viva

Son tres riesgos distintos.

**(i) Reconstruir la demanda desde la generación favorece a mi modelo.** La definición oficial resta flujos en subestaciones que no se publican, y la suma de generación incluye pérdidas y consumos propios. Mi modelo se entrena sobre la reconstrucción y aprende sus desvíos sistemáticos; el oficial está ajustado a la serie oficial. Evaluar a ambos contra la reconstrucción viola el punto 6 de mi lista (mismo dato real). El efecto buscado es chico: 10 % del MAE del oficial son unos 0,25 puntos de MAPE, cerca de 25 MWh/h. La tolerancia de 0,5 % de B.5.2 es el doble de eso.

Mitigación propuesta:
- **Dato que decide: la serie oficial definitiva**, no la reconstrucción. Vías: el v1 mientras sirva fechas antiguas; la descarga manual mensual que haga Tomás desde la página pública (se oficializa el día 20 del mes siguiente); o la serie pedida formalmente al CEN.
- La reconstrucción se usa para operar (rezagos y nowcast) y como marcador provisorio.
- **Compuerta G-recon** antes de usar la reconstrucción en cualquier marcador, medida en el solape con la serie oficial: sesgo por hora del día ≤ 0,10 % de la demanda en cada una de las 24 horas; error absoluto medio horario ≤ 0,30 %; y MAPE mensual del oficial contra la reconstrucción a ≤ 0,15 puntos del MAPE contra la serie oficial, en todos los meses del solape.
- Si para la prueba final no hay serie oficial: el resultado se publica como "sobre demanda reconstruida", el techo es Plata, y Oro queda pendiente del vivo.

**(ii) El histórico del rival no está asegurado.** El v2 `demanda_programada_sistema` probablemente está congelado, la profundidad del v4 se desconoce, el v4 viene por barra y "se reemite", y el portal nuevo de la Base de Programación no se pudo leer. Hay que resolver, en este orden:
1. Si existe el histórico de dic-2025 a nov-2026.
2. Si la suma de barras es la demanda del sistema (pérdidas).
3. Si lo almacenado es la PCP de D−1 o una reemisión. La señal es la del 06: si mi cálculo del MAPE del oficial sale **menor** que el publicado con la misma forma horaria, la serie trae reprogramaciones y el rival tiene información posterior a la compuerta. En ese caso la comparación es conservadora para mí, pero deja de ser reproducción y Bronce falla.
4. `Nod_Load.csv` como fuente primaria, si el portal nuevo lo expone.

Desde el primer día se guarda la **primera versión** de cada pronóstico con `descargado_el`. Eso solo protege el vivo.

**(iii) Las versiones provisorias no se pueden reconstruir hacia atrás.** La generación llega con ~3 h de atraso, se completa al día siguiente y los PMGD tardan ~6 días (01 §3). El backtest usará datos finales para los rezagos de D−2 y el vivo usará provisorios: el backtest queda optimista solo para mi modelo. Mitigación:
- En el backtest no se usa la madrugada de D−1 ni ningún dato con menos de 48 h.
- H7 (nowcast) se evalúa **solo en vivo**.
- Se mide la revisión provisorio → final durante 60 días. Si el MAE de la revisión de D−2 supera el 10 % del MAE del oficial, se inyecta ese ruido en el backtest como análisis de sensibilidad pre-declarado.

Corolario para el informe 06: la regla "versión del real que decide" pasa a ser "serie oficial definitiva publicada, descargada después del día 20 del mes siguiente", con el marcador provisorio sobre la reconstrucción.

### 3d. Potencia y criterios de B.10

**Diagnóstico** (aritmética del 06 rehecha; supuestos CV 0,45, ρ 0,5, VIF 1,5 → SE ≈ 2,9 % del MAE del oficial con 365 días):

| Criterio actual | Problema |
|---|---|
| Bronce: MAPE mensual a < 0,2 puntos | Un desfase de una hora o una versión distinta del real mueven el escalar menos que eso. No dice qué meses |
| Plata: "MAPE anual ≤ oficial" | Puntual: con modelos idénticos se cumple el 50 % de las veces |
| Plata: cobertura 88–92 % | Con ACI no discrimina calidad (se paga con ancho). Sin ACI, un modelo bien calibrado falla 8–21 % de las veces por ruido |
| Oro: "MAE ≥ 10 % menor con DM significativo" | Tres lecturas posibles. En la natural (puntual ≥ 10 % e IC bajo cero), un efecto real de 10 % pasa el 50 % de las veces. "12 meses" no dice cuáles |
| Oro: "mejor en invierno" y "P90 más bajo" | Sin definición. Con significancia serían imposibles (MDE de invierno ≈ 16 %) |
| Híbrido: 15 % | Número sin ancla: la literatura da entre 3 % y 26 % según la estructura de los residuos del oficial |
| Platino: "sostenido 6 meses" | n ≈ 183 → MDE ≈ 11,5 %. No puede exigir significancia |

**Criterios corregidos para congelar en B3.** Definiciones comunes a todos los niveles:

- Muestra: la prueba final entera, sin elegir ventana. Compuerta 08:00 de D−1. Clima ECMWF 00z de D−1. Dato real: serie oficial definitiva.
- Unidad: día local. Muestra pareada. Exclusiones de lista cerrada y externa (EAF y ENS del Coordinador), fijada antes.
- Skill: S = 1 − Σ|e modelo| / Σ|e oficial| (cociente de sumas).
- IC 95 % por bootstrap circular de bloques de 7 días, B = 10.000, semilla fija. Robustez con bloques de 14 y 28 días y con Diebold-Mariano sobre la pérdida diaria (HAC Bartlett, L = 7).
- Un solo candidato congelado por versión (independiente e híbrida).
- Secuencia fija Plata → Oro: no infla el error de tipo I.

> **Bronce** (los tres):
> 1. *Reproducción.* En los seis meses de control dic-2024, jun-2025, ago-2025, dic-2025, mar-2026 y jun-2026: |MAPE mensual propio del oficial − publicado| ≤ 0,15 puntos en cada uno; diferencia absoluta media de los 24 MAPE por hora ≤ 0,10 puntos; y la fecha del peor y del mejor día coincide en al menos 5 de 6. Octubre de 2025 no se usa.
> 2. *Pisos.* El IC 95 % del Δ MAE queda entero bajo cero contra el ingenuo semanal con compuerta **y** contra el LightGBM mínimo (los dos; sin corrección).
> 3. *Reconstrucción.* Se cumple la compuerta G-recon de §3c.
>
> **Plata** (los dos):
> 1. *No inferioridad.* El límite superior del IC 95 % de MAE modelo / MAE oficial es menor que **1,075**.
> 2. *Intervalos honestos.* Para el intervalo de 90 %: (a) cobertura marginal entre 88 % y 92 %; (b) a lo más 0,5 % de intervalos infinitos o recortados; (c) puntaje de Winkler mejor que el del rival probabilístico, con el IC 95 % de la diferencia entero a favor; (d) cobertura entre 85 % y 95 % en al menos 3 de 4 grupos: junio–agosto, feriados y vísperas, 18–22 h del período de punta, y 11–15 h.
>
> El rival probabilístico es el oficial más los cuantiles empíricos 5 % y 95 % de sus errores por hora y tipo de día, con ventana móvil de 365 días y datos hasta D−2.
>
> **Oro** (versión independiente; los cuatro):
> 1. El límite inferior del IC 95 % del skill es mayor que 0.
> 2. El skill puntual es ≥ **5 %**.
> 3. En junio–agosto agrupado, el Δ MAE puntual es negativo (sin exigir significancia).
> 4. El percentil 90 del MAPE diario del modelo es menor que el del oficial (puntual).
>
> El signo de (1) se mantiene con bloques de 14 y 28 días y con DM. Si alguno discrepa, se redacta "Oro con reserva".
>
> *Mención "Oro 10":* si además el skill puntual es ≥ 10 %. Es una mención, no un nivel.
>
> **Versión con el oficial como experto** ("aporte"; los tres):
> 1. Lo mismo que Oro 1 y 2 contra el oficial.
> 2. El IC 95 % del skill contra el **corrector simple congelado** (media por hora de la semana más AR, estilo Möbius) excluye el cero a favor.
> 3. El skill puntual no es negativo en ninguno de los tres bloques horarios.
>
> **Platino:** sobre los primeros 183 días sellados desde el primer sello declarado: (1) skill puntual en vivo > 0; (2) el IC 95 % del skill agrupado prueba + vivo excluye el cero; (3) al menos 97 % de los días con sello anterior a las 08:00. Un día sin sello se puntúa con el ingenuo semanal; no se omite.

Probabilidad de cumplir cada criterio principal, con SE = 2,9 %. En B5 se recalcula con el SE medido y se anota en la ficha, **sin tocar los umbrales**:

| Efecto real (skill) | Plata 1 (margen 7,5 %) | Oro 1 y 2 |
|---|---|---|
| −7,5 % (peor) | 2,5 % | ≈ 0 % |
| −5 % | 14 % | ≈ 0 % |
| 0 % (iguales) | 73 % | 2,5 % |
| +3 % | 95 % | ≈ 18 % |
| +5 % | ≈ 99 % | 41 % |
| +8 % | ≈ 100 % | 79 % |
| +10 % | ≈ 100 % | 93 % |

Justificación de los números:
- **Margen de 7,5 %** en Plata: equivale a unos 0,18 puntos de MAPE, la misma tolerancia con que acepto que "mido lo mismo" en Bronce.
- **Umbral de 5 %** en Oro: es la parte baja del rango "creíble y notable" de la literatura (08 §5.2). Evita que, si el SE medido resulta chico, se declare Oro por una diferencia sin relevancia práctica.
- El 10 % deja de ser la vara y pasa a ser **el efecto para el que el diseño tiene potencia** (93 %).
- Bajar la vara de Oro de 10 % a 5 % la hace más fácil y hay que decirlo así en la bitácora. Lo que se gana es que el error de tipo I queda acotado en 2,5 % y que nada depende de una lectura elegida después.
- Los criterios 3 y 4 de Oro son puntuales y bajan poco la probabilidad: con efecto real de 10 %, la de invierno es ≈ 96 %.
- El 15 % del híbrido se reemplaza por "ganarle también al corrector simple", que sí aísla el aporte propio. Entre modelos propios el MDE es ≈ 3,4 %.

Regla de escape pre-declarada: si el SE medido en validación implica un MDE mayor que 10 % en la prueba (escenario adverso del 06), la ficha lo dice antes de cruzar y el análisis confirmatorio pasa a ser el agrupado de prueba más 12 meses de vivo.

Otras correcciones al protocolo de `SESION_ENERGIA.md` 4.2 (acepto las del 06):
- Solo pérdida diaria; se elimina "HAC con rezagos ≥ 24" sobre la serie horaria.
- El segundo esquema "mes" se reemplaza por bloques circulares de 14 y 28 días.
- B = 10.000 y regla de caso límite escrita.
- Holm dentro de las familias de 24 horas y de 3 bloques.
- Desgloses por mes, tipo de día y zona: solo descriptivos.
- Los 30 días en sombra de champion/challenger son control de sanidad, no evidencia.

### 3e. Términos de uso del Coordinador

Lo verificado (01 §5): el sitio prohíbe "herramientas automatizadas para extraer datos masivos sin autorización expresa", permite la descarga para uso personal o académico y la cita con fuente, y prohíbe la redistribución comercial y "cualquier uso que altere el sentido o integridad de la información". Los términos propios de la **API no se pudieron leer**.

Riesgos:
1. **Recolector diario en GitHub Actions.** Usa una clave que el propio CEN emite sin aprobación previa. Es defendible, pero no está autorizado por escrito.
2. **Cargas históricas.** Con el límite documentado de 60 consultas/hora, unos ocho años de generación real (~15.000 consultas) son unos 10 días continuos, y 24 meses de retiros (~30.000) unos 21 días. Al ritmo medido (una cada 3–4 s) se hace mucho más rápido, pero por encima del límite documentado. Es lo más parecido a "extracción masiva".
3. **App Qlik.** La única fuente viva de la demanda oficial reciente; automatizarla está prohibido de forma explícita.
4. **Agentes descargando PDF.** Un agente que baja los 78 reportes es una herramienta automatizada. Los investigadores ya bajaron unos 19 y sondearon URL. En fútbol el problema fue exactamente este.
5. **Marcador público.** Un "le gano al Coordinador" calculado sobre una demanda reconstruida puede leerse como uso que altera el sentido de la información.
6. **Open-Meteo.** Gratis solo para uso no comercial. B.12 habla de presentarlo a generadoras; si deriva en trabajo pagado, cambia la licencia.

Recomendación:
- Al registrar la clave, Tomás lee y guarda los términos del portal de la API (PDF o captura con fecha en `docs/fuentes.md`).
- Se envía **ahora** una solicitud escrita al CEN con uso académico, endpoints, volumen y frecuencia. Se pide además la serie horaria oficial de demanda real y la confirmación de la definición sin SAE.
- Mientras no haya respuesta:
  - solo API con clave propia;
  - como máximo 60 consultas/hora y una cada 4 s;
  - carga histórica solo de `generacion-real` y del pronóstico, de noche y por tramos;
  - **no** se cargan retiros por barra (H3 espera);
  - nada automatizado contra Qlik ni contra el sitio;
  - los PDF y la serie mensual oficial los baja Tomás a mano. Para la tabla de MAPE bastan 8 reportes.
- Datos crudos fuera del repo público. La web publica solo pronósticos y métricas propias, con la fuente citada y la etiqueta "demanda reconstruida" cuando corresponda.
- Si el CEN niega la autorización: el proyecto sigue con descargas manuales mensuales, el marcador pasa a ser mensual, y Platino exige igual el sello diario del pronóstico propio (que no depende del CEN, salvo por los rezagos de demanda).

---

## 4. Decisiones para SINTESIS.md, en orden de prioridad

| # | Decisión | Recomendación |
|---|---|---|
| 1 | **Verificación de día 1 con la clave** (bloquea todo) | Antes de cualquier diseño: Swagger; un día por endpoint; si el v1 sirve fechas antiguas, descargarlo; profundidad y versión del pronóstico v4; si `generacion-real` trae retiros de BESS y desde cuándo. Sin esto, C2–C5 y V2–V5 siguen abiertos |
| 2 | **Términos y autorización** | Solicitud escrita al CEN hoy; operar bajo las restricciones de §3e hasta tener respuesta |
| 3 | **Serie objetivo** | Dos series (con y sin SAE); puntuar con la definición vigente en cada fecha; octubre de 2025 fuera; B.5.6 obligatorio |
| 4 | **Dato real que decide** | La serie oficial definitiva. La reconstrucción solo opera y da el marcador provisorio, tras pasar G-recon. Sin serie oficial, el techo es Plata |
| 5 | **Serie del rival** | Prueba de "PCP de D−1 o reemisión" con la huella del reporte; guardar la primera versión desde el primer día; buscar `Nod_Load.csv` |
| 6 | **Particiones** | Esquema A de §3a (prueba 2025-12-01 → 2026-11-30; validación desde 2024-03-14 con clima fiel; ensayo abr–sep de 2025; embargo oct–nov de 2025). Anotar el cambio y su costo en potencia |
| 7 | **Criterios B.10** | Adoptar la redacción de §3d y congelarla en B3 con la tabla de probabilidades. Declarar que Oro baja de 10 % a 5 % puntual con IC |
| 8 | **Protocolo estadístico** | Pérdida diaria; bloques 7/14/28; B = 10.000; DM con HAC L = 7; Holm por familia; candidato único. Días de 23 y 25 horas según el 05 (domingos) y regla para la hora fantasma de la API |
| 9 | **Clima** | Single Runs ECMWF 00z de D−1 como única fuente que decide; `previous_day2` para dispersión; Historical Forecast solo como oráculo etiquetado. Corregir el test propuesto por el 08 |
| 10 | **Versiones provisorias** | Backtest sin datos de menos de 48 h; H7 se evalúa solo en vivo; medir la revisión durante 60 días |
| 11 | **Diseño informado por la prueba** | Declarar en el pre-registro que H6, H10 y la hipótesis del mediodía nacen de reportes de 2025–2026. Su confirmación es el vivo |
| 12 | **Lista de exclusiones** | Cerrada y externa (EAF y ENS): apagón del 25-02-2025; 26-02 a 19-03-2025 marcado; octubre de 2025. Con y sin exclusiones; decide "sin" |
| 13 | **Núcleo Kalman** | Especificación del 03 (efectos congelados, estado de 10–20 pesos, Q por verosimilitud en ajuste, sin EM). Filtro propio validado contra `viking-kalman` |
| 14 | **Agregación y R** | BOA y ML-Poly propios, validados contra salidas de `opera` exportadas una vez. Sin `rpy2`. Pool de 5–10 expertos; procedimiento congelado |
| 15 | **Corrector del oficial** | Media por hora de la semana más AR, entrenado con dato definitivo, combinado con control de pérdida. Es además el rival obligatorio del híbrido |
| 16 | **Compuerta y sello** | Se mantiene 08:00 de D−1. Sello en GitHub Actions, con cron fuera de la hora en punto y `forecast` autosuficiente. Corregir el ejemplo "14:02" del 09. Averiguar la hora real de publicación del oficial (pista de las 04:00) |
| 17 | **Reglas locales** | `horas_punta.csv` con `anunciado_el` (2020 y 2021: jun–jul; 2026: abr–ago; 2027: sin definir). Feriados más elecciones, con test. No usar las causas declaradas en los reportes como etiquetas |
| 18 | **Correcciones de texto al PLAN** | Rango de MAPE 1,3–4,3 %; nivel anual ~2,2 % (2020–24) y 2,66 % (2025); baterías sí mencionadas; descripción del repo Crisvela67; Möbius en vez de Kazmi y Tao; rango −13 % a +4 % para covariables; `opera` sin versión Python |
| 19 | **Herramientas** | Python 3.12, `pandas<3`, base de splines propia en vez de `pygam` en producción, Chronos-2 más Chronos-3 mini como expertos opcionales. Prioridad baja: no bloquea |

Lo que **no** resolvió la ola y sigue abierto:
- hora real de emisión del oficial;
- términos de la API;
- cuál de las dos "demandas" es la del v1;
- histórico del pronóstico oficial;
- si el portal nuevo expone la Base de Programación;
- cómo numera el Coordinador las horas en los días de 23 y 25 horas;
- dónde está el Informe Mensual con los índices de la norma técnica (Art. 2-146).
