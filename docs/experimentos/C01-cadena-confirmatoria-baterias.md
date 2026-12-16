# C01 — Cadena confirmatoria del optimizador de baterías (HC3 → HC4 → HC6)

- Escrita: 2026-12-15 20:30 (America/Santiago), antes de descargar o mirar ningún precio real de CMg de 2018–2024 y
  sin estadísticas de 2025 en adelante. El commit + push de esta ficha es la prueba.
- Fase: C3–C4 (diseño); se juzga al abrir la prueba final de C.
- Estado: código hecho, selección hecha (`reports/bess/C01_congelado.json`), revisión pre-apertura "acepta con reservas"
  (adenda 4); falta el CMg en línea, las anotaciones previas y la apertura.
- Nota sobre horas: las horas nominales de esta ficha y de las adendas 1 y 2 ("20:30", "22:00", "23:30") son posteriores a
  sus commits (19:29, 19:33 y 20:13 del 2026-12-15). Valen las horas de los commits.

## Hipótesis
Decidir el día anterior con un pronóstico de precios captura más valor de arbitraje que una regla fija, y entrenar
ese pronóstico con la pérdida de la decisión (SPO+) reduce el regret frente a su gemela entrenada con MSE.

- **HC3:** S3 (mediana de la misma hora y tipo de día, k semanas) supera a S1b (regla simple recalibrada mensualmente).
- **HC4:** S4 (pronóstico propio con demanda de B, solar pronosticado, calendario y rezagos) supera a S3 por ≥ 2
  puntos de captura.
- **HC6:** S5 (gemela con MSE + λ·SPO+) tiene regret ≤ 0,90 × el de S4g (gemela con MSE).

## Qué espero
- S1b: ~60–75 % del techo.
- S3: 70–85 %, con una ventaja de +2 a +6 puntos sobre S1b.
- S4: +2 a +5 puntos sobre S3.
- S5/S4g: cociente de regret entre 0,85 y 1,0. Es lo más incierto: con un modelo bien especificado el DFL puede no ganar.

Son expectativas, no umbrales: los umbrales están en C.10.

## Datos y período
- **Configuración confirmatoria (C.10):**
  - barra Crucero 220;
  - batería de 9 MW / 36 MWh, η = 85 %, κ = 10 USD/MWh descargado, SoC 0–100 %;
  - horizonte de 48 h con ejecución de 24 h, paso horario;
  - liquidación con el CMg Real Definitivo.
- **Particiones** (`src/energia/bess/split.py`):
  - ajuste: 2018–2022;
  - validación con clima perfecto: 2023-01-01 → 2024-03-14 (no decide);
  - **validación que decide: 2024-03-15 → 2024-12-31**;
  - **prueba final: 2025** (exclusiones: 25 y 26-02-2025 y eventos EAF/ENS de SINTESIS D12; se reporta con y sin, y decide "sin");
  - réplica 2026-01 → 2026-11, que se abre en el mismo acto.
- **Compuerta:** 08:00 de D−1; precios conocidos hasta el final de D−2.
- **Rezagos:** en la prueba y la réplica, CMg en línea si se consigue; si no, la sensibilidad de C.5.2 con el ruido
  de revisión medido en vivo.
- **Variables de S4, S4g y S5:**
  - clima Single Runs (fiel desde el 2024-03-15);
  - demanda de B fuera de muestra, de una versión congelada con SHA (si no existe, el ingenuo semanal con compuerta).
- **Qué se elige en la validación que decide:** k de S3, hiperparámetros de S4, λ, early stopping y la selección de S4g y S5, que usan el mismo presupuesto y criterio (regret).

## Métrica principal y comparación
- Margen diario M_s(d) neto de κ.
- Captura = Σ M_s / Σ M_S0, con S0 = LP único sobre el período (s0 = 0, valor final 0).
- Diferencia de captura = Σ (M_a − M_b) / Σ M_S0.
- Regret = Σ (M_S0 − M_s).
- IC 95 % por bootstrap circular pareado de bloques de 7 días: B = 10.000, semilla 20261215, percentil, y la razón se recalcula en cada réplica.
- Robustez: bloques de 14 y 28 días, más DM con HAC (Bartlett, L = 7).
- Si Politis-White en la validación da b > 7, el bloque principal sube al múltiplo de 7 siguiente **antes de abrir**.
- **Secuencia fija** HC3 → HC4 → HC6, cada una al 5 % bilateral: la cadena se detiene en la primera que falla.

## Potencia
- Se mide en la validación que decide: SE de cada diferencia → SE_prueba = SE_val·√(n_val/365) → MDE = 2,8·SE.
- El número se anota **en esta ficha** antes de abrir.
- Si el MDE de S4 − S3 supera 2 puntos, o el de S5/S4g supera el 10 %, el análisis confirmatorio de ese nivel pasa
  a ser el agrupado prueba 2025 + réplica 2026 (C.10).
- Estimación previa de la revisión: MDE de 2 a 4 puntos para S4 − S3.

## Criterio de éxito (C.10)
- **Bronce:**
  - los tests de C.5.11 en verde;
  - el techo confirmatorio, reproducido por HiGHS y YALPS a < 0,01 %;
  - el límite inferior del IC de S3 − S1b > 0.
- **Plata:**
  - captura puntual de S4 ≥ 80 %;
  - el límite inferior del IC de S4 − S3 > 0;
  - la diferencia puntual ≥ 2 puntos.
