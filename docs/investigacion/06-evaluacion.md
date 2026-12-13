# 06 — Evaluación correcta (investigación)

- Escrito: 2026-12-13. Solo lectura + web. No se tocó código ni datos del proyecto.
- Alcance: cómo comparar un pronóstico horario day-ahead (24 h de D, emitido 08:00 de D−1) contra el
  oficial del Coordinador sin engañarse: tests, bootstrap, cocientes, MAPE oficial, probabilístico,
  potencia, multiplicidad y errores típicos.
- Insumos leídos: `PLAN.md` B.8 y B.10; `SESION_ENERGIA.md` 4.2–4.3; fichas 006 y 009 de fútbol.

**Estados usados en cada afirmación**

| Marca | Significado |
|---|---|
| **[V]** | Verificado: abrí la fuente en esta sesión y leí el texto o la fórmula |
| **[NV]** | No verificado en esta sesión: referencia estándar citada de memoria, o derivación propia (lo digo) |
| **[≠PLAN]** | Contradice o corrige algo de `PLAN.md` / `SESION_ENERGIA.md` |

---

## 0. Lo esencial en diez líneas

1. La fórmula del MAPE oficial **sí está publicada** y es la estándar: `|Real − Pron| / Real · 100` por
   hora, promediada después. La ambigüedad que queda no es la fórmula sino la serie "real", la versión
   del pronóstico y el etiquetado de horas. **[V]**
2. La unidad estadística es **el día**, no la hora. Todo test y todo bootstrap se hace sobre la serie
   diaria de pérdidas pareadas (n ≈ 365–730), nunca sobre 8.760 horas como si fueran independientes.
3. El DM "multivariado" de la literatura de precios con norma 1 **es** el DM sobre el MAE diario, pero
   su implementación de referencia usa la desviación estándar simple, **sin HAC**. Para demanda hay que
   agregar HAC, porque el diferencial diario está autocorrelacionado. **[V]** la fórmula; **[NV]** la
   autocorrelación en estos datos (medirla).
4. Con la compuerta de las 08:00 de D−1, el pronóstico es de **horizonte 2 en escala diaria**: el error
   de D−1 no se conoce al emitir D. Eso permite correlación de orden 1 en la serie diaria incluso con
   pronósticos óptimos, y afecta a DM, a Christoffersen y a ACI. **[NV]** (derivación propia).
5. Bloque de 7 días es la elección correcta como principal (n^(1/3) ≈ 7–9). El "mes calendario" como
   segundo esquema es débil (12–24 bloques): mejor bloques móviles de 28 días. **[≠PLAN]** (precisa 4.2).
6. Con supuestos centrales, un año de prueba detecta con 80 % de potencia diferencias de MAE de
   **≈ 8 %** contra el oficial; dos años, **≈ 6 %**. Diferencias de 3 % no son detectables; 10 % sí.
7. El criterio Oro ("≥ 10 % con DM significativo") es ambiguo: si el efecto real es exactamente 10 %,
   la estimación puntual supera 10 % solo la mitad de las veces. Hay que escribir cuál lectura vale.
   **[≠PLAN]**
8. La banda de cobertura de Plata (88–92 %) es casi automática con ACI y a la vez puede fallar por
   ruido sin ACI. No discrimina calidad: hay que sumar cobertura condicional y Winkler. **[≠PLAN]**
9. El signo del sesgo es **opuesto** entre el reporte mensual (Real − Pron) y la norma técnica
   (Estimado − Real). **[V]**
10. El apagón total del 25-02-2025 cae dentro de la prueba final. La regla de exclusión se fija antes
    de mirar. **[V]** el hecho; la regla es recomendación.

---

## 1. Diebold-Mariano con 24 horas correlacionadas

### 1.1 Qué dice la literatura

| Afirmación | Fuente | Estado |
|---|---|---|
| El DM es un test z asintótico de que la media del diferencial de pérdidas es cero; compara pronósticos, no modelos | Lago, Marcjasz, De Schutter y Weron (2021), *Applied Energy* 293, 116983, §5.5.1, ec. 10–11. arXiv:2008.08004 | **[V]** |
| En day-ahead las 24 horas se pronostican a la vez con la misma información, lo que puede violar la estacionariedad en covarianza del diferencial horario. Por eso recomiendan dos variantes: (a) univariada, 24 tests independientes, uno por hora; (b) multivariada, con el diferencial diario `Δ_d = ‖ε_d^A‖_p − ‖ε_d^B‖_p`, p = 1 o 2 | Ídem, §5.5.1, ec. 12 | **[V]** |
| La variante multivariada la introdujeron Ziel y Weron (2018), *Energy Economics* 70, 396–420 | Lago et al. citan "[57]" = Ziel y Weron 2018 (referencia leída en el PDF). No abrí el paper original | **[V]** la atribución; **[NV]** el detalle en el original |
| El estadístico que usan es `DM = √N · μ̂ / σ̂`, con σ̂ la **desviación estándar muestral** del diferencial: no hay corrección HAC | Ídem, ec. 11 | **[V]** |
| Recomiendan informar los dos tests unilaterales en vez del bilateral | Ídem | **[V]** |
| Giacomini-White (capacidad predictiva condicional) generaliza el DM: regresión de `Δ_d` sobre información de d−1 (constante y rezagos de `Δ`) | Ídem, §5.5.2, ec. 13–14 | **[V]** |
| El período de prueba debe ser de al menos un año; su benchmark usa dos | Ídem, §5.1 y lista de verificación final | **[V]** |
| Harvey, Leybourne y Newbold (1997), *Int. J. Forecasting* 13, 281–291: corrección de sesgo en muestra finita y comparar con t de Student con n−1 grados de libertad | Búsqueda web (resúmenes de terceros coinciden) | **[V]** la existencia y la idea |
| Fórmula HLN: `DM* = DM · √[(n + 1 − 2h + h(h−1)/n) / n]`, con varianza de largo plazo rectangular hasta el rezago h−1 | De memoria. Una lámina encontrada la escribe distinto (posible errata). **Contrastar con el paper antes de implementar**, o usar una implementación probada | **[NV]** |
| El DM y su variante HLN pueden dar varianza de largo plazo negativa en muestras chicas (núcleo rectangular) | Harvey, Leybourne y Whitehouse (2017), citado en resultados de búsqueda | **[V]** por resumen |

### 1.2 Tres precisiones para este proyecto

**a) Norma 1 = MAE diario.** `‖ε_d‖_1 = Σ_h |ε_{d,h}| = 24 · MAE_d`. El DM multivariado con p = 1 es
exactamente el DM sobre el Δ MAE diario que ya pide `SESION_ENERGIA.md` 4.2. No hay que elegir entre
"pérdida diaria" y "DM multivariado": son lo mismo. **[V]** (se sigue de la ec. 12).

