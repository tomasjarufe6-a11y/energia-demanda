# SÍNTESIS de la investigación inicial (2026-12-13)

Fuentes: informes `01`–`11` de esta carpeta y la revisión independiente `REVISION.md`
(revisor estadístico, veredicto "acepta con reservas"). Aquí quedan las **decisiones**: qué se
adopta, qué se descarta y por qué, y la lista de correcciones al PLAN. Si una cifra de aquí no
calza con su informe, manda el informe.

---

## 1. Lo que cambió respecto del PLAN (lo esencial)

1. **La API v1/v2 del Coordinador está congelada desde mayo de 2026**; lo vivo es v3/v4
   (`sipub.api.coordinador.cl/<recurso>/v3|v4/findByDate`). La clave SIP funciona: probé
   `generacion-real/v3` el 2026-12-13 (HTTP 200, datos de diciembre de 2026). (01)
2. **La demanda real agregada no está en la API viva** (hallazgo negativo, por confirmar con el
   Swagger). Hay que reconstruirla desde la generación y calibrarla contra la serie oficial.
   (01; REVISION §3c)
3. **La definición de demanda real cambió el 7-10-2025**: hasta el 6-10 incluía la carga de las
   baterías (SAE); desde el 7-10 se excluye para la programación. Es un quiebre estructural de
   un orden de magnitud mayor que el error del oficial al mediodía. (02 §4; REVISION C1–C3)
4. **El oficial es mejor de lo que decía el PLAN**: MAPE mensual de 1,3 % a 4,3 %, con un promedio
   anual de ~2,2 % en 2020–2024 y de 2,66 % en 2025. Fórmula: promedio de |real − pron| / real
   sobre las horas del mes (consistente con jun-2026; se verifica con datos). (02)
5. **Clima archivado fiel solo desde el 2024-03-14** (Single Runs, ECMWF IFS 00z de D−1).
   Historical Forecast y `previous_day1` **filtran** información posterior a la compuerta.
   (04)
6. **Términos de uso del Coordinador**: el sitio prohíbe "herramientas automatizadas para extraer
   datos masivos (scraping) sin autorización expresa"; permite el uso personal o académico. (01 §5)
7. **Potencia**: con un año de prueba, el MDE contra el oficial es ≈ 8 %. "Oro = 10 % con DM"
   era casi una moneda, y "Plata = cobertura 88–92 %" no discrimina con ACI. (06; REVISION §3d)
8. **Literatura**: lo que más rinde con una compuerta como la nuestra es GAM + Kalman (pesos de
   efectos congelados) + corrección con los datos de la mañana + agregación de 5–10 expertos;
   el oficial como ancla requiere control de pérdida. Un modelo independiente rara vez le gana
   a un operador bueno (EnergyBench: −4 % en promedio). (03, 08, 10, 11)

---

## 2. Decisiones

### D1. Verificación del día 1 con la clave (bloquea el diseño fino)
Antes de construir la serie: Swagger; un día por endpoint; si el v1 aún sirve fechas antiguas,
descargarlo; profundidad y versión del pronóstico v4; si `generacion-real` trae la carga de BESS y
desde cuándo. En curso (sondeo del ingeniero de datos, ≤ 80 llamadas). Resultado en
`docs/fuentes.md`.

### D2. Términos de uso y autorización
- Tomás envía una **solicitud escrita al Coordinador** (borrador en `docs/solicitud_cen.md`):
  uso académico, endpoints, volumen, frecuencia; además pide la serie horaria oficial de demanda
  real y la confirmación de la definición sin SAE.
- Mientras no haya respuesta:
  - solo la API con la clave propia;
  - como máximo 60 consultas/hora y una cada 4 s;
  - carga histórica solo de `generacion-real` y del pronóstico, por tramos;
  - **sin** retiros por barra (H3 espera);
  - nada automatizado contra Qlik ni contra el sitio web;
  - los PDF de los reportes y la serie mensual oficial los baja Tomás a mano (bastan unos 8 reportes).
- El recolector diario en GitHub Actions (≈ 3–6 llamadas/día) se enciende con la API y la clave
  propia, que es el canal que el Coordinador ofrece para esto; si la respuesta del CEN lo
  prohíbe, se apaga y el marcador pasa a mensual.
- Datos crudos fuera del repo público. La web publica solo pronósticos y métricas propias, con
  la fuente citada.

### D3. Serie objetivo: dos series
`demanda_con_sae` y `demanda_sin_sae` (= con SAE − carga de BESS) para toda la historia. Contra el
oficial se puntúa con la **definición vigente en cada fecha** (con SAE hasta el 6-10-2025; sin SAE
desde el 7-10-2025). Octubre de 2025 no se usa para reproducir nada. B.5.6 pasa a obligatorio.
Primera prueba con datos: hora del máximo en jun–ago de 2024/2025/2026, salto del perfil de
11–15 h alrededor del 7-10-2025 y MAPE del oficial contra cada candidata.

