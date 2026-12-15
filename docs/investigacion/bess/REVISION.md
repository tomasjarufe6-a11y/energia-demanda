# REVISIÓN estadística independiente — Proyecto C (optimizador de baterías)

- Revisor: `revisor-estadistico`. Fecha: 2026-12-15. Solo lectura; no toqué código, datos ni git; no llamé a ninguna API.
- Revisado: `PLAN.md` C.0–C.12, `src/energia/bess/split.py`, informes `bess/01`–`08` (01, 05 y 06 completos; 02, 03, 04 y 08 en sus resúmenes y "qué cambia"; 07 no trae sección de cambios y no lo leí entero).
- Comparado con: PLAN B.0.1, B.8, B.10; `SINTESIS.md` D6–D12; `06-evaluacion.md` §2, §3, §6; `src/energia/split.py`; `reports/miradas.json`.
- No hay datos de precios descargados, así que **todo lo numérico de esta revisión (MDE, potencia) es razonado con supuestos, no medido**. Lo digo en cada caso.

## Veredicto

**Acepta con reservas.** El encuadre (batería chica, tomadora de precios, techo y estrategias con la misma física, compuerta con respaldo normativo, DFL contra su gemela) es correcto y más honesto que la mayoría de lo publicado. Pero el diseño **no puede pasar a C3 ni abrir la prueba** sin corregir los cuatro bloqueantes: hoy los criterios de C.10 admiten varias lecturas elegibles después, el año 2026 está sin protección, S4 no se puede construir fielmente en la mayor parte de la validación, y dos fases del plan miran precios de 2025 antes de la prueba. Ninguno exige rehacer el proyecto; todos se arreglan con texto en el PLAN y unas líneas en `split.py`.

---

## Bloqueantes

### B1. C.10 no dice en qué barra, con qué batería, sobre qué estimando ni con qué regla de IC se juzga

"S4 ≥ 80 % del techo en la prueba final" tiene 8 barras × 8 duraciones × 6 eficiencias × 6 desgastes posibles, y dos estimadores (razón de sumas o promedio de razones diarias). "S4 − S3 ≥ 2 puntos, con IC que excluye el cero" no dice si los 2 puntos se exigen al estimador puntual o al límite del IC. "Regret ≤ 0,9 × el de S4 (IC que excluye el cero)" no dice el IC de qué. Con esa libertad, alguna combinación cumple casi seguro. Además, el título "se fijan una vez al cerrar C3" no dice qué se puede cambiar entonces.

**Corrección — texto propuesto para reemplazar C.10:**