**b) Falta el HAC.** La fórmula de Lago et al. supone que el diferencial diario no tiene correlación
serial. En precios puede ser razonable; en demanda no lo sé y hay motivos para dudar: los regímenes de
clima duran varios días, los feriados vienen en racimos y las caídas industriales persisten. **[NV]**:
hay que medir la ACF de `Δ_d` en validación. Mientras tanto, HAC siempre.

**c) Horizonte 2 en escala diaria.** Al emitir D (08:00 de D−1) el último día real completo es D−2.
El error de D−1 todavía no se observó, así que los errores de D−1 y D comparten información faltante.
En la lógica de DM/HLN, un pronóstico óptimo a h pasos tiene errores MA(h−1): aquí **h = 2** en días,
y la autocovarianza de orden 1 del diferencial es legítimamente distinta de cero. Consecuencias:
- el HAC necesita al menos 1 rezago diario, aun en el mejor caso;
- en Giacomini-White el condicionante válido es `Δ_{d−2}`, **no** `Δ_{d−1}` (que no existía a la hora
  de emitir);
- lo mismo vale para Christoffersen (§5.3) y para ACI (§5.4).

Estado: **[NV]** (derivación propia; no encontré una fuente que lo trate para demanda).

### 1.3 Recomendación concreta

| Decisión | Valor recomendado | Motivo |
|---|---|---|
| Unidad | Día operativo local D (las H_d horas de ese día van juntas) | Las 24 horas salen de una sola emisión |
| Pérdida diaria | `L_d = (1/H_d) Σ_h |e_{d,h}|` (MAE del día, MWh/h); segunda: MAPE del día | Coincide con la norma 1 de Ziel-Weron |
| Diferencial | `Δ_d = L_d(modelo) − L_d(rival)`; negativo = gana el modelo | Convención de 4.2 |
| Instrumento principal | IC 95 % por bootstrap de bloques (§2) | Ya fijado en 4.2 |
| DM (contraste cruzado) | `t = Δ̄ / √(LRV/n)`, `LRV = γ₀ + 2 Σ_{k=1}^{L} (1 − k/(L+1)) γ_k` (Bartlett), **L = 7**, referencia t(n−1) | L = 7 cubre el ciclo semanal y coincide con n^(1/3); Bartlett garantiza LRV ≥ 0 |
| Sensibilidad del DM | L ∈ {1, 14, 28}; se informa, no decide | L = 1 es el mínimo teórico con h = 2 |
| Por hora del día | 24 DM, cada uno sobre su serie diaria (n días), mismo HAC, **Holm** sobre las 24 | Variante univariada de Lago et al. |
| Por bloque horario | 3 DM sobre el MAE diario del bloque, Holm sobre 3 | B.8 |
| Bilateral o unilateral | IC bilateral 95 % (equivale a unilateral 2,5 %); informar además los dos p unilaterales | Evita elegir el lado después |

**Qué descartar:** el DM sobre la serie horaria agrupada (8.760 puntos) con varianza simple. Y también
la alternativa "HAC con rezagos ≥ 24" de 4.2: 24 rezagos horarios no cubren ni la dependencia entre
días vecinos ni la semanal (harían falta ≥ 168), y el diferencial horario no es estacionario en
covarianza (su varianza depende de la hora). La pérdida diaria resuelve ambas cosas. **[≠PLAN]**
(precisa 4.2: dejar solo la pérdida diaria).

---

## 2. Bootstrap de bloques para la serie diaria de pérdidas

### 2.1 Variantes

| Método | Idea | Fuente | Estado |
|---|---|---|---|
| Bloques móviles (MBB) | Remuestrea bloques solapados de largo b | Künsch (1989), *Ann. Statist.* 17 | **[NV]** |
| Bloques circulares (CBB) | Igual, envolviendo el final con el inicio: todos los días pesan lo mismo | Politis y Romano (1992) | **[NV]** |
| Estacionario (SB) | Largo de bloque geométrico con media b; la serie remuestreada es estacionaria | Politis y Romano (1994), *JASA* 89 | **[NV]** |
| Largo óptimo automático | `b = (2g²/d · n)^(1/3)`; constante distinta para SB y CBB | Politis y White (2004), *Econometric Reviews* 23, 53–70; corrección de Patton, Politis y White (2009), 28, 372–375 | **[V]** (documentación de `arch`) |
| Implementación | `arch.bootstrap.optimal_block_length(x)` devuelve `b_sb` y `b_cb`; el mismo paquete trae los tres bootstraps | arch.readthedocs.io | **[V]** |
| Tasa del largo óptimo para estimar varianza: b ∝ n^(1/3) | Hall, Horowitz y Jing (1995), *Biometrika* 82 | **[NV]** |

Con n = 365, n^(1/3) = 7,1; con n = 730, 9,0. **La semana es justo la regla de bolsillo.**

### 2.2 ¿Semana y mes como robustez es razonable?

- **Semana como principal: sí.** Además de calzar con n^(1/3), un bloque de 7 días consecutivos contiene
  cada día de la semana una vez. Así, cada réplica tiene la misma composición de días hábiles y fines de
  semana que la muestra. Lo mismo vale para cualquier múltiplo de 7. **[NV]** (argumento propio).
- **Mes calendario como segundo esquema: flojo.** Con bloques calendario no solapados quedan 12 (un
  año) o 24 (dos años) bloques. Con tan pocos conglomerados el IC percentil es inestable y tiende a
  quedar angosto. Sirve como alarma, no como medida. **[NV]** (resultado conocido de pocos
  conglomerados; no busqué la cita).
- **Mejor segundo esquema:** bloques **móviles o circulares de 28 días** (hay n − 27 bloques posibles,
  no 12), más un tercero de 14. Si los tres largos (7, 14, 28) cuentan la misma historia, la
  conclusión no depende del bloque.
- **Chequeo con datos de ajuste:** calcular `b_cb` de Politis-White sobre `Δ_d` de validación para cada
  comparación declarada. Si `b_cb ≤ 7`, se confirma el principal; si sale mayor, el principal pasa a ser
  el múltiplo de 7 inmediatamente superior, **y eso se fija antes de abrir la prueba**.

### 2.3 Detalles que conviene fijar

- **Pareado:** se remuestrean días; cada día arrastra las 24 horas del modelo, del rival y del real.
  Nunca se remuestrea cada modelo por separado.
- **Tipo de IC:** percentil, como en fútbol (`ratio_ci`). Suficiente con n ≥ 365.
- **B y semilla:** B = 10.000 (en fútbol B = 2.000 y una frase dependió de la semilla). Error de Monte
  Carlo del límite del IC ≈ `SE_boot · √(p(1−p)/B) / φ(z_p)`; con B = 10.000 es ≈ 3 % del SE
  (con B = 2.000, ≈ 6 %).
- **Regla de caso límite:** si un límite del IC queda a menos de 0,05·SE del cero (unas dos veces el
  error de Monte Carlo), el desenlace se
  redacta como "no se distingue (límite)", sin reintentar con otra semilla.
- **Estacionalidad:** el error es mayor en invierno, así que `Δ_d` es heterocedástico por estación. Con
  años completos el bootstrap circular lo tolera; con un período parcial (por ejemplo, 6 meses en vivo)
  el IC solo vale para esas estaciones y hay que decirlo.