### D4. Dato real que decide
La **serie oficial definitiva**. La reconstrucción solo opera (rezagos y nowcast) y da el
marcador provisorio, y antes debe pasar la compuerta **G-recon** (en el solape con la oficial:
sesgo por hora ≤ 0,10 %, error absoluto medio horario ≤ 0,30 % y MAPE mensual del oficial a
≤ 0,15 puntos). Sin serie oficial para la prueba, el techo declarado es Plata y Oro queda
pendiente del vivo.

### D5. Serie del rival
Comprobar si lo guardado es la PCP de D−1 o una reemisión, reproduciendo la huella horaria
del reporte. Si mi MAPE del oficial sale **menor** que el publicado, la serie tiene información
posterior y Bronce falla. Desde el primer día se guarda la **primera versión** de cada
pronóstico con `descargado_el`. Buscar `Nod_Load.csv` en `programa.coordinador.cl`.

### D6. Particiones (esquema A; fijado hoy, antes de descargar demanda)
| Tramo | Fechas | Uso |
|---|---|---|
| Ajuste | 2018-01-01 → 2024-03-14 | Entrenar, prototipar; números "clima perfecto" |
| Validación-selección | 2024-03-15 → 2025-03-31 (382 d; la corrida 00z del 2024-03-13 no está archivada) | Walk-forward con Single Runs; aquí se elige todo |
| Ensayo general | 2025-04-01 → 2025-09-30 (183 d) | Una mirada por candidato; protocolo completo |
| Embargo | 2025-10-01 → 2025-11-30 | Quiebre SAE; no se puntúa; estados en línea se asientan |
| **Prueba final** | **2025-12-01 → 2026-11-30 (365 d)** | Una definición (sin SAE); una mirada por versión |
| Vivo | desde el primer sello | Platino; confirma H6 y H10 |

Implementado en `src/energia/split.py` (`dev_limit()` = 2025-03-31; el ensayo y la prueba se
abren con frase). Costo: MDE ≈ 8,1 % en vez de 5,7 %; se compensa con un análisis agrupado
prueba + 12 meses de vivo, pre-registrado. Construir la serie del rival en el período de prueba
(reproducir los MAPE de dic-2025 a jun-2026) se permite porque no involucra predicciones
propias: se registra en `reports/miradas.json` como "mirada R (solo rival)" y la serie queda
congelada con SHA antes de B5.

### D7. Criterios de éxito (reemplazan a B.10; se congelan en B3 tras medir el SE)
Definiciones comunes: muestra = la prueba entera; compuerta 08:00 de D−1; clima ECMWF 00z de
D−1; dato real = serie oficial definitiva; unidad = día local; exclusiones de una lista cerrada
y externa fijada antes; skill S = 1 − Σ|e_modelo| / Σ|e_oficial|; IC 95 % por bootstrap circular
de bloques de 7 días, B = 10.000, semilla fija; robustez con bloques de 14 y 28 días y DM sobre
la pérdida diaria (HAC Bartlett, L = 7); un solo candidato congelado por versión.

- **Bronce** (los tres): (1) reproducción del MAPE del oficial en dic-2024, jun-2025, ago-2025,
  dic-2025, mar-2026 y jun-2026 a ≤ 0,15 puntos en cada mes, diferencia media de los 24 MAPE
  horarios ≤ 0,10 puntos, y coincidencia del peor y del mejor día en ≥ 5 de 6; (2) IC del Δ MAE
  bajo cero contra el ingenuo semanal con compuerta **y** contra el LightGBM mínimo;
  (3) compuerta G-recon cumplida.
- **Plata** (los dos): (1) límite superior del IC de MAE_modelo / MAE_oficial < **1,075**;
  (2) intervalo de 90 %: cobertura 88–92 %, ≤ 0,5 % de intervalos infinitos, Winkler mejor que el
  rival probabilístico (oficial + cuantiles empíricos 5/95 % de sus errores por hora y tipo de
  día, ventana de 365 días hasta D−2) con IC a favor, y cobertura 85–95 % en ≥ 3 de 4 grupos
  (jun–ago, feriados y vísperas, 18–22 h en punta, 11–15 h).
- **Oro** (versión independiente; los cuatro): (1) límite inferior del IC del skill > 0;
  (2) skill puntual ≥ **5 %**; (3) Δ MAE puntual negativo en jun–ago; (4) P90 del MAPE diario
  menor que el del oficial. Si los bloques de 14/28 días o el DM discrepan en el signo:
  "Oro con reserva". *Mención "Oro 10"* si el skill puntual es ≥ 10 %.