> ## C.10 Criterios de éxito
>
> **Configuración confirmatoria (fijada el 2026-12-15, antes de descargar precios; no se cambia):** barra **Crucero 220**; batería 9 MW / 36 MWh (4 h); η = 85 %; κ = 10 USD/MWh descargado; SoC 0–100 %; horizonte de 48 h con ejecución de 24 h; paso horario; liquidación con CMg Real Definitivo. Muestra: la prueba final completa (2025-01-01 a 2025-12-31), menos la lista cerrada de exclusiones de C.5. Todo lo demás (otras 7 barras, otras duraciones, eficiencias y desgastes, años sueltos, 2026) es **descriptivo**: se publica con IC, pero no decide ningún nivel.
>
> **Definiciones.** Margen diario M_s(d) = Σ_t p_t·(d_t − c_t) − κ·Σ_t d_t, con los precios reales y lo ejecutado por la estrategia s (el desgaste se resta a todas, techo incluido). Captura de s = Σ_d M_s(d) / Σ_d M_S0(d): **razón de sumas sobre el período, nunca promedio de razones diarias**. Diferencia de captura entre a y b = Σ_d [M_a(d) − M_b(d)] / Σ_d M_S0(d), en puntos. Regret de s = Σ_d [M_S0(d) − M_s(d)]. IC 95 % por bootstrap circular pareado de bloques de 7 días (cada día arrastra los márgenes de todas las estrategias y del techo; la razón se recalcula en cada réplica), B = 10.000, semilla fija, percentil. Robustez con bloques de 14 y 28 días y DM con HAC Bartlett L = 7 sobre M_a(d) − M_b(d): si discrepan en el signo o en la exclusión del cero, el nivel se redacta "con reserva". Un límite del IC a menos de 0,05·SE del umbral se redacta "no se distingue (límite)".
>
> **Niveles (jerárquicos: cada uno exige el anterior; se prueban en este orden, cada uno al 5 % bilateral, y la cadena confirmatoria se detiene en el primero que falla):**
>
> | Nivel | Criterio |
> |---|---|
> | Bronce | Tests de C.5.6 en verde; techo de la configuración confirmatoria reproducido por HiGHS y YALPS a < 0,01 %; límite inferior del IC de la diferencia de captura **S3 − S1b** > 0 |
> | Plata | Captura puntual de S4 ≥ **80 %**; límite inferior del IC de la diferencia de captura **S4 − S3** > 0; diferencia puntual ≥ **2 puntos** |
> | Oro | Plata + cociente regret(S5) / regret(S4g) con estimador puntual ≤ **0,90** y límite superior del IC < 1, donde S4g es la gemela de S5 entrenada con MSE (C.4); además, la captura puntual de S5 no queda más de 1 punto bajo la de S4 |
> | Platino | 183 días de vivo con ≥ 97 % de los planes sellados antes de las 08:00 (día sin sello = se liquida con el plan de S3); diferencia de captura S4 − S3 puntual > 0 en vivo, e IC > 0 en el agrupado prueba + réplica 2026 + vivo |
>
> **Congelamiento.** Al cerrar C3 se puede hacer **una sola** revisión de los umbrales numéricos (80 %, 2 puntos, 0,90), por escrito, con la razón y con el SE medido en validación; no se puede cambiar la configuración, el estimando, el bloque ni el orden. Después quedan fijos con su SHA.
>
> **Potencia (se anota antes de cruzar).** SE de cada diferencia medido en validación → SE_prueba = SE_val·√(n_val/365) → MDE = 2,8·SE. Si el MDE de S4 − S3 supera los 2 puntos, o el de S5/S4g supera el 10 %, la ficha lo dice antes de abrir, y el análisis confirmatorio de ese nivel pasa a ser el agrupado prueba 2025 + réplica 2026.

La barra Crucero la propongo por razones a priori (norte, donde están las baterías reales y el spread solar); si Tomás prefiere Quillota (referencia), vale igual, **siempre que se escriba antes de C1**.

### B2. El año 2026 está desprotegido y se llama "vivo" sin serlo

- `split.py`: `segment()` devuelve `"live"` desde 2026-01-01 y `check_scored_day` solo bloquea `"test"`. Hoy existen ~11 meses de CMg de 2026: se pueden liquidar estrategias sobre ellos sin frase ni registro, tantas veces como se quiera. Es además inconsistente con `dev_limit()`, que dice que el último día puntuable es 2024-12-31.
- El PLAN usa 2026 en resultados ("2024 contra 2025–2026", C.5.3; "¿cómo cambió el margen año a año?", C.8.5; el titular "entre [fecha] y [fecha]").
- 2026 es justo el régimen que le importa al lector: 3,7–5,3 GW de BESS, CMg nocturno ≈ 0, DS 32. La prueba 2025 sola describe un mercado que ya no existe (ver I9), y 2026 sin candado sería la tentación obvia para "ajustar un poco".
- "Vivo" solo puede ser lo que tiene plan sellado con commit antes del precio.

**Corrección.** En `split.py`: `REPLICA_START = 2026-01-01`, `REPLICA_END = 2026-11-30`, segmento `"replica"`, bloqueado por la misma frase; `LIVE_START` = fecha del primer sello (no antes de 2026-12-16). `check_scored_day` falla en todo `d > dev_limit()` que no sea vivo sellado. Texto para C.5.3:

> - **prueba final: 2025-01-01 a 2025-12-31**, confirmatoria, mirada una sola vez;
> - **réplica de régimen actual: 2026-01-01 a 2026-11-30**, igual de intocable; se abre **en el mismo acto** que la prueba, con el mismo candidato congelado y sin reajustar nada entre ambas. No decide Bronce–Oro (salvo el escape de potencia de C.10); responde "¿se sostiene con 5 GW de baterías?" y sus desenlaces también se redactan antes;
> - **vivo:** solo días con plan sellado por commit antes de la compuerta.

### B3. S4 (y por lo tanto S5) no se puede construir fielmente en la mayor parte de ajuste y validación

