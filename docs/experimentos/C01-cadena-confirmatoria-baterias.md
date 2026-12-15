# C01 — Cadena confirmatoria del optimizador de baterías (HC3 → HC4 → HC6)

- Escrita: 2026-12-15 20:30 (America/Santiago), antes de descargar o mirar ningún precio real de CMg de 2018–2024 y
  sin estadísticas de 2025 en adelante. El commit + push de esta ficha es la prueba.
- Fase: C3–C4 (diseño); se juzga al abrir la prueba final de C.
- Estado: abierta (diseño, pendiente de revisión estadística)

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

---

## Resultado
(Completar después, sin tocar lo de arriba.)

## Decisión

## Revisión estadística

## Auditoría