- **Oro:**
  - Plata;
  - regret(S5)/regret(S4g) puntual ≤ 0,90, con el límite superior del IC < 1;
  - la captura puntual de S5 no queda más de 1 punto bajo la de S4.

## Redacciones de todos los desenlaces (escritas antes)
- **Cumple Bronce, Plata y Oro:** "Decidir con un pronóstico captura el Z % del valor del arbitraje en Crucero 220
  en 2025, X puntos [IC] más que el ingenuo estacional; entrenar el pronóstico con la pérdida de la decisión redujo el
  regret en Y % [IC]".
- **Bronce y Plata, falla Oro:** "… afinar con la pérdida de la decisión no redujo el regret frente a su gemela
  (cociente x, IC [a, b])".
- **Bronce, Plata falla por el 80 % pero S4 − S3 > 0:** "mi pronóstico mejora al ingenuo en X puntos [IC], pero la
  captura total (Z %) queda bajo el 80 % que me puse como meta".
- **Bronce, S4 − S3 con IC que incluye el cero:** "con un año de prueba no se distingue mi pronóstico del ingenuo
  estacional (X puntos, IC [a, b]; MDE m)".
- **Bronce, S4 − S3 con IC negativo:** "el ingenuo estacional fue mejor que mi pronóstico (X puntos, IC [a, b])".
- **Falla Bronce (IC de S3 − S1b incluye el cero o es negativo):** "en 2025 un pronóstico ingenuo no le gana a una regla
  fija recalibrada: la forma solar del precio es tan repetitiva que la regla captura casi lo mismo".
- **Solo un esquema de bloques excluye el cero:** el nivel se redacta "con reserva".
- **Límite del IC a menos de 0,05·SE del umbral:** "no se distingue (límite)", y el nivel no se da por alcanzado.
- **Signos opuestos entre prueba y réplica:** se publican las dos cifras y la frase "el resultado de 2025 no se
  sostuvo en 2026 (régimen con ~5 GW de baterías)".

## Decisión según el resultado
- Si se cumple Plata o más: S4 (o S5 si cumple Oro) pasa a ser la estrategia del vivo, con SHA congelado.
- Si no: el vivo sigue con S3, y la web informa el valor del arbitraje, la regla como vara y el costo de equivocarse.

## Adenda de diseño (2026-12-15 22:00, antes de mirar precios; incorpora la revisión del diseño de abajo)

Esta adenda manda sobre lo anterior cuando difieren. Todo lo no listado queda en los valores por omisión del código en
el SHA congelado.

**Fechas completas:**
- ajuste: 2018-01-01 → 2022-12-31;
- validación con clima perfecto: 2023-01-01 → 2024-03-14;
- validación que decide: 2024-03-15 → 2024-12-31 (292 días);
- prueba: 2025-01-01 → 2025-12-31;
- réplica: 2026-01-01 → 2026-11-30.

**Nombres:**
- la corrida confirmatoria renombra las columnas a S0, S1b, S3, S4, S4g y S5 y falla si falta alguna;
- S0r es el techo rodante 48/24 y es descriptivo.

**Qué es S4:** una sola configuración, elegida en la validación que decide entre {LEAR, LightGBM, promedio de ambos} × {con ganchos de demanda de B y solar, sin ganchos}, por **captura del backtest 48/24** en Crucero 220. Se congela con SHA antes de abrir. Las ventanas de LEAR (56/84/364/728) y los hiperparámetros de LightGBM quedan en los valores por omisión del código.

**k de S3:** k ∈ {1, 2, 3, 4, 6, 8}, por captura en la validación que decide.

**Recalibración:** S4, S4g y S5 se reajustan el día 1 de cada mes con la información disponible en la compuerta de ese día, con los hiperparámetros congelados. Es idéntica para las tres.

**S4g y S5 (versión de C.4):**
- entrenamiento: todo lo anterior al período de parada dentro de la ventana del código;
- early stopping y λ: con el regret de 2023-01-01 → 2024-03-14;
- selección final entre las configuraciones de la búsqueda: por **regret del backtest 48/24** en la validación que decide, el mismo criterio para las dos;
- búsqueda: λ ∈ [0,1; 30], L2 ∈ [1e-4; 1e-1], lr ∈ {0,01; 0,02; 0,05}, con el mismo presupuesto (`budget` por omisión del código) y semilla 0;
- semillas del modelo: 0–4, promediadas.

**Semillas:**
- bootstrap 20261215;
- LightGBM 20261215;
- búsqueda DFL 0;
- modelos DFL 0–4;
- ruido de revisión 20261215.

**Exclusiones (criterio ciego a precios):**
- 25 y 26-02-2025;
- más los días con un informe de falla (EAF) del Coordinador con energía no suministrada ≥ 500 MWh, tomados solo de la lista de EAF (fuente: sección de fallas del sitio del CEN o el recurso `energia-no-suministrada` de la API), sin mirar precios;
- la lista de fechas de 2025 y 2026 se anota abajo y se sube con commit **antes** de abrir;
- rige igual para la réplica;
- decide "sin". Si "con" cambia el nivel alcanzado, se publican los dos y la frase "el resultado depende de N días de falla del sistema".