- **Clima:** Single Runs existe desde 2024-03-14 (SINTESIS D9). La validación de C es 2023-01 a 2024-12: en 14,5 de 24 meses, y en todo el ajuste, el "solar pronosticado" no existe. Si se rellena con reanálisis o con Historical Forecast, es clima perfecto (D9: filtran).
- **Demanda de B:** el ajuste de B llega al 2024-03-14. Sus "pronósticos" de 2018 a 2024-03 son valores **en muestra**, mucho más precisos que los reales de 2025. Entrenar S4 con ellos le enseña a confiar demasiado en esa variable (sesgo entrenamiento/servicio), y la validación de C sale optimista.
- Consecuencia: la selección de S4, de sus hiperparámetros y del peso de la pérdida de S5 se haría sobre números inflados, y el "captura dentro de 5 puntos de validación" de Platino compararía contra una cifra que nunca fue realizable.
- Esto no beneficia a S4 en la prueba (ahí todo es fiel), pero **sí vuelve engañosa cualquier cifra de validación que se publique** y puede elegir mal.

**Corrección — texto para C.5 (nuevo punto 3 bis):**

> **Fidelidad de las variables.** (a) Antes del 2024-03-14 el clima es observado o reanálisis y se etiqueta "clima perfecto"; (b) la demanda de B que entra a S4 es siempre **fuera de muestra**: pronósticos walk-forward de una versión de B congelada con SHA, reajustada con ventana expansiva; donde eso no exista se usa el ingenuo semanal de demanda con compuerta, no valores en muestra; (c) **la validación que decide** (selección de S4, S5, k de S3 y umbrales) es **2024-03-15 a 2024-12-31** (292 días, clima y demanda fieles); 2023-01 a 2024-03-14 se reporta aparte como "validación con clima perfecto" y no decide; (d) se publica la ablación S4 sin clima ni demanda (solo rezagos de CMg y calendario), que sí es fiel en todo el período.

Costo: la validación fiel baja de 731 a 292 días y cubre solo otoño–primavera de un año. Es el precio de no engañarse; la ablación (d) da la serie larga.

### B4. El plan mira los precios de 2025 antes de abrir la prueba

`check_scored_day` protege "liquidar", pero tres entregables anteriores a la prueba calculan estadísticas de precios de 2025:
- C1: reporte de calidad con "horas en cero por barra y año";
- C2: "techo por barra y año" (el techo de 2025 es el denominador de todos los criterios, y revela nivel y spread);
- HC1: "el techo cae entre 2023 y 2025".

Conocer el techo, el spread y la frecuencia de ceros de 2025 informa la transformación (asinh), el modelo en dos partes, las ventanas, κ y los umbrales de C.10 que se "fijan al cerrar C3".

**Corrección — texto:**

> Hasta abrir la prueba, de 2025 en adelante solo se calculan chequeos de **integridad** (filas por día, huecos, duplicados, mínimo ≥ 0, cambio de hora), sin promedios, spreads, conteos de horas en cero ni techo. Esa pasada se registra en `reports/miradas.json` como "mirada Q (solo integridad)". C1 y C2 reportan horas en cero y techo **hasta 2024-12-31**. HC1 queda **descriptiva** (son tres o cuatro valores anuales, no un contraste): su tramo 2023–2024 se calcula en C2 y su tramo 2025–2026 solo al abrir la prueba.

Añadir en `split.py` un `check_price_stats_day(d)` con la misma regla que `check_scored_day`, y usarlo en el reporte de calidad y en el techo.

---

## Importantes

### I1. Rezagos de CMg: el backtest usa el definitivo como si se hubiera conocido en la compuerta

C.5.1 dice que a las 08:00 de D−1 "se conoce el CMg en línea hasta el final de D−2", pero la historia de C.2 es "Real Definitivo" (que llega con 6–18 días). S2, S3 y S4 comen entonces, en backtest, un dato que no existía. Antes del 2024-07-15 ni siquiera está verificado qué se publicaba en tiempo casi real. El sesgo es parejo para S2–S4 (las diferencias sufren poco), pero **infla el nivel de captura** de las tres, que es el titular.