---

## 3. IC para cocientes (skill y Δ % MAE)

- **Estimador:** cociente de sumas, no promedio de cocientes diarios.
  `skill = 1 − Σ_{d,h}|e^m| / Σ_{d,h}|e^r|`, `Δ%MAE = −100 · skill`.
- **Bootstrap pareado de bloques:** en cada réplica se remuestrean bloques de días, se recalculan las
  dos sumas con **los mismos días** y se guarda el cociente. IC = percentiles 2,5 y 97,5. El percentil
  es invariante a transformaciones monótonas, así que da lo mismo trabajar con R, 1 − R o log R.
- **Contraste por método delta** (para detectar errores de implementación): con `R = m̄ / r̄`,
  `Var(R) ≈ (1/r̄²) · [Var(m̄) − 2R·Cov(m̄, r̄) + R²·Var(r̄)]`, o más simple
  `Var(R) ≈ LRV(m_d − R·r_d) / (n · r̄²)`, usando el mismo HAC del §1.3. Debe quedar a ±10–15 % del SE
  del bootstrap.
- **Lectura conjunta:** "IC de Δ MAE excluye el cero" e "IC del cociente excluye 1" son casi
  equivalentes, pero no idénticos. Declarar **uno** como criterio (recomiendo el cociente, porque los
  umbrales de B.10 están en porcentaje) y el otro como informativo.
- **Umbrales con margen** (10 % y 15 %): ver §6.4; hay que decir si el umbral se exige a la estimación
  puntual o al límite del IC.
- Para MAPE el procedimiento es idéntico con `APE_{d,h}` en vez de `|e_{d,h}|`.

Estado: **[NV]** como conjunto (práctica estándar y mismo esquema de `ratio_ci` de fútbol; la fórmula
delta es derivación de manual).

---

## 4. MAPE oficial y métricas de la norma técnica

### 4.1 Fórmula del reporte mensual

Fuente: *Reporte Pronóstico Centralizado de Demanda, diciembre 2024*, Departamento Pronósticos del CEN
(`coordinador.cl/wp-content/uploads/2025/03/Reporte_mensual_demanda_202412.pdf`), página de
introducción, leída como imagen.

| Afirmación | Estado |
|---|---|
| `Error Porcentual Absoluto = |Demanda Real SEN − Demanda Pronosticada SEN| / Demanda Real SEN · 100`, con ambas en MWh/h | **[V]** |
| "Posterior se utiliza la información para calcular el MAPE promedio por hora, día y tipo de día" | **[V]** |
| `BIAS = Demanda Real SEN − Demanda Pronosticada SEN` (en MWh; positivo = subestimación) | **[V]** |
| "Demanda real" = estimación: generación bruta de todas las centrales informada en OpReal, menos flujos en diversas subestaciones | **[V]** |
| El pronóstico evaluado es el enviado a la programación de corto plazo, emitido un día antes, 168 h; solo se evalúan las primeras 24 h | **[V]** |
| Diciembre 2024: hora de mayor MAPE = 15 h (2,28 %); peor día = domingo 8 (4,17 %); mejor día = sábado 21 (0,76 %); perfil horario de 24 valores impreso en el gráfico | **[V]** |
| El reporte cita los artículos 77 y 83 del Decreto 125 como base | **[V]** |
| El reporte no menciona días ni horas excluidos | **[V]** para dic-2024; **[NV]** para otros meses (revisar febrero de 2025) |

**[≠PLAN]** (a favor): B.8 dice "MAPE con la misma fórmula del reporte oficial" como si hubiera que
descubrirla. Ya está: es el MAPE estándar con el real en el denominador.

### 4.2 Lo que sigue ambiguo y cómo distinguirlo con datos

| Variante | Opciones | Cómo se distingue |
|---|---|---|
| Agregación mensual | Media de todos los APE horarios del mes vs. media de los MAPE diarios | Solo difieren en días de 23/25 h o con horas faltantes: comparar en abril y septiembre |
| Serie "real" | `demanda_sistema_real` de la API, versión provisoria vs. definitiva; con o sin carga de baterías | Calcular con cada versión guardada (`descargado_el`) y ver cuál reproduce el perfil horario |
| Versión del pronóstico | El emitido en D−1 vs. una reprogramación del mismo día | Si mi MAPE sale **menor** que el oficial con igual forma, la serie de la API incluye reprogramaciones |
| Etiqueta horaria | Hora 1–24 (fin de intervalo) vs. 0–23 (inicio); hora local vs. UTC | Correr la serie ±1 h: la hora de mayor MAPE debe caer en la 15 y el perfil de 24 valores debe calzar |
| Exclusiones | Fallas, apagón, datos faltantes | El peor y el mejor día del mes deben coincidir en fecha y valor |
| Redondeo | 1 decimal en gráficos, 2 en el texto | Tolerancia de ±0,05 en valores de gráfico |

**Recomendación:** la prueba de reproducción (Bronce, B3) no debe usar solo el escalar mensual con
tolerancia de 0,2 puntos. Un desfase de una hora o una versión distinta del real pueden mover el MAPE
mensual menos que eso. Usar la **huella completa** que el reporte imprime: los 24 MAPE por hora, los
~30 MAPE por día, la fecha del peor y del mejor día y el signo del sesgo. Criterio sugerido: error
absoluto medio de la huella horaria < 0,1 puntos y coincidencia de fechas del peor y mejor día, en al
menos 3 meses de estaciones distintas. **[≠PLAN]** (endurece Bronce y el test de 4.1).

### 4.3 Indicadores de la norma técnica

Fuente: *Norma Técnica de Coordinación y Operación del SEN*, capítulo 2 "Programación de la Operación"
(CNE, versión 2025.03), leída en texto.

| Afirmación | Estado |
|---|---|
| Art. 2-145: `EA_i = (Σ_c d^est_{i,c} − Σ_c d^real_{i,c}) / Dmax` [%], con Dmax = "demanda máxima horaria en MW del periodo a analizar" | **[V]** |
| `RMSE_n = √(Σ EA_i² / (n·Δ))`, `MAE_n = Σ|EA_i| / (n·Δ)`, `BIAS_n = Σ EA_i / (n·Δ)`; n = horas evaluadas, Δ = datos por hora | **[V]** (el PDF extrae las fórmulas desordenadas; la estructura es inequívoca) |
| Art. 2-146: el Coordinador debe incluir estos indicadores en el Informe Mensual y publicar la información necesaria para recalcularlos | **[V]** |
| Art. 2-142: mismos indicadores para las proyecciones de cada cliente libre, normalizados por su consumo máximo horario | **[V]** |
| La proyección centralizada debe hacerse al menos una vez al día, antes de la etapa PCP, con horizonte ≥ 10 días | **[V]** |

Consecuencias:
- **Signo del sesgo opuesto al del reporte:** norma = estimado − real; reporte = real − pronóstico.
  Publicar siempre con la convención escrita al lado. **[V]**