**Rezagos:**
- si hay CMg en línea para 2025–2026, decide la corrida con esos rezagos;
- si no, decide la corrida con ruido de revisión inyectado cuando la captura de S4 baja más de 1 punto frente a la corrida sin ruido, y la sin ruido en caso contrario.

**Bloque principal (Politis-White):**
- se calcula el b óptimo del bootstrap circular sobre la serie diaria M_a − M_b de cada uno de los tres contrastes, en la validación que decide;
- se toma el máximo y se sube al múltiplo de 7 siguiente, con tope de 28; ese es el bloque principal de los tres niveles;
- los otros dos de {7, 14, 28} quedan de robustez.

**Estadística:**
- SE = desviación estándar de las réplicas del esquema principal;
- los umbrales puntuales (80 %, 2 puntos, 0,90, 1 punto) se comparan sin redondear;
- DM con HAC (Bartlett, L = 7) y corrección HLN (h = 2); para Oro, sobre M_S5 − M_S4g.

**"Con reserva" y "límite":**
- el esquema principal decide;
- si pasa y algún esquema de robustez (14, 28 o DM) no coincide, el nivel se alcanza "con reserva" y la cadena sigue;
- si el principal no pasa y algún esquema de robustez sí, el nivel **no** se alcanza y se informa la discrepancia;
- si coinciden límite y reserva, manda el límite;
- si el nivel falla por un motivo no estadístico (el 80 % o el punto de holgura de S5), ese motivo tiene prioridad en la redacción.

**La cadena es de niveles, no de hipótesis:**
- si Plata falla por cualquiera de sus condiciones (incluido el 80 %), HC6 es descriptiva;
- los contrastes posteriores al primer nivel no alcanzado se publican como descriptivos: cifra e IC, sin "significativo", sin medalla y sin decidir el vivo;
- no se abre la prueba si los tests de C.5.11 o la reproducción del techo HiGHS/YALPS no están en verde.

**Potencia y muestra por nivel (caso principal, no escape):**
- **Bronce** se juzga siempre en 2025;
- **Plata y Oro** se juzgan en 2025 si su MDE (2,8·SE_prueba, con SE_prueba = SE_val·√(292/365) medido con el bloque principal en la validación que decide) es ≤ 2 puntos (S4 − S3) o ≤ 0,10 en unidades de cociente (S5/S4g). Si no, se juzgan en el **agrupado**:
  - dos corridas separadas (2025 y 2026), cada una con s = 0 inicial y su propio S0;
  - se concatenan los márgenes diarios (sin exclusiones) y se calculan las razones de sumas sobre los ~699 días;
  - todas las condiciones del nivel (incluido el 80 % y la holgura de S5) se evalúan en el agrupado;
- con el MDE previo de 2 a 4 puntos, el agrupado es el caso más probable para Plata;
- en el agrupado, las frases dicen "en 2025–2026". Si las dos mitades van en sentidos opuestos, el nivel se redacta "con reserva" y se publican las cifras por año.

**Redacciones que se agregan:**
- *IC de S4 − S3 > 0, pero diferencia puntual < 2 puntos:* "mi pronóstico mejora al ingenuo estacional en X puntos [IC], menos de los 2 puntos que me puse como meta; no alcanza Plata".
- *Falla Bronce:*
  - si el IC incluye el cero, se usa la frase original;
  - si el IC es enteramente negativo: "en 2025 la regla fija recalibrada le ganó al pronóstico ingenuo por X puntos [IC]".
- *Subcasos de Oro (con Plata alcanzada):*
  - cociente ≤ 0,90 con límite superior ≥ 1: "el cociente fue x, pero con un año no se distingue de 1 (IC [a, b]; MDE m)";
  - cociente entre 0,90 y 1 con límite superior < 1: "redujo el regret en Y % [IC], menos del 10 % que me puse como meta";
  - IC enteramente sobre 1: "entrenar con la pérdida de la decisión aumentó el regret (cociente x, IC [a, b])";
  - el cociente cumple, pero S5 queda más de 1 punto bajo S4: "S5 le gana a su gemela (cociente x [IC]), pero captura W puntos menos que S4; el vivo sigue con S4".
- *Prueba contra réplica* (para cada contraste de un nivel alcanzado, por signo puntual de S3 − S1b, S4 − S3 y 1 − cociente):
  - mismo signo con el IC de 2026 que excluye el cero: "se sostuvo en 2026";
  - mismo signo con el IC que incluye el cero: "mismo sentido en 2026, sin distinguirse de cero (X, IC)";
  - signo opuesto: la frase original;
  - la réplica nunca quita ni da medalla.

**Adenda 2 (2026-12-15 23:30, antes de mirar precios; decisiones de implementación aceptadas):**
- presupuesto de la búsqueda de S4g y S5: 8 configuraciones cada una (`DEFAULT_BUDGET = 8`);
- S5: primero se elige λ por regret en el período de parada y después se repite la búsqueda de (L2, lr) con ese λ fijo. Es asimétrico frente a S4g (que no tiene λ) y se acepta, porque λ es justamente la diferencia entre las dos;
- recalibración mensual "congelada": se usan las épocas por semilla que fijó el early stopping, sin un período de parada nuevo;
- si el bloque principal es 21, los tres de {7, 14, 28} quedan de robustez;
- **exclusiones en el agrupado:** los días excluidos se quitan también del agrupado ("sin" decide en todas las muestras);
- la reproducción HiGHS/YALPS se acredita con `reports/bess/C01_constancia.json`, generado por el test que compara ambos solvers;
- pendiente antes de abrir: que `confirm.run` verifique `reports/miradas.json` y que el cargador de datos reales tenga un test de forma (sin estadísticas de precios de 2025 en adelante).