**Corrección.** (a) Para la prueba 2025 y la réplica 2026, los rezagos salen del **CMg en línea** (TSV mensual de la web, descarga manual; informe 01 §3) y solo la liquidación usa el definitivo; (b) si no se consigue, sensibilidad pre-declarada: medir en vivo 60 días la revisión en línea → definitivo por hora y repetir el backtest con ese ruido inyectado; si la captura de S4 baja más de 1 punto, el titular usa la cifra con ruido; (c) en la web: "en el backtest anterior a [fecha] los precios pasados son los definitivos; en operación son los provisorios".

### I2. Potencia: no está declarada y el umbral de Plata puede quedar bajo el MDE

Razonamiento (supuestos, no medición). Sea σ_Δ la desviación estándar de M_S4(d) − M_S3(d), en % del techo diario medio, y f ≈ 1,7 la inflación de varianza por autocorrelación. SE ≈ σ_Δ·√(f/365); MDE = 2,8·SE.

| σ_Δ (pts del techo diario medio) | SE (pts) | MDE (pts) | Potencia para un efecto real de 2 pts |
|---|---|---|---|
| 10 | 0,7 | 1,9 | 84 % |
| 20 | 1,4 | 3,8 | 31 % |
| 30 | 2,0 | 5,7 | 16 % |

σ_Δ ≈ 10 sale de suponer que las dos estrategias coinciden 6 de cada 10 días y difieren ±15–20 puntos el resto; con días de precio extremo (escasez, desacoples de 350 USD/MWh, informe 01 §5) sube rápido. **Mi estimación central: MDE de 2 a 4 puntos.** Además, exigir "puntual ≥ 2" con un efecto real de exactamente 2 se cumple solo la mitad de las veces. Es decir, con un efecto real de 2 puntos, Plata se alcanza entre el 15 % y el 45 % de las veces. Para Oro: 10 % del regret ≈ 1,5 puntos de captura si S4 captura 85 %; entre gemelas σ_Δ es menor (5–10) y el MDE queda en 1–2 puntos, o sea 6–13 % del regret: al filo.

**Corrección.** La cláusula de potencia y el escape de B1 (agrupar prueba + réplica 2026: n ≈ 699, SE ÷ 1,38). Decir en C.10, como hizo D7, cuánto vale cada criterio: "con SE de x, un efecto real de 2 puntos cumple Plata el y % de las veces".

### I3. Comparaciones múltiples: falta separar lo confirmatorio de lo exploratorio

Hay 8 barras × 6 estrategias × 7 hipótesis × desgloses por año, duración y eficiencia, y C.5.4 no menciona corrección alguna.

**Corrección — texto para C.6:**

> **Confirmatorio (3 contrastes, en secuencia fija, sin corrección adicional porque la cadena se detiene al primer fallo):** S3 − S1b, S4 − S3 y S5/S4g, en la configuración confirmatoria de C.10. **Secundario con Holm:** los mismos tres contrastes en Quillota 220 y Charrúa 220 (familia de 6). **Descriptivo (IC sin lenguaje de significancia):** las otras barras, duraciones, años, HC1, HC2, HC5, HC7, la batería real y todo desglose. Ninguna frase de la web dice "significativo" fuera de las dos primeras familias.

### I4. La regla simple fijada con 2018–2022 es un hombre de paja en 2025

Entre 2022 y 2025 entraron ~2,5 GW de baterías que descargan a las 21–22 h y aplanan justo el "bloque nocturno de mayor precio típico". Una regla congelada en 2022 pierde por deriva, no por ser simple. Eso hace Bronce casi automático e infla "cuánto más que la regla simple", que es la mitad del titular. El informe 02 (punto 9) ya advierte que la regla no debe ser un hombre de paja.

**Corrección.** Dos versiones: **S1a** congelada (ajuste) y **S1b** recalibrada el día 1 de cada mes con los 365 días anteriores disponibles en la compuerta (mismos rezagos que S3). Bronce y el titular comparan contra **S1b**. Definir además la regla sin ambigüedad: por barra y duración; carga a potencia P durante las ⌈h/η_c⌉ horas consecutivas de menor precio medio y descarga en las h de mayor precio medio; opera todos los días (se reporta cuántos días pierde plata neta de κ).

### I5. El "techo" no está bien definido, y el regret diario puede ser negativo