- **Coincide con B.8** en la normalización por demanda máxima. **[V]**
- Como `Dmax ≥` toda demanda horaria, `MAE_norma < MAPE` siempre; a ojo, `MAE_norma ≈ MAPE × factor de
  carga`. No son comparables entre sí. **[NV]** (aritmética propia).
- `Dmax` es común a los dos pronósticos en una comparación pareada: el skill con MAE de la norma es
  idéntico al skill con MAE en MWh/h. No aporta un test nuevo, solo una escala.
- `Dmax` depende del período: fijar que se calcula sobre el mismo período evaluado y con la misma
  serie real.

---

## 5. Evaluación probabilística

### 5.1 Métricas

| Métrica | Definición | Fuente | Estado |
|---|---|---|---|
| Pinball | `ρ_τ(y, q) = (y − q)·(τ − 1{y < q})` | Koenker y Bassett (1978) | **[NV]** |
| CRPS por cuantiles | `CRPS ≈ (2/K) Σ_k ρ_{τ_k}(y, q_{τ_k})` con cuantiles equiespaciados | Gneiting y Ranjan (2011); Laio y Tamea (2007) | **[NV]** |
| Interval score (Winkler) | `IS_α = (u − l) + (2/α)(l − y)·1{y < l} + (2/α)(y − u)·1{y > u}` | Winkler (1972); Gneiting y Raftery (2007), *JASA* 102 | **[NV]** |
| Cobertura y ancho medio | Fracción de horas dentro; `ū − l̄` | — | — |
| Las pérdidas propias (pinball, CRPS, energy score) sirven como pérdida del DM | Lago et al. (2021), §5.5.1 | **[V]** |

Notas:
- El CRPS por cuantiles con pocos niveles (por ejemplo 19, de 5 % a 95 %) **no** es el CRPS exacto:
  ignora las colas. Llamarlo "CRPS por cuantiles (K = …)" y no compararlo con CRPS de otras fuentes.
- Todas se agregan **por día** (media de las H_d horas) y se comparan con la misma maquinaria de §1–§3:
  Δ diario, bootstrap de bloques, DM con HAC.
- El oficial no publica intervalos. Rival probabilístico justo: el oficial más cuantiles empíricos de
  sus errores pasados por hora y tipo de día (ventana móvil que respete la compuerta). Sin ese rival,
  el pinball propio no tiene vara.
- Winkler se informa en MWh/h y dividido por la demanda media, para que sea legible entre estaciones.

### 5.2 Cuánto ruido tiene la cobertura (y por qué importa para Plata)

Los aciertos dentro de un día están muy correlacionados (si el día viene alto, fallan varias horas
seguidas). Sea `c_d` la cobertura del día (fracción de horas dentro) y `s` su desviación estándar entre
días. Entonces `SE(cobertura) ≈ s · √(VIF / n)`.

| s (DE de la cobertura diaria) | n = 365: SE | P(caer en 88–92 % estando bien calibrado) | n = 730: SE | P |
|---|---|---|---|---|
| 0,12 | 0,8 pts | 99 % | 0,5 pts | ≈ 100 % |
| 0,18 | 1,2 pts | 92 % | 0,8 pts | 99 % |
| 0,25 | 1,6 pts | 79 % | 1,1 pts | 92 % |

Supuestos: VIF = 1,5 (autocorrelación entre días), aproximación normal. **[NV]** (cálculo propio; `s`
hay que medirlo en validación). Si `s` fuera 0,25, un modelo perfectamente calibrado reprobaría Plata
uno de cada cinco años solo por azar.

### 5.3 Calibración condicional: Christoffersen adaptado

| Afirmación | Fuente | Estado |
|---|---|---|
| Christoffersen (1998), *Int. Economic Review* 39: tests LR de cobertura incondicional, independencia (Markov de orden 1) y cobertura condicional; suponen que, bajo H0, los aciertos son Bernoulli i.i.d. | De memoria | **[NV]** |
| Ese supuesto vale para pronósticos a un paso. Aquí falla dos veces: las 24 horas de un día comparten emisión, y entre días el horizonte es 2 (§1.2c). Aplicar el test de independencia a la serie horaria rechazaría a un modelo bien calibrado | Derivación propia | **[NV]** |
| Alternativa por regresión: test tipo "dynamic quantile" de Engle y Manganelli (2004), *JBES* 22 | De memoria | **[NV]** |

**Adaptación recomendada** (recomendación propia, sin fuente directa):
1. **Cobertura incondicional:** IC por bootstrap de bloques (7 días) de la media de `c_d`. Se cumple si
   el nominal cae dentro del IC. Es el mismo código de §2.
2. **Cobertura condicional por grupos declarados antes** (invierno JJA, feriados y vísperas, horas de
   punta, días de cambio brusco de temperatura): cobertura e IC de bloques por grupo; Holm sobre el
   número de grupos. Grupos con menos de ~30 días se informan como descriptivos.
3. **Dependencia temporal, por hora del día:** para cada hora h, regresión lineal de
   `I_{d,h} − (1 − α)` sobre constante, `I_{d−2,h}` (no d−1: no estaba disponible), indicador de
   invierno y de feriado; Wald con errores HAC (L = 7); Holm sobre las 24 horas. H0: todos los
   coeficientes son cero.
4. **Asimetría:** fallas por arriba y por abajo por separado (un intervalo de 90 % debería fallar ≈ 5 %
   por cada lado). El sesgo estacional del oficial sugiere que aquí aparecen los problemas.

### 5.4 Conformal adaptativo

| Afirmación | Fuente | Estado |
|---|---|---|
| ACI: `α_{t+1} = α_t + γ·(α − err_t)`, con `err_t = 1` si el real cae fuera del intervalo | Gibbs y Candès (2021), "Adaptive Conformal Inference Under Distribution Shift", arXiv:2106.00170, NeurIPS 2021 | **[V]** |
| Garantía (Prop. 4.1): `|(1/T) Σ err_t − α| ≤ (max{α₁, 1 − α₁} + γ) / (T·γ)`, con probabilidad 1 y sin supuestos sobre los datos | Ídem | **[V]** |
| En sus experimentos usan γ = 0,005 | Ídem | **[V]** |
| Zaffran, Féron, Goude, Josse y Dieuleveut (2022), "Adaptive Conformal Predictions for Time Series", ICML, PMLR 162:25834–25866: analizan el efecto de γ en la eficiencia (casos intercambiable y AR), proponen **AgACI** (agregación en línea de varios ACI con distintos γ, sin parámetro que ajustar) y lo prueban en precios day-ahead | Página de PMLR y arXiv:2202.07282 | **[V]** |
| Un γ grande reacciona más rápido pero produce más intervalos infinitos o inútiles; AgACI evita elegirlo | Recuerdo del paper; el resumen no lo detalla | **[NV]** |
| En su caso de estudio tratan cada hora del día como una serie aparte | Recuerdo | **[NV]** |
| Otras variantes: DtACI (Gibbs y Candès 2022), conformal PID (Angelopoulos, Candès y Tibshirani 2023), CF-RNN con Bonferroni para trayectorias (Stankevičiūtė et al. 2021) | De memoria | **[NV]** |