**Adenda 3 (2026-12-16, antes de correr la selección y antes de mirar precios de la validación que decide):**
- **TimesFM no entra como candidato de S4.** El conjunto sigue siendo {LEAR, LightGBM, promedio} × {ganchos sí/no}.
  Razones: (1) los informes `bess/05` y `bess/06` concluyen que los modelos fundacionales empatan con LEAR/LightGBM en
  precios eléctricos y no ganan; (2) sumar un candidato agranda la selección (más grados de libertad sobre 292 días)
  sin ganancia esperada; (3) su adaptador (`forecast/timesfm_adapter.py`) no tiene revisión ni test con el modelo
  instalado.
- Si se corre, será **después** de cerrar la ficha, como análisis exploratorio rotulado, sin medalla ni efecto en el vivo.
- **S4 queda sin ganchos:** el conjunto pasa a {LEAR, LightGBM, promedio}. Al verificarlo (sin mirar precios):
  - el archivo de Single Runs ECMWF empieza el 2024-03-14: no cubre el ajuste 2018–2022, y un modelo entrenado sin el
    gancho no puede usarlo en la validación;
  - no hay pronósticos de demanda de B emitidos walk-forward para 2018–2024 (B no está congelado), y usar demanda
    observada violaría B3;
  - el vivo (`live.py`) no produce ganchos, así que una S4 con ganchos no se podría operar.
  - Con esto, S4g y S5 también van sin ganchos. Los ganchos pasan a un experimento futuro (C02) cuando exista historia
    de Single Runs y de B suficiente.
- La selección (`confirm prepare`) recibe solo precios de Crucero 220 recortados al 2024-12-31: el proceso no ve ningún
  precio de 2025 en adelante.
- Pendientes de la adenda 2, resueltos: `confirm run` exige una única entrada con el tramo `bess-prueba` en
  `reports/miradas.json`, ya con commit (`check_mirada`); el cargador de precios reales tiene test de forma
  (`test_load_prices_shape`).
- **Exclusiones:** el recurso `energia-no-suministrada` de la API devuelve vacío (incluso el 25-02-2025), así que la
  lista sale de los informes de falla (EAF) publicados por el CEN, buscados sin mirar precios.
  - Revisión exhaustiva (2026-12-16): EAF 001–570/2025 y 001–578/2026, tabla "Estimación de la energía no
    suministrada" de cada PDF. Lista en `data/reference/bess_exclusiones_eaf.csv`; evidencia en
    `docs/investigacion/bess/eaf/`.
  - Regla de aplicación, fijada ahora: se excluyen **todos los días** desde el inicio de la falla hasta la normalización
    de los consumos según el EAF; no cuentan las colas menores a 1 MW (p. ej., un alimentador de 0,2 MW).
  - Se aplica el umbral tal como se escribió (≥ 500 MWh), aunque casi todos los eventos son cortes a un solo cliente
    minero con reconexión lenta y no shocks del sistema. Cambiarlo ahora sería un grado de libertad. "Sin" decide de
    todos modos y "con" se publica.
  - Límite conocido: los EAF de fallas del 23 al 30-11-2026 no estaban publicados el 2026-12-16; la lista de la
    réplica queda cerrada sin ellos. Faltan además 14 EAF sin PDF y 2 PDF dañados, sin indicios de ENS ≥ 500 MWh.

**Adenda 4 (2026-12-16, revisión estadística pre-apertura "acepta con reservas"; antes de mirar 2025–2026):**
- Redacciones corregidas para que ninguna diga más de lo que muestran las cifras:
  - Plata que falla por el 80 %: la parte "frente al ingenuo" se redacta según el IC de S4 − S3 (mejora, mejora menos
    de 2 puntos, no se distingue o el ingenuo fue mejor), en vez de afirmar siempre una mejora (`_vs_naive`).
  - Oro con S5 más de 1 punto bajo S4: "S5 le gana a su gemela" solo si el cociente cumple (≤ 0,90 con límite superior
    < 1); si no, se da el cociente con su IC y MDE.
  - Bronce con IC que incluye el cero: con cifra, IC y MDE, y la explicación solar pasa a "posiblemente".
  - Las frases citan el MDE con el n de la muestra que juzga cada nivel (365 días o el agrupado), no el de 365 días
    (`mde_for_samples`).
  - Si Plata u Oro se juzgan en el agrupado: se agrega que esos niveles no tienen réplica independiente y se publican
    las cifras por año.
- HC4 se redacta en la web y el informe como "pronóstico solo con precios y calendario" (adenda 3: sin ganchos).
- La huella del código (`modules_sha256`) cubre ahora todos los módulos que deciden la corrida (split, s4, evaluation,
  blocklen, confirm, features, lear, gbm, dfl), no solo 5.
- Cambios de `confirm.py` entre la selección (0e3c35c) y la apertura: rezagos en línea, constancia, `check_mirada`,
  redacciones y MDE por muestra. Ninguno toca `prepare` ni lo que eligió.