- Un LP rodante de 48 h con ejecución de 24 h **no es** el máximo con información perfecta; lo es el LP único de todo el período. El informe 04 midió 0,04 % de diferencia, pero en un caso; hay que medirlo en los datos reales.
- Con SoC encadenado por estrategia, un día cualquiera una estrategia puede ganar más que el techo (llegó con más carga). El regret diario no es ≥ 0 y las razones diarias pueden ser > 100 %, negativas o indefinidas (techo ≈ 0 en días planos, que en 2026 serán muchos). **Por eso solo vale la razón de sumas** (B1).
- regret_a(d) − regret_b(d) = M_b(d) − M_a(d): el DM "sobre el regret" es **el mismo test** que la diferencia pareada de márgenes. Sirve como contraste de implementación (HAC contra bootstrap), no como evidencia independiente.
- Falta decir que el margen es neto de κ para todas las estrategias, y cómo se valora la energía que queda al cierre del período.

**Corrección — texto para C.3/C.5:** "S0 es el LP único sobre todo el período evaluado (HiGHS), con s inicial = 0 y energía final valorada a 0; se reporta además el techo rodante 48/24 y su diferencia. Todas las estrategias parten con s = 0 el primer día del período. Los días con techo < 1 USD/MW se cuentan y se publican ('días en que no conviene operar'), pero nunca entran como razón diaria."

### I6. DFL: "el mismo modelo de S4 afinado" no es una comparación justa tal como está escrita

- S4 es LEAR + LightGBM; SPO+ necesita un modelo con gradiente. Si S5 es una red o un lineal y S4 un ensamble, HC6 mezcla arquitectura con pérdida.
- Riesgos de sobreajuste: ~1.800 días de ajuste (una muestra de decisión por día) en un régimen que ya cambió; pérdida afinada a una sola configuración de batería y barra; early stopping y selección de λ sobre la misma validación; semillas; y que S4 se recalibre a diario mientras S5 queda estático (o al revés).

**Corrección — texto para C.4/C.6:**

> **S4g (gemela)** y **S5** comparten arquitectura (lineal por hora o red chica), variables, ventanas, calendario de recalibración, presupuesto de búsqueda (mismo número de configuraciones) y semillas. Solo cambia la pérdida: S4g usa MSE (λ = 0) y S5 usa MSE + λ·SPO+ con λ > 0. Las dos se seleccionan con **el mismo criterio** (regret en la validación que decide). Datos: entrenamiento en ajuste; early stopping y λ con 2023-01 a 2024-03-14; selección final en 2024-03-15 a 2024-12-31; nada de 2025+. Cada una se entrena con 5 semillas fijadas y se evalúa el promedio de sus pronósticos; se publica la dispersión entre semillas. S5 se entrena y se juzga solo en la configuración confirmatoria; su desempeño en otras barras o duraciones es descriptivo. HC6 compara S5 contra S4g; S5 contra S4 es secundaria.

Y la redacción previa del desenlace negativo: "afinar con la pérdida de la decisión no redujo el regret frente a su gemela (cociente x, IC [a, b])".

### I7. Pronósticos de demanda de B dentro de 2025: la nota de `split.py` es correcta pero incompleta

2025 de C cruza el ensayo general de B (abr–sep), su embargo (oct–nov, quiebre de definición SAE del 7-10) y un mes de su prueba final (dic). Generar pronósticos sin puntuarlos no abre la prueba de B. Pero faltan cuatro condiciones:
1. **Versión de B congelada con SHA antes** de generar; si B cambia después, S4 cambia y la prueba de C ya se gastó.
2. **Una sola definición** de demanda en toda la serie que entra a C. Debe ser `demanda_sin_sae`: la serie con SAE incluye la carga de las baterías, que es la respuesta al precio que se quiere predecir (circularidad), y salta el 7-10-2025.
3. C nunca calcula el error de esa demanda en 2025-04 en adelante, ni publica la ablación "S4 con y sin demanda" restringida a dic-2025 (sería una medida indirecta de la calidad de B en su prueba). La ablación se publica para el año entero.
4. Registro en `reports/miradas.json` ("mirada C: pronósticos de B generados en ensayo, embargo y prueba, sin métrica de demanda").

Con la réplica 2026 (B2), C usaría pronósticos de B en toda la prueba de B: las mismas cuatro condiciones, y lo sano es **abrir la prueba de C después de congelar el candidato de B**.