**Implicación 1: la garantía de ACI vuelve casi automática la banda de Plata.** Con T = 8.760 horas,
γ = 0,005 y α₁ = 0,1, la cota es `(0,9 + 0,005) / (8.760 · 0,005) = 2,07` puntos. Es decir, un ACI
horario con retroalimentación inmediata queda dentro de 88–92 % **por construcción**, aunque el modelo
de base sea malo (lo paga con intervalos anchos o infinitos). **[V]** la aritmética sobre la cota
verificada. Por eso la cobertura marginal no puede ser el único criterio probabilístico. **[≠PLAN]**

**Implicación 2: aquí la retroalimentación llega tarde.** Al emitir D solo se conocen los aciertos
hasta D−2 (más la madrugada provisoria de D−1). La actualización de α llega con 2 días de retraso y en
lotes de 24. Con k actualizaciones pendientes, α puede pasarse hasta k·γ más allá de [0, 1] y la cota
se afloja a aproximadamente `(max{α₁, 1 − α₁} + (k + 1)·γ) / (T·γ)`. **[NV]** (derivación propia,
análoga a la demostración original; no la encontré publicada). Dos diseños posibles:
- un ACI por hora del día (24 series, T = 365 por año, retraso de 2 pasos): con γ = 0,05 la cota por
  hora es ≈ (0,9 + 0,15) / 18,25 ≈ 5,8 puntos al año, pero la cobertura agregada de las 24 queda
  mucho más cerca del nominal;
- un ACI común con k ≈ 48–72 horas pendientes: cota ≈ 2,6–2,9 puntos al año.

El test de compuerta debe cubrir también este estado: `α_t` usado para D no puede depender de aciertos
con `disponible_desde` posterior a la compuerta.

**Implicación 3: cobertura por hora no es cobertura de la trayectoria.** Plata mide cobertura marginal
horaria. Una banda que contenga las 24 horas a la vez con 90 % es otro objeto, mucho más ancho
(Bonferroni: 1 − α/24 por hora). Decir explícitamente cuál se publica.

**Qué medir, entonces:** cobertura marginal (necesaria, no suficiente), cobertura condicional (§5.3),
Winkler y pinball contra el rival probabilístico, fracción de intervalos infinitos o recortados, y
ancho medio relativo a la demanda.

---

## 6. Pre-registro y potencia

### 6.1 Fórmulas

Sea `Δ_d` el diferencial diario de MAE (modelo − rival), con desviación estándar `s_Δ` y n días.

- `SE(Δ̄) = s_Δ · √(VIF / n)`, con `VIF = 1 + 2 Σ_k ρ_k` (para AR(1): `(1 + φ)/(1 − φ)`).
  En la práctica: `SE = √(LRV / n)` con el HAC del §1.3, o la DE de las réplicas del bootstrap.
- **Escalado** de ajuste a prueba: `SE_prueba = SE_ajuste · √(n_ajuste / n_prueba)`.
- **MDE** (bilateral 5 %, potencia 80 %): `MDE = (1,96 + 0,84) · SE = 2,8 · SE`. Unilateral 5 %:
  `2,49 · SE`.
- **Potencia** para un efecto real δ: `Φ(δ/SE − 1,96) + Φ(−δ/SE − 1,96)`.
- **n necesario** para detectar δ: `n = VIF · (2,8 · s_Δ / δ)²`.

Para anticipar `s_Δ` antes de tener modelos, en unidades relativas al MAE del rival:
`s_Δ / MAE_r ≈ CV · √(2·(1 − ρ))`, donde `CV` es el coeficiente de variación del MAE diario y `ρ` la
correlación entre los MAE diarios de los dos pronósticos (suponiendo dispersión parecida).

Entonces: **`SE% ≈ CV · √(2(1 − ρ)) · √(VIF / n)`**.

Estado: **[NV]** (fórmulas estándar de potencia para medias pareadas; la descomposición es propia).
Coincide con la regla "MDE = 2,8·SE" de `SESION_ENERGIA.md` 4.2.

### 6.2 Supuestos de la tabla

| Parámetro | Valor central | Rango | De dónde sale |
|---|---|---|---|
| CV del MAE diario | 0,45 | 0,40–0,55 | Diciembre 2024 oficial: media 1,9 %, mínimo 0,76 %, máximo 4,17 %; colas de 5–10 % según B.1.5. **Estimación a ojo: medir en B3** |
| ρ entre MAE diarios (modelo vs. oficial) | 0,5 | 0,3–0,7 | Supuesto. Comparten los días difíciles (clima, feriados), pero no la información ni el método |
| ρ entre dos modelos propios | 0,9 | — | Supuesto: comparten datos y variables |
| VIF | 1,5 | 1,3–2,0 | Equivale a φ ≈ 0,2 en el diferencial diario. Supuesto |
| Nivel y potencia | 5 % bilateral; MDE al 80 % | — | 4.2 |

**Todo esto es [NV]: son supuestos explícitos, no mediciones.** La tabla es para dimensionar, no para
citar. En B5 se reemplaza por el SE real medido en validación.

### 6.3 Tabla de potencia (efectos en % del MAE del rival)

| Escenario | n (días) | SE | MDE (80 %) | Potencia 3 % | 5 % | 10 % | 15 % |
|---|---|---|---|---|---|---|---|
| **A. Base, vs. oficial** (CV 0,45; ρ 0,5; VIF 1,5) | 365 | 2,9 % | **8,1 %** | 18 % | 41 % | 93 % | ≈ 100 % |
| | 730 | 2,0 % | **5,7 %** | 31 % | 69 % | ≈ 100 % | ≈ 100 % |
| B. Favorable (CV 0,40; ρ 0,7; VIF 1,3) | 365 | 1,9 % | 5,2 % | 37 % | 77 % | ≈ 100 % | ≈ 100 % |
| | 730 | 1,3 % | 3,7 % | 63 % | 97 % | ≈ 100 % | ≈ 100 % |
| C. Adverso (CV 0,55; ρ 0,3; VIF 2,0) | 365 | 4,8 % | 13,5 % | 10 % | 18 % | 55 % | 88 % |
| | 730 | 3,4 % | 9,5 % | 14 % | 31 % | 84 % | 99 % |
| D. Entre modelos propios (CV 0,45; ρ 0,9; VIF 1,3) | 365 | 1,2 % | 3,4 % | 70 % | 99 % | ≈ 100 % | ≈ 100 % |
| | 730 | 0,9 % | 2,4 % | 94 % | ≈ 100 % | ≈ 100 % | ≈ 100 % |

Lectura:
- Contra el oficial, **3 % no es detectable** ni con dos años; **5 %** es una moneda al aire con un año
  y razonable con dos solo si los errores están bien correlacionados; **10 %** se detecta salvo en el
  escenario adverso con un año; **15 %** casi siempre.