- Si el CMg en línea no alcanza el 99 % de cobertura, rige la regla del ruido con `noise_sd` medido como la desviación
  relativa en línea → definitivo **en 2024-12** (desarrollo) y se anota antes de abrir.
- Reservas aceptadas sin cambio: DM con L = 7 (solo robustez; se publica además un DM con L = 21 como descriptivo si
  hay tiempo, sin efecto en niveles); Bronce sin cláusula de potencia (MDE 3,2 puntos, dentro del efecto esperado);
  la potencia de cada medalla en su umbral es ≤ 50 %; SE_val medido con rezagos definitivos (MDE algo optimista).
- En la validación que decide, S3 quedó 0,7 puntos bajo S1b y el cociente S5/S4g ≈ 1,03: lo más probable es que la
  cadena se detenga en Bronce. **No se cambia nada por esto.**

**Adenda 5 (2026-12-16, auditoría de fugas pre-apertura "no apto todavía", sin fuga encontrada; antes de abrir):**
- **Horas faltantes de liquidación** (4 en Crucero dentro de 2025–2026: la 23:00 repetida de 2025-04-05 y de 2026-04-04,
  2026-10-30 05:00 y 2026-10-31 23:00; conteo de integridad, sin precios): una hora faltante **aislada** se rellena con
  el promedio de la anterior y la siguiente; un hueco de 2 o más horas, o en un borde, hace fallar el recorte
  (`energia.bess.prices.fill_isolated_hours`). Se aplica a la serie única, igual para todas las estrategias, y las horas
  imputadas quedan en `crucero_full.imputadas.json`. En desarrollo no hay ninguna (la selección no cambia).
- **Exclusiones:** la corrida exige que la anotación liste exactamente los días de `bess_exclusiones_eaf.csv`
  (expandido de inicio a fin); un rango o una referencia ya no pasan en silencio.
- **Apertura endurecida** (`open_and_run`): árbol limpio en `src/`, la ficha, el congelado, el CSV y `miradas.json`; el
  sha256 de `C01_congelado.json` y la muestra de Plata/Oro deben coincidir con la anotación; `--lags` debe coincidir con
  la anotación de rezagos; todas las horas de 2025-01-01 → 2026-11-30 con precio; un sello `C01_abierta.json` se escribe
  antes de calcular y bloquea una segunda corrida aunque se borre el resultado; los márgenes diarios se guardan
  (`C01_margenes.parquet`) antes del veredicto.
- **CMg en línea:** `make bess-online` verifica la alineación horaria contra el definitivo solo en 2024-11-27 →
  2024-12-31 (desarrollo; el desfase de mínimo error debe ser 0 h); el resultado registra las horas que quedaron con
  rezago definitivo.
- Las capturas por año sin exclusiones se rotulan `capture_*_sin_excluir`; decide "sin".
- **Fechas de fin de los EAF:** salen de la lectura de cada informe (hora de normalización de los consumos). Se publican
  siempre los resultados "con" y "sin" exclusiones.
- La constancia HiGHS/YALPS usa 30 techos diarios de desarrollo (adenda 2), no el LP único del techo confirmatorio.
- "SHA del código congelado" se anota con los dos: el de la selección (0e3c35c) y el de la apertura.

### Anotaciones previas a la apertura (se completan una vez, con commit antes de abrir)
- SHA del código congelado: selección 0e3c35c756385db34bf5b2f09ea372881de7ac95; apertura: el commit que registra la mirada `bess-prueba` en reports/miradas.json (queda escrito en C01_abierta.json y C01_resultado.json, y debe coincidir con la constancia)
- SHA de la versión de B usada (o "ingenuo semanal"): ninguna (S4 sin ganchos de demanda; adenda 3)
- S4 elegido: mean
- k de S3: 2
- λ, L2 y lr de S5; L2 y lr de S4g: S5 λ 1.114, L2 0.01543, lr 0.01; S4g L2 0.006606, lr 0.05
- b de Politis-White por contraste y bloque principal: S3-S1b 20.29, S4-S3 16.18, S5-S4g 14.32; principal 21
- SE_val y MDE por contraste; muestra de Plata y de Oro (2025 o agrupado): S3-S1b: SE 0.0126, MDE 0.03156; S4-S3: SE 0.00966, MDE 0.02419; S5/S4g: SE 0.04915, MDE 0.1231; Plata pooled, Oro pooled
- Lista de exclusiones EAF/ENS 2025–2026 (fechas y fuente): 2025-01-11, 2025-01-12, 2025-01-13, 2025-01-14, 2025-01-15, 2025-01-16, 2025-02-25, 2025-02-26, 2025-03-14, 2025-03-15, 2025-03-16, 2025-10-23, 2025-10-24, 2025-10-25, 2025-11-22, 2026-01-23, 2026-07-01, 2026-07-02, 2026-07-03, 2026-07-18, 2026-07-19, 2026-07-20, 2026-07-21, 2026-07-22, 2026-07-23, 2026-07-24, 2026-07-25, 2026-07-26, 2026-07-27, 2026-07-28, 2026-07-29, 2026-07-30, 2026-07-31, 2026-08-13, 2026-08-14, 2026-08-15, 2026-08-16, 2026-08-17, 2026-08-18, 2026-08-19, 2026-08-20 (41 días, 12 eventos; fuente: informes EAF del Coordinador, uno por evento, en data/reference/bess_exclusiones_eaf.csv y docs/investigacion/bess/eaf/)
- Versión de los rezagos (en línea, o ruido inyectado / sin ruido): en línea (API v4 `costo-marginal-online`, versión "EN LINEA", no la exportación web; alineación horaria verificada en desarrollo, mejor desfase 0 h)
- Revisión única de umbrales (C.10), si la hubo, con su razón: ninguna
- sha256 de C01_congelado.json: ee5fa28febf36b47a4b53e4feb6e167e823102de0f0e1afa5587a5c43e125055