- **Versión con el oficial como experto (aporte)**: Oro 1 y 2 contra el oficial; IC del skill
  contra el **corrector simple congelado** (media por hora de la semana + AR) a favor; skill
  puntual no negativo en ninguno de los tres bloques horarios.
- **Platino**: primeros 183 días sellados: skill puntual en vivo > 0; IC del skill agrupado
  prueba + vivo > 0; ≥ 97 % de días con sello antes de las 08:00 (un día sin sello se puntúa con
  el ingenuo semanal).
- **Escape pre-declarado**: si el SE medido en validación implica un MDE > 10 % en la prueba, la
  ficha lo dice antes de cruzar y el análisis confirmatorio pasa a ser el agrupado prueba + vivo.

Bajar Oro de "10 % con DM" a "IC > 0 y ≥ 5 % puntual" lo hace más fácil: queda dicho así. A cambio,
el error de tipo I queda acotado en 2,5 % y nada depende de una lectura elegida después. Con SE de
2,9 %, un efecto real de 10 % cumple Oro el 93 % de las veces.

### D8. Protocolo estadístico
Pérdida diaria; bloques circulares de 7/14/28 días; B = 10.000; DM con HAC L = 7 (se elimina "HAC
horario ≥ 24"); Holm dentro de las familias de 24 horas y 3 bloques; desgloses por mes, tipo de día
y zona solo descriptivos; potencia (MDE = 2,8·SE) medida en ajuste y anotada antes de cruzar.
Días de cambio de hora (corregido al implementar el calendario, 2026-12-13): el día de **23 h es el domingo** de septiembre y el de **25 h es el sábado** de abril (se repiten las 23:00 locales); el 05 y la revisión decían "domingos" para ambos. Regla para la hora fantasma de la API en la ingesta.

### D9. Clima
Única fuente que decide en backtest: **Single Runs, ECMWF IFS 00z de D−1** (desde 2024-03-14),
pedida en UTC. `previous_day2` (varios modelos) para la dispersión entre modelos. Historical
Forecast solo como "oráculo" etiquetado (techo de clima perfecto). En vivo: misma corrida 00z
(regla fija; se registra `last_run_availability_time` desde el primer día). 18 puntos agregados
en macrozonas, con pesos de retiros regulados cuando estén disponibles (y población mientras
tanto); Santiago (Quinta Normal, la estación que nombra el oficial) como referencia.
Corrección del pronóstico de temperatura con su error pasado (H2b).

### D10. Versiones provisorias y disponibilidad de la demanda pasada
Regla fijada por la sesión principal el 2026-12-13 (precisa la recomendación de la revisión):
- **Backtest:** la demanda de la hora t (día local d) tiene `disponible_desde` = 08:00 local del
  día d+1, es decir, el día D−2 completo está disponible en la compuerta de D (con ≥ 8 h de margen)
  y **nada de D−1** (no se usa la madrugada de D−1). Es la misma información que tiene el oficial.
- El backtest usa la versión final de D−2 (no hay provisorias históricas): sesgo optimista a mi
  favor, acotado y medido en vivo: se registra la revisión provisorio → final durante 60 días y, si
  el MAE de la revisión de D−2 supera el 10 % del MAE del oficial, se repite el backtest con ese
  ruido inyectado como análisis de sensibilidad pre-declarado.
- H7 (nowcast con la madrugada de D−1) se evalúa solo en vivo.

### D11. Diseño informado por la prueba (declaración)
H6, H10 y la hipótesis del mediodía nacieron de reportes de 2025–2026. Queda escrito en cada
ficha; su confirmación es el vivo.

### D12. Exclusiones (lista cerrada, externa)
Apagón del 25-02-2025 (horas afectadas excluidas; 26-02 a 19-03-2025 marcado como evento);
octubre de 2025 (embargo); eventos EAF/ENS del Coordinador. Se reporta con y sin exclusiones;
decide "sin".

### D13. Modelos: el camino al mejor modelo
Orden de construcción, cada pieza con ficha:
1. **Pisos:** ingenuo semanal con compuerta; promedio de 4 semanas; **corrector simple del
   oficial** (media por hora de la semana + AR, estilo Möbius).
2. **Baselines serios:** vanilla de Tao Hong + recencia; LightGBM mínimo (réplica justa del repo
   chileno, con compuerta) y LightGBM completo; lasso por horizonte (mejor modelo individual de Ziel).
3. **Núcleo:** GAM (base de splines propia) + **Kalman sobre 10–20 pesos de efectos congelados**,
   Q por verosimilitud en ajuste, sin EM; validado contra `viking-kalman`. Corrección
   autorregresiva de residuos con los datos disponibles en la compuerta.
4. **Familias distintas:** días parecidos (k-vecinos) para feriados raros; Chronos-2 (y Chronos-3
   mini sin entrenar) como experto opcional; N-HiTS solo si sobra tiempo.
5. **Agregación:** BOA / ML-Poly propios (validados contra `opera` exportado una vez), suavizados
   entre horas, pool de 5–10 expertos, con la mediana de expertos como piso. Versión
   independiente y versión con el oficial (combinación convexa con piso).
6. **Incertidumbre:** cuantiles sobre residuos + ACI (h = 2 días de retraso).
7. **Chile:** horas punta con `anunciado_el`; feriados + elecciones (no están en `holidays`);
   componente de carga de BESS; solar distribuido (capacidad × radiación, al estilo AEMO).
8. **Descartados:** TimesFM 3.0 (pesos no comerciales), TabPFN-TS (envía datos a la nube),
   `pygam` en producción (sin mantenimiento; choca con scipy), `rpy2`, Prophet.

### D14. Comparación final contra modelos existentes (pedido de Tomás)
En el mismo backtest con compuerta y clima archivado, y sobre la prueba final:
- el **oficial** del Coordinador;
- el **repo chileno** (Crisvela67) reimplementado **con y sin compuerta** (para mostrar cuánto de
  su 2,25 % viene de la temperatura observada y del rezago de 24 h);
- réplica del **ganador IEEE post-COVID** (GAM + Kalman + agregación, de Vilmarest y Goude);
- réplica del enfoque de **Ziel** (lasso por horizonte + BOA suavizado);
- **corrector simple** del operador (Möbius) e ingenuo semanal.
Para el contexto internacional, la métrica común es la **mejora relativa frente al ingenuo
semanal con la misma compuerta** (EnergyBench: FR 0,31, NL 0,62, BE 0,83, DE-LU 0,85), más win
rate horario, % de horas con error > 5 % y acierto de la hora del peak. Tabla final en
`reports/comparacion_final.md` y en la web.

### D15. Herramientas
Python 3.12; `pandas<3`, `scipy<1.17` (ya fijado); `statsforecast`, `lightgbm`, `scikit-learn`,
`statsmodels`, `scoringrules`, `arch` (bootstrap); DM, BOA, Kalman y ACI propios con tests.
`neuralforecast`/torch CPU y `chronos-forecasting` en un grupo opcional. Web: Astro 7, Tailwind 4,
ECharts 6, `deploy-pages`. La predicción sellada es la de GitHub Actions.

### D16. Web
Portada: titular con el MW de mañana y su rango; marcador con IC y la muestra; gráfico con el
real de las últimas 24–48 h. Bandas explicadas en frecuencias ("9 de cada 10 días"); diferencia
de error en vez de dos curvas; dotplot de 20 puntos para el peak; cobertura junto al ancho;
sello con hora y commit; accesibilidad (aria, decals, Okabe-Ito). Fútbol: una sola página.

---

## 3. Lo que sigue abierto
- Hora real de emisión del oficial (pista: "actualizada a las 4 am").
- Términos propios de la API (portal con certificado roto).
- Cuál de las dos "demandas" es la del v1.
- Profundidad y versión del histórico del pronóstico oficial.
- Si el portal nuevo expone la Base de Programación (`Nod_Load.csv`).
- Numeración de horas en días de 23 y 25 horas en cada fuente.

## 4. Correcciones al PLAN (aplicadas en `PLAN.md`, versión 4.0)
1. B.0, B.1.5, B.10: MAPE oficial 1,3–4,3 %; ~2,2 % anual (2020–2024) y 2,66 % (2025).
2. B.1.4: las baterías sí aparecen en los reportes; quiebre de definición el 7-10-2025.
3. B.1.4: horas punta 2020 solo junio–julio; 2026 abril–agosto; umbral de 300 kW por Res. Ex. 58/2024.
4. B.2: el repo Crisvela67 usa temperatura observada de la misma hora y test de 365 días (~2024).
5. B.2: covariables en modelos fundacionales: −13 % a +4 % (no "≤ 10 %").
6. B.4.1: rutas v3/v4; v1/v2 congeladas; límites (una consulta cada 3–4 s; 60/h documentado).
7. B.4.2: Single Runs ECMWF 00z desde 2024-03-14; Historical Forecast y `previous_day1` filtran.
8. B.7: `opera` no tiene versión Python; `pygam` fuera de producción; Chronos-3 existe.
9. B.8: particiones del esquema A; protocolo D8.
10. B.10: criterios D7.
11. Sección 7: "Enhancing Energy System Models Using Better Load Forecasts" (arXiv 2302.11017) es
    de Möbius et al., no de Kazmi y Tao.