- Las ablaciones entre modelos propios (escenario D) sí pueden resolver diferencias de 3–5 %.
- Los desgloses heredan `√(n_total / n_sub)`: invierno (≈ 92 días por año) tiene SE ≈ 2 veces mayor.
  En el escenario A con un año, el MDE de invierno es ≈ 16 %; con dos, ≈ 11 %. Por mes, ≈ 28 %.
  **Los desgloses mensuales no pueden ser criterios con significancia.**
- Seis meses en vivo (Platino, n ≈ 183): MDE ≈ 11–12 % en el escenario A.

### 6.4 Lo que la potencia le dice a B.10

Escenario A, un año (SE ≈ 2,9 %):

| Lectura del criterio Oro | Efecto real necesario para cumplirlo con 80 % de probabilidad |
|---|---|
| IC excluye el cero (hay mejora) | ≈ 8 % |
| Estimación puntual ≥ 10 % **y** IC excluye el cero | ≈ 12,4 % (con efecto real de 10 %, se cumple el 50 % de las veces) |
| Todo el IC por encima de 10 % (superioridad con margen) | ≈ 18 % |

Con dos años (SE ≈ 2,0 %) los valores bajan a ≈ 5,7 %, 11,7 % y 15,7 %.

**[≠PLAN]** B.10 no dice cuál de las tres lecturas vale ni si "12 meses" son los de la prueba final
completa (que tiene 24). Recomendación: lectura del medio (puntual ≥ 10 % e IC bajo cero) sobre **toda**
la prueba final, sin elegir ventana; y escribir en la ficha que, si el efecto real es de 10 %, la
probabilidad de Oro es de alrededor de 50 %.

### 6.5 Cómo fijar criterios (plantilla de pre-registro)

1. **Una comparación principal por nivel**, con muestra, métrica, estimador, IC y umbral escritos.
2. **Criterios conjuntivos** ("supera al ingenuo **y** al LightGBM mínimo"): cada test al 5 % sin
   corrección; exigir que todos rechacen ya es conservador (principio de intersección-unión). **[NV]**
3. **Criterios disyuntivos o exploratorios** ("mejora en alguna hora / mes / zona"): Holm sobre la
   familia declarada, o se informan como descriptivos.
4. **Potencia antes de cruzar:** SE con validación, escalado a la n de prueba, MDE y potencia para el
   efecto esperado. Si el efecto esperado queda bajo el MDE, se dice en la ficha.
5. **Redacciones para todos los desenlaces** (ya exigido en 4.2), incluyendo "los tres largos de bloque
   no coinciden" y "bootstrap y DM discrepan".
6. **Reglas de datos fijadas antes:** versión del real (provisoria o definitiva), exclusiones, días de
   cambio de hora, horas faltantes de cualquiera de los dos pronósticos.
7. **Un solo candidato declarado** antes de abrir la prueba (como en la ficha 008 de fútbol). Si se
   declaran varios, Holm o SPA (§7).

---

## 7. Comparaciones múltiples y Model Confidence Set

| Afirmación | Fuente | Estado |
|---|---|---|
| Holm (1979), *Scand. J. Statist.* 6: procedimiento secuencial que controla la tasa de error por familia, uniformemente más potente que Bonferroni y válido bajo cualquier dependencia | De memoria | **[NV]** |
| Model Confidence Set: Hansen, Lunde y Nason (2011), *Econometrica* 79(2), 453–497. Devuelve el conjunto de modelos que contiene al mejor con confianza 1 − α, eliminando secuencialmente con bootstrap de bloques | Nombre y autores en la documentación de `arch`; cita completa de memoria | **[V]** / **[NV]** |
| SPA (Hansen 2005), mejora del Reality Check (White 2000): ¿algún modelo de un conjunto supera al benchmark, descontando la búsqueda? StepM (Romano y Wolf 2005): cuáles | Documentación de `arch` | **[V]** |
| Implementación en Python: `arch.bootstrap.MCS(losses, size, reps, block_size, …)`, `SPA(benchmark, models, …)`, `StepM(…)` | arch.readthedocs.io (firmas parciales) | **[V]** |

Uso recomendado:
- **Holm:** familias cerradas y declaradas: 24 horas; 3 bloques horarios; grupos de cobertura
  condicional; lista de ablaciones de B.8 (7 comparaciones).
- **MCS:** en **validación**, sobre la matriz días × expertos de MAE diario, con bloque 7 y nivel 10 %.
  Sirve para decidir qué expertos entran a la agregación y para publicar "estos modelos son
  indistinguibles". Es descriptivo: no es un criterio de éxito. Con muchos expertos muy correlacionados
  el MCS suele quedar grande; eso es información, no un fracaso.
- **SPA con el oficial como benchmark:** solo si en la prueba final se presentan varios candidatos. Lo
  preferible es llegar con uno solo, congelado, y no necesitarlo.
- **Maldición del ganador:** elegir el mejor de M en validación y reportar su ventaja en la misma
  validación la infla. La ventaja se mide en datos que no participaron de la selección.

---

## 8. Errores comunes que invalidan una comparación contra un operador