---

## Resultado
(Completar después, sin tocar lo de arriba.)

## Decisión

## Revisión estadística

### Revisión del diseño (2026-12-15)

**Veredicto: acepta con reservas.** El estimando, la cadena, el bootstrap y las particiones están bien
planteados y el código de las definiciones puntuales es correcto. No se puede abrir la prueba hasta cerrar las
correcciones marcadas **[bloquea]**: todas son de especificación o de cableado, ninguna pide mirar 2025–2026.
Revisé solo el diseño y el código; no corrí nada ni leí precios.

**Lo que está bien (verificado en el código).**
- Captura, diferencia y regret son razones de sumas, tal como C.10 (`evaluation.py:74-91`).
- El bootstrap es circular, pareado (una sola matriz de inicios para a, b y techo) y recalcula la razón en cada
  réplica; percentil; SE = desviación de las réplicas (`evaluation.py:138-149`, `stats.py:41-66`).
- Bloques 7/14/28 y DM Bartlett L = 7 (`evaluation.py:41-42`); umbrales 0,80 / 0,02 / 0,90 / 0,01
  (`evaluation.py:52-55`); la cadena cuenta solo el prefijo alcanzado (`evaluation.py:352-363`).
- Fechas de `split.py:23-31` iguales a la ficha y a C.5.4; n_val = 292 días (comprobado a mano).
- `battery.REFERENCE` = 9 MW, 4 h, 85 %, κ = 10: es la configuración confirmatoria.

#### A. Desenlaces que faltan (pregunta 1)

Faltan estos; texto propuesto para agregar a "Redacciones":

1. **[bloquea] IC de S4 − S3 > 0 pero diferencia puntual < 2 puntos** (con captura ≥ 80 % o no). Hoy no tiene
   redacción. Texto: "mi pronóstico mejora al ingenuo estacional en X puntos [IC], menos de los 2 puntos que me
   puse como meta; no alcanza Plata".
2. **[bloquea] Falla Bronce con IC negativo.** La redacción actual ("captura casi lo mismo") solo sirve si el IC
   incluye el cero. Separar: "IC incluye el cero" → texto actual; "IC enteramente negativo" → "en 2025 la regla
   fija recalibrada le ganó al pronóstico ingenuo por X puntos [IC]".
3. **[bloquea] Subcasos de Oro.** "No redujo el regret" solo es cierto en uno de cuatro:
   - cociente ≤ 0,90 puntual con límite superior ≥ 1: "el cociente fue x, pero con un año no se distingue de 1
     (IC [a, b]; MDE m)";
   - cociente entre 0,90 y 1 con límite superior < 1: "redujo el regret en Y % [IC], menos del 10 % que me puse
     como meta";
   - IC enteramente sobre 1: "entrenar con la pérdida de la decisión aumentó el regret (cociente x, IC [a, b])";
   - cociente cumple, pero S5 queda más de 1 punto bajo S4: "S5 le gana a su gemela (cociente x [IC]) pero captura
     W puntos menos que S4; el vivo sigue con S4".
4. **[bloquea] Qué se dice de lo que queda después del primer fallo.** Texto: "Los contrastes posteriores al
   primer nivel no alcanzado se publican como descriptivos: cifra e IC, sin 'significativo', sin medalla y sin
   decidir el vivo".
5. **[bloquea] ¿El 80 % corta la cadena?** HC4 (hipótesis) no incluye el 80 %, pero Plata sí, y `verdict` solo
   evalúa Oro si Plata pasó completa (`evaluation.py:327`). Texto: "La cadena es de niveles, no de hipótesis: si
   Plata falla por cualquiera de sus tres condiciones (incluido el 80 %), HC6 es descriptiva".
6. **"Con reserva".** Texto: "El esquema principal (7 días) decide. Si pasa y algún esquema de robustez (14, 28 o
   DM) no coincide, el nivel se da por alcanzado 'con reserva' y la cadena sigue. Si el principal no pasa y algún
   esquema de robustez sí, el nivel **no** se alcanza y se informa la discrepancia. Si coinciden límite y reserva,
   manda el límite." (Es lo que hace `_level`, `evaluation.py:230-240`; la frase actual "solo un esquema excluye
   el cero" no dice si el nivel cuenta.)
7. **Con y sin exclusiones discrepan.** Texto: "Decide 'sin'. Si 'con' cambia el nivel alcanzado, se publican los
   dos y la frase 'el resultado depende de N días de falla del sistema'".
8. **Prueba contra réplica.** "Signos opuestos" no dice de qué. Texto: "Para cada contraste de un nivel alcanzado
   se compara el signo puntual (S3 − S1b, S4 − S3, 1 − cociente) en 2025 y en 2026. Mismo signo e IC de 2026 que
   excluye el cero: 'se sostuvo en 2026'. Mismo signo e IC que incluye el cero: 'mismo sentido en 2026, sin
   distinguirse de cero (X, IC)'. Signo opuesto: frase actual. La réplica nunca quita ni da medalla."