### I8. Bootstrap: el "esquema mensual" es flojo, y faltan exclusiones

- Con bloques de mes calendario quedan 12 conglomerados; el IC sale inestable y angosto (`06-evaluacion.md` §2.2). Usar bloques circulares de 7 (principal), 14 y 28 días, y el chequeo de Politis-White en validación: si b > 7, el principal sube al múltiplo de 7 siguiente, **antes de abrir**. En precios hay episodios largos (líneas fuera de servicio un mes, hidrología), así que no descarto que salga 14.
- El apagón del 25-02-2025 cae en la prueba. Unos pocos días de precio extremo pueden mover varios puntos el techo anual y el regret. **Texto:** "Lista cerrada de exclusiones, la misma de SINTESIS D12 (25 y 26-02-2025; eventos EAF/ENS). Se reporta con y sin; decide 'sin'. Se publica qué fracción del techo anual aportan los 10 días de mayor techo."

### I9. Encuadre: afirmaciones de la web que los datos no respaldan

1. **"Habría ganado … entre [fecha] y [fecha]".** El autodespacho de ≤ 9 MW es del DS 32, publicado el 17-06-2026 y con 24 meses de implementación; en 2025 regía el DS 125 (el CEN decidía la descarga). Ninguna batería pudo operar así en 2025. Texto: "Si una batería de 9 MW hubiera podido decidir sola en 2025 —la norma que lo permite es de 2026—, mi estrategia habría capturado el Z % del valor de arbitraje".
2. **"Máximo posible"** → "máximo del arbitraje de energía con información perfecta, en este modelo". No incluye potencia de suficiencia ni SSCC (subestima el ingreso total) y es bruto de capex, O&M, consumos auxiliares y cargos (sobrestima la ganancia). "Margen", no "ganancia".
3. **Simulador de 1 a 200 MW con escala lineal:** contradice el encuadre (sobre 9 MW no hay autodespacho ni tomador de precios). Limitar a 9 MW, o mostrar el resultado por MW y un aviso fijo sobre 9 MW.
4. **Años para recuperar la inversión:** extrapola un año de precios a 20, en un mercado donde el spread se comprime año a año (HC1 es precisamente eso) y sin el ingreso por potencia. Mostrarlo solo como "si el año X se repitiera 20 años", junto al mismo cálculo con el año más reciente, o quitarlo.
5. **Batería real (R):** la despacha el CEN, tiene otra duración (4,3 h), otra eficiencia, puede dar SSCC, entró en 2025-04 y su barra no está entre las 8. No se puede decir "mi estrategia le gana a una batería real". R va con su propio techo (sus parámetros, su barra) y con la frase "no decide su despacho".
6. **"Primer % del techo medido para el SEN"** → "no encontré ninguno publicado (búsqueda del 2026-12-15)".
7. **Tabla C.1:** Italia es sin pérdidas ni desgaste, PJM es un dispositivo de 12 h, ERCOT incluye servicios complementarios y no está verificado. No sirve como "vara" numérica para 80 %: decir "no comparables entre sí".
8. **Vigencia:** el titular es de 2025; al lado debe ir la cifra de la réplica 2026.

### I10. Platino mide la estabilidad del mercado, no la calidad de la estrategia

"Captura en vivo dentro de 5 puntos de la de validación" con 90 días: el SE de la captura en 90 días es de ~2–3 puntos (supuesto: desviación estándar del regret diario de ~20 puntos), así que se falla o se cumple por azar; es bilateral (capturar más también falla); compara 3 meses de una estación contra años completos de otro régimen y contra una validación inflada (B3). Corrección: el Platino de B1 (diferencia contra S3 en vivo, agrupado con prueba y réplica, 183 días, regla de sellos).

### I11. Horizonte de 48 h: no se dice qué precio usa cada estrategia para D+1

Para el techo son los reales; para S4, un pronóstico a dos días hecho en la compuerta; para S2 y S3 no está escrito. Si S4 tiene un segundo día mejor resuelto que S3, HC4 mezcla pronóstico con manejo del horizonte. **Texto:** "En las horas 25–48, S2 repite D−2; S3 usa su mediana para el tipo de día de D+1; S4 y S5 usan su propio pronóstico de D+1 emitido en la misma compuerta, con las variables disponibles entonces." Sobre S2: usar D−2 es lo correcto y es coherente con C.5.1; el nombre "precios de ayer" confunde y conviene cambiarlo por "último día disponible (D−2)", y fijar que un lunes copia al sábado (o declarar la variante "mismo tipo de día" como S3 con k = 1).

