# 12 — Qué mide `demanda_sistema_real` (v2) y qué serie usa el Coordinador para su MAPE

Fecha: **2026-12-15**. Autor: subagente investigador. Estados: **verificado** (lo leí en la fuente o lo medí con datos locales), **no verificado** (inferencia o prueba indirecta), **contradice el plan**.

No llamé a la API. Usé solo datos locales: `data/interim/coordinador/*` (generación por central agregada, `demanda_neta`, `pronostico_sistema`), las páginas crudas de `generacion-real/v3` y `demanda-real-estimada/v4` y la exportación Qlik (`data/raw/manual/52026c4f-….xlsx`, 01-07 → 30-09-2026). Del caché v2 solo había **2018-01-01 → 2018-02-25** (56 días). Los archivos de diciembre de 2024 que usó la sesión principal ya no están en disco. Por eso, para diciembre de 2024 parto de los cocientes horarios que informó la sesión principal. Los scripts están en `C:\Users\tomas\AppData\Local\Temp\claude\s\683008281535\scratchpad\inv12\` (`a1.py` … `a11.py`).

Abreviaturas: `gen` = Σ `gen_real_mw` de `generacion-real/v3` (incluye las filas BESS "Retiro"); `ret` = carga de baterías (BESS "Retiro"); `iny` = descarga de baterías (BESS "Inyección"); `retiros` = Σ `medida_kwh` de `demanda-real-estimada/v4` (tipos R, L y L_D, con signo cambiado y pasado a MWh).

---

## Resumen

1. **La serie que el Coordinador evalúa ("Demanda Real SEN") es el consumo de los clientes (Σ de retiros), no la demanda bruta.** Hay tres comprobaciones:
   - La **suma de retiros** de `demanda-real-estimada/v4` reproduce la demanda sistémica real de la app Qlik con un MAPE horario de **0,07–0,48 %** en 7 días completos de jul–sep 2026. En 5 de esos días, sin ningún ajuste, queda bajo 0,25 %. — **verificado** (medición propia)
   - El reporte del pronóstico la define como *"una aproximación de los MWh que consumen los clientes libres y regulados … generación bruta … menos los flujos en diversas subestaciones"*. — **verificado** ([R-2024-12], [R-2025-08], [R-2025-10], [R-2026-06], p. 2)
   - En diciembre de 2024, las máximas semanales del reporte (≈10.074–10.862 MWh/h) calzan con **0,93 × (gen − ret)** (10.373–10.936) y no con la generación (11.154–11.759). El MAPE del pronóstico v4 contra 0,93 × (gen − ret) da **1,98 %**, frente al **1,9 %** oficial. — **verificado** (aritmética propia con números publicados); que sea exactamente la serie oficial: **no verificado**
2. **`demanda_sistema_real` v2 es la "demanda bruta" (OpReal), muy parecida a la generación bruta.** En 2018 es `gen_bruta_mwh − 42 MW`, plano en las 24 h (cociente 1,0049). En diciembre de 2024, la real v2 estimada calza con **0,985 × (gen − ret − iny)**, es decir, la generación **sin ninguna fila BESS** (CV entre horas 0,5 %, contra 2,3 % de gen − ret). — 2018: **verificado**; dic-2024: **no verificado** (estimación indirecta)
3. **De la real v2 a la serie evaluada se pasa así:** se descuenta ~6–9 % de la generación conectada a transmisión (pérdidas + consumos propios; el descuento es mayor en las horas térmicas), se suma la descarga de baterías y, desde el 7-10-2025, se resta la carga. Eso explica tanto el ~5 % de nivel como la forma horaria (≈ 0 % de 21 a 24 h, porque ahí la descarga BESS compensa).
4. **Ni los PMGD ni el net billing explican la brecha.** La generación PMGD entra con coeficiente ≈ 1,0 en la serie evaluada, y sacarla empeora el ajuste de 1,4 % a 6,0 %. — **verificado**

---

## 1. Definiciones escritas

| Serie | Definición | Fuente | Estado |
|---|---|---|---|
| `demanda_sistema_real` (API v2, §5.18) | Campos `fecha`, `hora`, `demanda [MWh]`; sin definición | Guía API SIP 2022-11, https://www.coordinador.cl/wp-content/uploads/2023/08/CEN-Guia-Usuario-Api-SIP-2022-11.pdf (leída 2026-12-15) | verificado |
| Demanda Real (web) | *"Demanda bruta de energía eléctrica del SEN. Fuente de origen: Plataforma Operación Real / Balance de Transferencias de Energía."* Subserie i: *"Demanda Sistémica Real (Plataforma Operación Real)"*. Las series ii–iii son los retiros del Balance de Transferencias | Diccionario B43-DIN-01/04, p. 5–6, https://www.coordinador.cl/wp-content/uploads/2022/11/B43-DIN-04-Diccionario-de-Datos-Web-SIP.pdf (leído 2026-12-15) | verificado |
| Demanda programada | *"Fuente de origen: Datos procesados desde Pronóstico centralizado de demanda."* | Mismo diccionario, §5.2.1.1 | verificado |
| "Demanda real" del reporte del pronóstico | Consumo de clientes libres y regulados ≈ generación bruta OpReal menos flujos en subestaciones; *"sujetos a ajustes futuros según el balance físico final elaborado por el equipo de Transferencias"* | [R-2024-12] https://www.coordinador.cl/wp-content/uploads/2025/03/Reporte_mensual_demanda_202412.pdf ; [R-2026-06] https://www.coordinador.cl/wp-content/uploads/2026/07/Reporte_mensual_demanda_jun.pdf (leídos 2026-12-15) | verificado |
| Cambio del 7-10-2025 | *"se corrige la formulación del dato real de consumo quitando la carga de SAE"*; antes contaban *"los retiros registrados de SAE, tanto desde la red como desde la componente de generación de centrales con almacenamiento"* | [R-2025-10] https://www.coordinador.cl/wp-content/uploads/2025/11/Reporte_mensual_demanda_Oct.pdf | verificado |

Lectura: el diccionario llama "demanda bruta" a la serie OpReal (la que sirve `demanda_sistema_real`), mientras que el reporte evalúa contra el "consumo de clientes". **Son dos conceptos distintos con nombres parecidos.** La web pública dice "Demanda sistémica real" para lo que hoy es, en los números, la suma de retiros (§3). — inferencia: **no verificado** que la web haya cambiado de serie; la coincidencia sí está **verificada** para jul–sep 2026.

Búsqueda web sin resultado útil sobre una definición formal de "demanda sistémica real" (búsqueda del 2026-12-15; solo devolvió normas generales, p. ej. https://www.cne.cl/wp-content/uploads/2021/08/NT-de-Coordinacion-y-Operacion-del-SEN.pdf).

---

## 2. `demanda_sistema_real` v2 ≈ generación bruta (sin baterías)

**2018 (56 días, caché v2 local):** — **verificado**
- `gen_bruta_mwh` (demanda-neta) / real v2 = **1,0049**, con cocientes horarios entre 1,004 y 1,006. La diferencia es ≈ **42 MW constantes** en las 24 horas. Diariamente, el cociente va de 1,001 a 1,008.
- Programada v2 / real v2 = **0,982**, plano por hora (0,975–0,989). MAPE de la programada = **3,06 %**. No hay reporte oficial de 2018 para comparar (los reportes empiezan en 2020; ver 02 §3.1).

**Diciembre de 2024 (estimación indirecta):** — **no verificado**
Tomé real_v2_h ≈ pron_v4_h / r_h, donde r_h son los cocientes programada/real de la sesión principal, y lo comparé con la generación media por hora. Usé 504 horas completas.

| Candidata | Cociente real v2 estimada / candidata, por hora | CV entre horas |
|---|---|---|
| gen | 0,915–0,985 (cae a 0,92 de 21 a 24 h) | 2,1 % |
| gen − ret | 0,915–0,990 | 2,3 % |
| **gen − ret − iny** | **0,975–0,995** | **0,5 %** |
| gen − 2·ret | 0,915–1,037 | 3,5 % |

La real v2 se comporta como la **generación de las centrales no BESS**. Esa serie cuenta como demanda la energía solar que cargó baterías y no cuenta la descarga. Además queda ~1,5 % bajo esa generación (en 2018, solo 0,5 %). La sesión principal midió `gen_bruta / real v2 = 1,025` en el mes, coherente con restar ret + iny (≈ 1,4 % + 1,4 % de la generación en dic-2024). **Prueba directa pendiente:** cuando el caché v2 llegue a dic-2024, ajustar `real_v2 ~ gen − ret − iny` hora a hora.

---

## 3. La serie oficial reciente es la suma de retiros

**Alineación horaria (hallazgo lateral):** la exportación Qlik marca el **inicio** de la hora. Con `inicio = marca` el ajuste da 0,90 %; con `inicio = marca − 1 h`, 2,78 %. También verifiqué que `demanda-real-estimada/v4` viene en **UTC−4 fija todo el año**: en septiembre calza con la Qlik sin desfase y con la generación con +1 h. Las dos cosas están **verificadas** con datos. Hay que revisar que la calibración de la bitácora del 13-12 haya usado esta convención.

**Retiros vs Qlik** (7 días completos, 40–41 páginas por día, ≈400.000 filas por día): — **verificado**

| Día | MAPE horario | Sesgo | Peor hora |
|---|---|---|---|
| 2026-07-02 | 0,091 % | −0,09 % | 0,31 % |
| 2026-07-08 | 0,149 % | −0,15 % | 0,51 % |
| 2026-07-14 | 0,227 % | −0,23 % | 0,80 % |
| 2026-08-12 | 0,484 % | −0,48 % | 0,99 % |
| 2026-08-16 | 0,382 % | −0,38 % | 1,14 % |
| 2026-09-17 | 0,068 % | — | — |
| 2026-09-22 | 0,068 % | — | — |

Participación de cada tipo: R 41 %, L 41 %, L_D 17 %. El sesgo negativo de agosto (retiros algo bajo la Qlik) puede venir de versiones distintas del balance (**no verificado**).

**Qlik vs generación (1.100 horas completas, 01-07 → 05-09-2026):** — **verificado**

| Modelo | MAPE |
|---|---|
| k × gen (k = 0,80) | 14,3 % |
| k × (gen − ret) (k = 0,86) | 7,3 % |
| **k × (gen − 2·ret) (k = 0,930)** | **1,38 %** |
| k × (gen − 2·ret − PMGD) | 6,0 % |
| Regresión por tecnología sin constante | 0,88 % (ajuste en julio y prueba en agosto: 1,47 %, sesgo +0,76 %) |

Coeficientes de la regresión por tecnología: carbón 0,91; gas 0,90; hidro 0,93; eólica 0,92; solar grande 0,95; **PMGD solar 1,03**; descarga BESS 0,97; carga BESS −0,91.

El cociente retiros / (gen − 2·ret) va de **0,908 de noche a 0,945 al mediodía**. El descuento es mayor en las horas térmicas y casi nulo en los PMGD, que inyectan en distribución. Eso es compatible con **pérdidas de transmisión + consumos propios**. No pude separar cuánto aporta cada uno. — **no verificado**

---

## 4. Contraste con el MAPE oficial (pronóstico v4)

Cociente pron_v4 / generación por mes, solo con horas completas:

| Mes | n | pron/(gen−ret) | pron/(gen−2ret) | MAPE pron vs 0,93·(gen−ret) | Oficial |
|---|---|---|---|---|---|
| 2024-12 | 504 | 0,922 | 0,936 | **1,98** | **1,9** |
| 2025-06 | 336 | 0,925 | 0,945 | 2,04 | 2,5 |
| 2025-08 | 264 | **0,964** | 0,992 | 4,12 | 3,3 |
| 2025-09 | 191 | **0,977** | 1,004 | 5,36 | 3,1 |
| 2025-12 | 384 | 0,925 | 0,960 | 3,84 (3,60 con −2ret) | 2,4 |
| 2026-03 | 336 | 0,925 | 0,968 | 3,62 (4,20) | 1,8 |
| 2026-06 | 336 | 0,900 | 0,952 | 5,17 (2,81) | 2,3 |

- Diciembre de 2024 se reproduce (1,98 contra 1,9). En los demás meses, el proxy de generación con un k fijo no basta: k varía entre meses, y en ago–sep 2025 el pronóstico apunta a un nivel 4–5 % más alto, quizás por la carga SAE "desde la componente de generación" que el reporte de oct-2025 menciona. — **no verificado**
- Máximas semanales de dic-2024 [R-2024-12, anexo]: el reporte da valores entre 10.074 y 10.862 MWh/h (semanas 49–52 de 2023 y 2024; el emparejamiento exacto con cada año no está verificado). Mis cálculos: 0,93·(gen−ret) = 10.373 / 10.736 / 10.895 / 10.936; gen−ret = 11.154–11.759; la real v2 estimada ≈ 11.000–11.600. — **verificado** el orden de magnitud
- Junio de 2026 [R-2026-06]: la máxima semanal de la semana 24 es **11.845 MWh/h**, mientras que el "récord" del informe de operación es 14.157,5 (= gen − ret). La serie del pronóstico queda ~16 % bajo esa métrica de operación. — **verificado** (con mis datos de 4 días de esa semana: 0,93·(gen−2ret) = 11.233)
- Pronóstico v4 vs Qlik, 01–10-07-2026 (alineado): MAPE 5,0 %, cociente 1,034, sin forma horaria. Los días 7–10 sobreestiman entre 7 % y 10 %. No hay oficial publicado de julio para comparar.

---

## 5. Hipótesis

| Hipótesis | Veredicto | Estado |
|---|---|---|
| (a) La real v2 incluye PMGD o net billing y la evaluada no | **Rechazada**. Los PMGD entran en las dos (coef. ≈ 1,0 en la evaluada; sacarlos lleva el ajuste de 1,4 % a 6,0 %). El net billing no se ve en ninguna de las dos | verificado (PMGD); net billing no verificado |
| (b) Pérdidas de transmisión | **Probable, como parte** del descuento de 6–9 % | no verificado |
| (c) Consumos propios | **Probable, como parte** (descuento térmico 9–10 % contra solar 5 %) | no verificado |
| (d) Baterías | **Sí, y explica la forma horaria.** La v2 excluye la descarga BESS (cuenta la carga de forma implícita); la evaluada suma la descarga y, desde el 7-10-2025, resta la carga | dic-2024 no verificado; 2026 verificado |
| (e) La evaluada es la demanda de clientes (retiros) | **Sí**: la suma de retiros = Qlik con MAPE 0,07–0,48 %; el reporte habla de "consumo de clientes" | verificado (2026); 2024 no verificado |
| (f) Cambio de definición en el tiempo | **Sí, al menos dos.** (1) Quitar la carga SAE desde el 7-10-2025. (2) En 2018, la programada estaba solo 1,8 % bajo la real v2 y sin forma; en dic-2024, 4,9 % bajo y con forma. El objetivo del pronóstico pasó de casi "bruta" a "retiros" en algún momento entre 2018 y 2024 (fecha desconocida) | (1) verificado; (2) no verificado |
| ¿La programada v2 es la PCP de D−1? | **No resuelto.** Contra la real v2 no es comparable. Falta la prueba contra la suma de retiros | no verificado |

---

## Qué cambia en el plan

1. **Objetivo del modelo:** la serie objetivo es la **suma de retiros (R + L + L_D) de `demanda-real-estimada/v4`**, que reproduce la oficial, y no `demanda_sistema_real` v2. **Contradice el plan** si este fija la v2 como objetivo. La v2 sirve como **covariable** y como historia larga (2018–2026), porque es casi la generación bruta sin BESS.
2. **D4 / G-recon:** la reconstrucción por suma de retiros **cumple** G-recon en julio y septiembre (MAPE ≤ 0,23 %) y queda cerca en agosto (0,38–0,48 %, sesgo −0,4 %, que no cumple ≤ 0,10 %). Hay que repetir con más días antes de declararla cumplida. La reconstrucción desde la generación (0,9–1,5 %) sigue sin pasar y queda solo para nowcast.
3. **Cómo reproducir el MAPE oficial (D5):** descargar los retiros de **dic-2024 días 8 y 21** (~80 llamadas) y calcular el MAPE de `demanda_programada_sistema` v2 y del pronóstico v4 contra la suma de retiros, convirtiendo antes la UTC−4 fija a hora local. Los objetivos son los MAPE diarios oficiales **4,17 %** y **0,76 %**. Si cuadran, siguen el mes completo (≈1.240 llamadas) y un mes posterior al 7-10-2025 (p. ej., mar-2026, oficial 1,8). Si la programada da < oficial, trae información posterior (D5).
4. **Uso del caché v2 al completarse:**
   - Ajustar `real_v2 ~ gen − ret − iny` en dic-2024 para confirmar el §2.
   - Graficar el cociente mensual programada/real v2 de 2018 a 2026 y fechar el cambio de objetivo (hipótesis f-2).
   - Comparar el MAPE programada/real v2 con el oficial 2020–2023: donde coincida, la v2 fue la evaluada en esos años.
5. **Convenciones horarias:** la Qlik marca el **inicio** de la hora y `demanda-real-estimada/v4` está en **UTC−4 fija**. Hay que agregarlas a `docs/fuentes.md` y revisar la calibración del 13-12.
6. **Carta al CEN: sigue siendo necesaria, pero con otra petición.** La suma de retiros exige ~40 llamadas por día. La historia desde 2024-06 son ~36.000 llamadas, lo que choca con los términos de uso. Además llega con 2–3 meses de atraso (hay datos al menos hasta el 22-09-2026). Conviene pedir: (i) la serie horaria agregada "Demanda Real SEN" que usan los reportes, desde 2018, con la fecha y la descripción de cada cambio de formulación; (ii) la confirmación de que es la suma de retiros del balance físico; (iii) si `demanda_programada_sistema` guarda la PCP de D−1 o una reemisión.
7. **Baterías:** las dos series de demanda de D1 se mantienen. La serie "sin SAE" debe definirse como la suma de retiros (que ya excluye la carga), no como gen − 2·ret, que tiene un descuento de 6–9 % no constante.