9. **Desenlaces con el agrupado.** Si se activa la cláusula de potencia, las frases dicen "en 2025–2026", no "en
   2025", y el caso 8 se convierte en "las dos mitades del agrupado van en sentidos opuestos (cifras por año)",
   con el nivel redactado "con reserva".
10. **Bronce no estadístico.** Tests de C.5.11 y HiGHS/YALPS no son desenlaces: son condición para abrir. Texto:
    "No se abre la prueba si los tests o la reproducción del techo no están en verde".

#### B. Discrepancias entre el código y C.10 / la ficha (pregunta 2)

1. **[bloquea] Semilla.** La ficha dice 20261215; `evaluation.py:40` tiene `DEFAULT_SEED = 0` y es el valor por
   omisión de `bootstrap` (l. 130), `capture_table` (l. 169) y `verdict` (l. 261). Fijar
   `DEFAULT_SEED = 20261215` en `evaluation.py`, o escribir en la ficha que la corrida confirmatoria pasa
   `seed=20261215` y que un test lo comprueba.
2. **[bloquea] Plata se salta en silencio.** Si falta la columna de S4, `evaluation.py:302-323` devuelve "Plata:
   no evaluado" y el veredicto final es "Bronce" sin error; lo mismo con S4g/S5 (l. 326). En la corrida
   confirmatoria debe fallar con `KeyError`.
3. **[bloquea] Una sola muestra para toda la cadena.** `verdict` recibe un único `margins`; la cláusula de
   potencia pide muestras distintas por nivel (2025 para Bronce, agrupado para Plata u Oro). No es ejecutable con
   la firma actual: agregar muestra por nivel o componer tres llamadas con una regla escrita.
4. **[bloquea] Politis-White no existe en `src/`.** La ficha condiciona el bloque principal a ese chequeo. Falta
   el código y falta decir sobre qué serie. Texto: "Se calcula el b óptimo para bootstrap circular sobre la serie
   diaria M_a − M_b de cada uno de los tres contrastes en la validación que decide; se toma el máximo, se sube al
   múltiplo de 7 siguiente (tope 28) y ese es el bloque principal de los tres niveles; los otros dos de {7, 14,
   28} quedan de robustez".
5. **Motivo del fallo.** `_level` devuelve solo "Sin Plata" (`evaluation.py:239`); la ficha tiene tres o cuatro
   redacciones distintas según el motivo. Que `verdict` devuelva un código de motivo (80 %, IC incluye cero, IC
   negativo, < 2 puntos) para que la frase no la elija una persona después de ver el número.
6. **Límite cuando el nivel falla por otra causa.** `evaluation.py:232-234`: si el límite del IC cae en la banda,
   la redacción es "no se distingue (límite)" aunque el nivel haya fallado por los tests o por el 80 %. Inocuo
   para la cadena (falla igual), pero la frase publicada sería la equivocada; dar prioridad al motivo no
   estadístico.
7. **DM.** El código usa corrección HLN con h = 2 y t de Student (`evaluation.py:43`, `stats.py:160-188`); la
   ficha solo dice "HAC Bartlett L = 7". Agregar "con HLN, h = 2". Para Oro la robustez DM es sobre
   M_S5 − M_S4g, no sobre el cociente: correcto, pero decirlo.
8. **Regla de 0,05·SE:** implementada como |límite − umbral| < 0,05·SE con el SE del bloque principal
   (`evaluation.py:288, 306, 332`). Coincide. Agregar a la ficha: "SE = desviación estándar de las réplicas del
   esquema principal; los umbrales puntuales (80 %, 2 puntos, 0,90, 1 punto) se comparan sin redondear".
9. **Exclusiones.** `EXCLUSIONS_D12` (`evaluation.py:47-49`) solo trae el apagón; ver C.3.

#### C. Grados de libertad ocultos (pregunta 3)

1. **[bloquea] Qué es S4.** C.4 dice "LEAR y LightGBM"; la ficha no dice si S4 es uno, el otro o el promedio, ni
   con qué criterio se elige. Es la elección más influyente y no está en la lista. Texto: "S4 es una sola
   configuración elegida en la validación que decide entre {LEAR, LightGBM, promedio de ambos}, por captura con
   el backtest 48/24; se congela con SHA antes de abrir". Lo mismo para: con o sin ganchos (demanda de B, solar),
   ventanas de LEAR (`lear.py:53`: 56/84/364/728), `window_days`, `rounds` y `wide` de LightGBM.
2. **[bloquea] Calendario de recalibración.** `backtest.run` ajusta una sola vez, al inicio (`backtest.py:160`);
   `dfl.py:9` dice "lo decide quien llame a `fit`". Ni la ficha ni C.4 fijan cada cuánto se reajustan S4, S4g y
   S5 dentro de 2025 y 2026. Fijarlo (por ejemplo, el día 1 de cada mes con lo disponible en la compuerta, con
   hiperparámetros congelados) y que sea idéntico en las tres.
3. **[bloquea] Lista de exclusiones abierta.** "Eventos EAF/ENS" no tiene fechas ni criterio, y el código dice
   "se agregan cuando se identifiquen". Identificarlos exige mirar 2025. Texto: "Criterio ciego a precios: fuente
   X, umbral de ENS Y MWh; la lista de fechas se anota y se sube con commit antes de abrir; rige igual para la
   réplica 2026".