| # | Error | Cómo se evita aquí | Estado |
|---|---|---|---|
| 1 | **Distinta información:** usar el rezago de 24 h, clima observado o datos corregidos que el operador no tenía a las 08:00 de D−1 | Test de compuerta y mutante con control de poder (4.1). Ya está en el plan | Plan |
| 2 | **Ventaja de información del operador:** comparar contra una serie "programada" que incluye reprogramaciones intradía | Reproducir la huella del reporte (§4.2). Si mi MAPE del oficial sale menor que el publicado, la serie no es la de D−1 | **[NV]**: riesgo ya anotado en B.5 |
| 3 | **Distinto "real":** evaluar al modelo con el real definitivo y citar el MAPE oficial calculado con el provisorio, o al revés | Los dos pronósticos se puntúan siempre contra la **misma** versión. Dos marcadores (provisorio y definitivo), cada uno completo. Declarar cuál decide | Plan (B.9) + recomendación |
| 4 | **El "real" es una estimación** (generación bruta menos flujos) y su definición puede cambiar (baterías, autoconsumo) | Marcar quiebres de definición; evaluar por tramos si hay un cambio | **[V]** la definición |
| 5 | **Entrenar con el definitivo y evaluarse con el provisorio** (o al revés) sin saberlo | Guardar versiones; medir la diferencia provisorio − definitivo y compararla con el Δ MAE que se quiere detectar. Si es del mismo orden, la comparación no resuelve | Recomendación |
| 6 | **Días de cambio de hora:** días de 23 y 25 horas; hora duplicada promediada o perdida; desfase de 1 h en medio año | Unidad = día local con H_d horas; tests de 4.1. Fechas recientes: 06-09-2025 (verano), 04-04-2026 (invierno), 05-09-2026. Sensibilidad excluyendo esos días | **[V]** las fechas (prensa); la de abril de 2025 **[NV]** |
| 7 | **Días excluidos después de mirar:** quitar el día malo propio | Lista de exclusiones definida por una fuente externa (estudios de falla del Coordinador) y antes de la prueba. Resultado con y sin exclusiones | Recomendación |
| 8 | **Apagón del 25-02-2025** (15:16, pérdida del 100 % de la demanda): con el real cerca de cero el APE explota y un solo día domina el MAPE del mes | Regla escrita antes: las horas con el sistema en falla (según el estudio de falla) se excluyen para ambos. Revisar cómo lo trató el reporte oficial de febrero de 2025 | **[V]** el hecho; **[NV]** el tratamiento oficial |
| 9 | **Horas faltantes de uno solo:** el modelo no emitió y se evalúa sobre menos horas | Muestra pareada: una hora cuenta solo si existen modelo, rival y real. Una emisión faltante del modelo en vivo cuenta como falla, no se omite | Recomendación |
| 10 | **Pseudo-replicación:** tratar 8.760 horas como independientes | Unidad diaria, bloques, HAC (§1–§2) | — |
| 11 | **Métrica distinta a la del objetivo:** entrenar a MAE y compararse en MAPE, o a la inversa | MAE es la métrica de decisión; MAPE se informa por comparabilidad. El MAPE castiga más las horas de baja demanda (madrugada) | **[NV]** |
| 12 | **Selección en la muestra de evaluación:** hiperparámetros, pesos de agregación o γ de ACI ajustados con datos de la prueba | `dev_limit()`, SHA congelados y protocolo de 4.3. Lago et al. lo listan como error frecuente (optimización ex post) | **[V]** (Lago §5.7) |
| 13 | **Período corto o conveniente:** evaluar unas semanas o elegir los 12 mejores meses | Mínimo un año completo (Lago et al.); usar toda la prueba final | **[V]** |
| 14 | **Comparar contra el MAPE del reporte en vez de recalcular:** otros días, otra versión | El rival se recalcula siempre con mis datos, en las mismas horas | Recomendación |
| 15 | **Corrector del oficial presentado como modelo independiente** | Dos categorías separadas con umbrales distintos (ya en B.10) | Plan |
| 16 | **Ajustes manuales del operador:** el oficial puede tener intervención humana en feriados y eventos | No es un error, pero explica por qué puede ganar en días raros. Desglosar | **[NV]** |
| 17 | **Hora de emisión real del oficial:** si emite antes de las 08:00, mi compuerta le da ventaja a mi modelo | Verificar la hora de publicación en B1. La norma solo dice "al menos una vez al día y previo a la etapa PCP" | **[V]** el texto de la norma; la hora efectiva **[NV]** |

---

## 9. Protocolo de evaluación recomendado (para copiar a las fichas)

```
## Evaluación (fijada antes de mirar)

Unidad y muestra
- Unidad estadística: día operativo local D (H_d = 23, 24 o 25 horas).
- Muestra pareada: horas con pronóstico del modelo, pronóstico del rival y real. Días con menos de
  20 horas válidas se excluyen para ambos.
- Real: versión [definitiva al AAAA-MM-DD | provisoria vigente en D+1]. Ambos pronósticos se puntúan
  contra la misma versión. La otra versión se informa como segundo marcador.
- Exclusiones (lista cerrada, de fuente externa, anterior a la mirada): horas en falla según estudios
  de falla del Coordinador (incluye 25-02-2025). Se informa con y sin exclusiones; decide "sin".
- Días de cambio de hora: incluidos; sensibilidad sin ellos.

Métricas puntuales
- Decisión: MAE (MWh/h). Comparabilidad: MAPE oficial = media de |real − pron| / real · 100 por hora.
- Norma técnica: RMSE, MAE y BIAS de (pron − real) / Dmax, con Dmax del período evaluado.
- Sesgo con signo declarado: reporte = real − pron; norma = pron − real.
- Pérdida diaria: L_d = media de |e_{d,h}| sobre las horas del día. Δ_d = L_d(modelo) − L_d(rival).
- Skill = 1 − Σ|e_modelo| / Σ|e_rival| (cociente de sumas).

Incertidumbre
- Principal: bootstrap de bloques circulares de días, pareado, bloque = 7 días, B = 10.000, semilla 0,
  IC percentil 95 %, para Δ MAE, Δ MAPE y skill.
- Robustez: bloques de 14 y 28 días. Se informa el largo de Politis-White (b_cb) medido en validación.
- Contraste: Diebold-Mariano sobre Δ_d con varianza HAC (Bartlett, L = 7), t(n−1); sensibilidad
  L ∈ {1, 14, 28}. Contraste del cociente por método delta.
- Caso límite: si un límite del IC queda a menos de 0,05·SE del umbral, se redacta "no se distingue
  (límite)". No se repite con otra semilla.
- Por hora del día (24) y por bloque horario (3): mismo procedimiento sobre la serie diaria de cada
  uno, con Holm dentro de cada familia.
- Desgloses por mes, tipo de día y zona: descriptivos (sin significancia).

Probabilístico
- Pinball por cuantil y CRPS por cuantiles (K = …), agregados por día; Δ contra el rival
  probabilístico (oficial + cuantiles empíricos de sus errores) con el mismo bootstrap.
- Intervalos de 80 %, 90 % y 95 %: cobertura (IC de bloques), fallas por arriba y por abajo, ancho
  medio, Winkler, fracción de intervalos infinitos o recortados.
- Cobertura condicional en grupos declarados: invierno (JJA), feriados y vísperas, horas de punta,
  cambio brusco de temperatura. Holm sobre los grupos.
- Dependencia: por hora del día, regresión de (acierto − nominal) sobre constante, acierto de D−2,
  invierno y feriado; Wald con HAC (L = 7); Holm sobre 24.
- ACI / AgACI: el estado α usado para D solo depende de aciertos disponibles en la compuerta.

Potencia (antes de cruzar)
- SE de Δ̄ en validación (bootstrap) → SE_prueba = SE_val · √(n_val / n_prueba) → MDE = 2,8 · SE.
- Potencia para el efecto esperado: Φ(δ/SE − 1,96). Si δ esperado < MDE, se declara aquí.

Criterio y redacciones
- Criterio: [p. ej. skill puntual ≥ 0,10 e IC 95 % de Δ MAE entero bajo cero, bloque 7].
- Redacciones escritas para: cumple; IC a favor pero el puntual no alcanza el umbral; puntual alcanza
  pero el IC incluye el cero; en contra; los largos de bloque discrepan; bootstrap y DM discrepan;
  provisorio y definitivo discrepan; no se distingue.
- Candidato único declarado: [nombre + SHA]. Si hay más de uno: Holm sobre los candidatos.
```

---

## 10. Qué cambia en el plan