---

## Menores

- **M1. Cambio a 15 minutos.** Agregar a la hora es exacto para un plan de potencia constante dentro de la hora (margen con el promedio horario = margen cuarto a cuarto), y puede decirse así. Falta: comprobar la continuidad de la serie exportada alrededor del 2024-07-15 (spread intradiario y varianza horaria, 60 días a cada lado) y reportar la validación partida en antes y después. La prueba 2025 es homogénea (toda en el régimen nuevo), lo que es un punto a favor de esa partición.
- **M2. Hipótesis mal definidas.** HC2: decir barra, período y que es descriptiva (un nivel con IC, no un contraste). HC4, segunda cláusula ("mejora más el orden que el MAE"): unidades no comparables; definirla como mejora relativa de cada métrica contra S3 o pasarla a descriptiva. HC5: definir (correlación de Spearman entre días, de la métrica diaria con el regret diario de S4; IC de la diferencia de correlaciones por bootstrap de bloques). HC7: comparar en USD/MW-año con el techo del LP único como denominador común, porque cada física tiene su techo.
- **M3. Diseño informado por 2025–2026.** Los informes citan hechos de precios de 2025–2026 (caída de ~50 %, ceros nocturnos, Crucero feb-2026). La asinh, las ventanas cortas, HC1 y "días sin operar" nacen de ahí. Declararlo en cada ficha, como SINTESIS D11.
- **M4. `split.py`.** `dev_limit()` y `check_scored_day()` no dicen lo mismo sobre 2026 (B2). La nota del docstring debe citar las condiciones de I7. Agregar tests: 2026-06-01 falla sin frase; la frase de B no abre C.
- **M5. Selección en validación.** k y tipo de día de S3, y si S4 es LEAR, LightGBM o la combinación: "un solo candidato congelado por versión", con SHA, como en D7.
- **M6. CMg ≥ 0.** "Nunca negativo" está no verificado (01 §5). Texto: "si el mínimo de la serie completa es < 0, se agrega la restricción de no simultaneidad y se repiten los tests antes de seguir".
- **M7. Protocolo de dos fases.** C.11 lo menciona por referencia a B; copiar en C las condiciones (registro en `miradas.json` con commit y push antes de calcular; redacción de todos los desenlaces, incluidos los negativos de Bronce, Plata y Oro, antes de abrir).

---

## Respuestas directas a las seis preguntas

1. **Fuga.** No encontré fuga a favor de una estrategia contra otra en la prueba. Sí hay tres optimismos de nivel: rezagos con CMg definitivo (I1), validación de S4 con clima perfecto y demanda en muestra (B3), y estadísticas de 2025 antes de la prueba (B4). S2 con D−2 está bien. La misma física está bien planteada, pero el techo necesita definición (I5). El SoC encadenado con lo ejecutado es correcto (el plan es determinista, así que el cierre de D−1 se conoce en la compuerta).
2. **Particiones.** 2025 como prueba es defendible (año completo, un solo régimen de 15 minutos, datos definitivos), pero insuficiente sola: hay que proteger 2026 como réplica (B2) y mover la validación que decide a 2024-03-15 en adelante (B3). Los pronósticos de B en 2025 no abren la prueba de B si se cumplen las cuatro condiciones de I7.
3. **Estadística.** Razón de sumas (B1, I5); 7/14/28 en vez de mes calendario (I8); DM redundante con el pareado (I5); MDE central de 2–4 puntos, al nivel del umbral de Plata (I2); tres contrastes confirmatorios en secuencia fija y el resto descriptivo (I3).
4. **Criterios.** Alcanzables en principio, pero hoy ambiguos y no del todo falsables; texto exacto en B1.
5. **DFL.** Gemela con la misma arquitectura, datos, presupuesto y criterio de selección; λ = 0 contra λ > 0; semillas; partición anidada (I6).
6. **Encuadre.** Ocho frases a corregir (I9); la más seria: en 2025 no existía el autodespacho que el titular da por hecho.