4. **[bloquea] λ y early stopping: tres versiones.** La ficha los pone en la validación que decide; C.4 los fija
   en 2023-01-01 → 2024-03-14 y deja a la que decide solo la selección final; `select_twin` (`dfl.py:511-531`)
   elige con el regret del **mismo** período de early stopping (`stop_regret_`, `dfl.py:376-382`). Además, con
   `window_days = 728` y `tr = target < a` (`dfl.py:393`), el entrenamiento no es "ajuste 2018–2022" sino lo que
   quede de la ventana antes del período de parada. Elegir una versión y escribirla; propongo la de C.4 y
   corregir la línea "Qué se elige".
5. **Criterio "regret" de la selección.** En `dfl.py:170-181` es el regret de un LP diario de 24 h independiente
   (SoC inicial mínimo, final libre), no el del backtest 48/24 encadenado que usa C.10. Decir cuál decide la
   selección final; propongo el del backtest.
6. **Presupuesto y rangos de la búsqueda.** `budget`, la semilla de la búsqueda (0), λ ∈ [0,1; 30], L2 ∈
   [1e-4; 1e-1] y lr ∈ {0,01; 0,02; 0,05} (`dfl.py:488-508`) no están en la ficha. Anotarlos.
7. **k de S3.** Está en la lista, pero sin grilla ni criterio. Texto: "k ∈ {1, 2, 3, 4, 6, 8}, por captura en la
   validación que decide".
8. **Rezagos en línea o con ruido.** Decir qué márgenes entran a `verdict`. Texto: "Si hay CMg en línea, decide
   la corrida con esos rezagos. Si no, decide la corrida con ruido inyectado (semilla 20261215) cuando la captura
   de S4 baja más de 1 punto, y la sin ruido en caso contrario".
9. **Demanda de B o ingenuo semanal** y **revisión única de umbrales** (C.10, "Congelamiento"): son elecciones
   previas a la apertura que la ficha no menciona. Van a la sección de anotaciones (D.3).
10. **Cierre de la lista.** Agregar: "Todo lo no listado queda en los valores por omisión del código en el SHA
    congelado".

#### D. Fechas, semillas y potencia (pregunta 4)

1. **Fechas:** inequívocas en `split.py`. En la ficha, escribir completas "2018-01-01 → 2022-12-31", "2025-01-01
   → 2025-12-31" y "2026-01-01 → 2026-11-30".
2. **Semillas:** hay cinco y la ficha nombra una. Anotar: bootstrap 20261215 (hoy 0 en el código); DFL 0–4
   (`dfl.py:68`); búsqueda 0 (`dfl.py:491`); LightGBM 20261215 (`gbm.py:40`); ruido de revisión (sin definir).
3. **[bloquea] Dónde se anota.** La ficha pide anotar el MDE "en esta ficha antes de abrir", pero todo lo de
   arriba queda congelado. Crear ahora una sección "Anotaciones previas a la apertura" (MDE por contraste, b de
   Politis-White, S4 elegido, k, λ, SHA de código y de B, lista EAF/ENS, versión de rezagos, revisión de
   umbrales), que se completa una vez, con commit anterior a la apertura.
4. **[bloquea] La cláusula de potencia no es ejecutable como está.** Falta:
   - el SE: "desviación de las réplicas con el bloque principal en la validación que decide";
   - la unidad del 10 %: "MDE del cociente = 2,8·SE_prueba > 0,10 en unidades de cociente";
   - cómo se agrupa: "dos corridas separadas (2025 y 2026), cada una con s = 0 inicial y su propio S0; el
     agrupado concatena los márgenes diarios sin exclusiones, y captura, diferencia y cociente son razones de
     sumas sobre los ~699 días";
   - el alcance: "todas las condiciones del nivel (incluido el 80 % y el punto de holgura de S5) se evalúan en el
     agrupado; Bronce siempre en 2025; cada nivel puede usar muestra distinta";
   - el efecto sobre la réplica: caso A.9.
   Con el MDE previo de 2 a 4 puntos, el agrupado es el análisis más probable de Plata: conviene escribirlo como
   caso principal y no como escape.

#### E. Nombres (pregunta 5)

- Calzan: S0 (`evaluation.py:38`, `backtest.py:229`), S0r (`strategies.py:171`), S1a y S1b
  (`strategies.py:287`), S2 (`strategies.py:114`), S4g y S5 (`dfl.py:304`).
- **[bloquea] S3:** la columna se llama `S3(k=4)` (`strategies.py:142`), no `S3`; `verdict` falla con `KeyError`
  salvo que se pase `names`.
- **[bloquea] S4:** no hay ninguna estrategia llamada `S4`; los pronosticadores se llaman `lear` y `lgbm`
  (`lear.py:114`, `gbm.py:69`). Sumado a B.2, Plata quedaría "no evaluado" sin aviso.
- S0r no aparece en la ficha: agregar "S0r = techo rodante 48/24, descriptivo".
- Texto: "La corrida confirmatoria renombra las columnas a S1b, S3, S4, S4g y S5 y falla si falta alguna".

#### Resumen de lo que bloquea la apertura
A.1–A.5; B.1–B.4; C.1–C.4; D.3–D.4; E (S3 y S4).

## Auditoría