| # | Dónde | Cambio propuesto | Tipo |
|---|---|---|---|
| 1 | B.8 "MAPE con la misma fórmula del reporte oficial" | La fórmula está verificada: `|Real − Pron| / Real · 100` por hora y luego promedio. Lo pendiente es la serie, la versión y el etiquetado horario | Confirma y acota |
| 2 | B.10 Bronce y test "Reproducir el MAPE oficial" (4.1) | Reproducir la **huella** (24 valores por hora, MAPE por día, fecha del peor y mejor día), no solo el escalar mensual ± 0,2. Al menos 3 meses de estaciones distintas | Endurece |
| 3 | 4.2 "pérdida diaria o HAC con rezagos ≥ 24" | Dejar solo la pérdida diaria, con HAC **diario** L = 7. Quitar la alternativa horaria | Corrige |
| 4 | 4.2 "segundo esquema de bloques (mes)" | Cambiar mes calendario (12–24 bloques) por bloques circulares de 14 y 28 días; agregar chequeo Politis-White en validación | Corrige |
| 5 | 4.2 B y semilla | B = 10.000 y regla explícita de caso límite | Precisa |
| 6 | B.10 Oro "MAE ≥ 10 % menor en 12 meses con DM significativo" | Escribir la lectura: puntual ≥ 10 % **e** IC bajo cero, sobre toda la prueba final (24 meses). Anotar que con efecto real de 10 % la probabilidad de cumplir es ≈ 50 % | Desambigua |
| 7 | B.10 Oro "mejor en los meses de invierno" | Definir como Δ MAE puntual < 0 en JJA agrupado. No exigir significancia (MDE ≈ 11–16 %) ni mes a mes | Desambigua |
| 8 | B.10 Plata "MAPE anual ≤ oficial" | Es un criterio puntual: con modelos iguales se cumple el 50 % de las veces. Mantenerlo si se quiere, pero informar el IC; alternativa: no inferioridad con margen declarado | Advierte |
| 9 | B.10 Plata "cobertura real entre 88 % y 92 %" | Con ACI es casi automática (cota de 2,07 puntos por año); sin ACI puede fallar por azar (8–21 % según la dispersión). Agregar: cobertura condicional en grupos declarados y Winkler mejor que el rival probabilístico | Corrige |
| 10 | B.8 Probabilísticas | Definir el rival probabilístico (oficial + cuantiles empíricos de sus errores); llamar "CRPS por cuantiles (K)"; aclarar que la cobertura es marginal por hora, no de trayectoria | Completa |
| 11 | B.8 / B.7 nivel 5 (ACI) | El estado de ACI entra al test de compuerta: actualización con retraso de 2 días. Evaluar AgACI para no elegir γ | Completa |
| 12 | B.8 métricas de la norma | Citar art. 2-145 y 2-146 de la NT (cap. Programación de la Operación, 2025.03). Signo del sesgo opuesto al del reporte | Precisa |
| 13 | B.8 "DM global y por bloque horario" | Agregar Holm por familia (24 horas, 3 bloques) y dejar los desgloses por mes y tipo de día como descriptivos | Completa |
| 14 | B.9 champion/challenger "tras 30 días en vivo, si aporta" | 30 días no tienen potencia (MDE ≈ 12 % incluso entre modelos propios). Redactar como control de sanidad (no rompe nada), no como evidencia de mejora | Corrige |
| 15 | B.10 Platino "sostenido 6 meses en vivo" | Con n ≈ 183 el MDE es ≈ 11–12 %. Definir "sostenido" como puntual a favor y sin evidencia en contra, no como significancia | Desambigua |
| 16 | 4.3 / B.11 prueba final | Fijar antes: versión del real que decide, lista de exclusiones (apagón 25-02-2025), tratamiento de días de cambio de hora, candidato único | Completa |
| 17 | B.5 fase B5 | Reemplazar la tabla de potencia de §6.3 por la medida: CV del MAE diario del oficial, ρ con cada modelo, ACF de Δ_d | Tarea nueva |
| 18 | B.7 / B.10 selección de expertos | MCS (`arch.bootstrap.MCS`, bloque 7) en validación como herramienta descriptiva; SPA solo si se llega a la prueba con más de un candidato | Completa |

---

## 11. Fuentes

**Abiertas y leídas en esta sesión**
- Lago, Marcjasz, De Schutter, Weron (2021). *Forecasting day-ahead electricity prices: A review of
  state-of-the-art algorithms, best practices and an open-access benchmark.* Applied Energy 293,
  116983. https://arxiv.org/abs/2008.08004 (PDF, §5.1, §5.5, §5.7 y lista de verificación).
- Coordinador Eléctrico Nacional, Depto. Pronósticos. *Reporte Pronóstico Centralizado de Demanda,
  diciembre 2024.* https://www.coordinador.cl/wp-content/uploads/2025/03/Reporte_mensual_demanda_202412.pdf
- CNE. *Norma Técnica de Coordinación y Operación del SEN, capítulo Programación de la Operación*
  (2025.03), art. 2-141 a 2-146.
  https://www.cne.cl/wp-content/uploads/2025/04/2025.03-PROGRAMACION-DE-LA-OPERACION.pdf
- Gibbs y Candès (2021). *Adaptive Conformal Inference Under Distribution Shift.*
  https://arxiv.org/abs/2106.00170 (regla de actualización, Prop. 4.1, γ).
- Zaffran, Féron, Goude, Josse, Dieuleveut (2022). *Adaptive Conformal Predictions for Time Series.*
  ICML, PMLR 162:25834–25866. https://proceedings.mlr.press/v162/zaffran22a.html (solo resumen).
- `arch` (Python): `optimal_block_length` y comparaciones múltiples (MCS, SPA, StepM).
  https://arch.readthedocs.io/en/latest/bootstrap/generated/arch.bootstrap.optimal_block_length.html
  https://arch.readthedocs.io/en/latest/multiple-comparison/multiple-comparison-reference.html
- Ziel y Weron (2018), Energy Economics 70, 396–420, doi:10.1016/j.eneco.2017.12.016: ficha
  bibliográfica verificada; contenido conocido a través de Lago et al.
- Prensa sobre el apagón del 25-02-2025 y los cambios de hora de 2025–2026 (biobiochile.cl,
  cnnchile.com, 24horas.cl, meteored.cl).

**Citadas de memoria, sin abrir (todo lo marcado [NV])**
Diebold y Mariano (1995); Harvey, Leybourne y Newbold (1997); Giacomini y White (2006); Künsch (1989);
Politis y Romano (1992, 1994); Hall, Horowitz y Jing (1995); Holm (1979); Hansen, Lunde y Nason (2011);
Hansen (2005); White (2000); Christoffersen (1998); Engle y Manganelli (2004); Gneiting y Raftery
(2007); Gneiting y Ranjan (2011); Winkler (1972); Koenker y Bassett (1978); Stankevičiūtė et al.
(2021); Gibbs y Candès (2022); Angelopoulos, Candès y Tibshirani (2023).

**No se pudo abrir**
- Documentación de `epftoolbox` (404 en las rutas probadas). La implementación del DM se infiere de la
  ecuación 11 del paper, no del código.
- Reportes oficiales de otros meses (en particular febrero de 2025): no revisados.
