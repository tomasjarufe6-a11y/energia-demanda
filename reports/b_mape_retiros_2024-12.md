# B — ¿Contra qué serie calcula el Coordinador su MAPE? Prueba con los retiros de dic-2024

Fecha: **2026-12-15**. Autor: subagente `ingeniero-datos`. Antecedente: `docs/investigacion/12-definicion-demanda-v2.md`, que propone reproducir los MAPE diarios oficiales del **2024-12-08 (4,17 %, peor día)** y del **2024-12-21 (0,76 %, mejor día)** ([R-2024-12], `data/reference/mape_oficial.csv`).

Código: `src/energia/data/retiros.py` (suma horaria por tipo desde el caché) y `tests/test_retiros.py`. Datos: `data/raw/coordinador/demanda-real-estimada/` (páginas `limit20000`) y `data/raw/coordinador/v2/{demanda_sistema_real,demanda_programada_sistema}/2024-12-{08,21}.json`.

## Resultado en una línea

**No se reproduce.** Ninguna combinación (pronóstico v4 o programada v2) × (retiros o real v2) queda a menos de 0,2 puntos de los dos oficiales. Lo más cercano: el pronóstico v4 contra los retiros R + L + L_D en hora local da **3,48 % (oficial 4,17)** y **1,80 % (oficial 0,76)**. Contra la real v2, el error es mucho mayor (10,1 % y 6,0 %). Los retiros son la serie de nivel correcto, pero el 0,76 % del día 21 no se alcanza ni con el mejor reescalado de la serie real (mínimo 1,72 %). **Por eso el pronóstico evaluado no es la serie que guardamos, o la "real" oficial es otra versión.**

## 1. Descarga y costo

| Medición | Valor |
|---|---|
| Filas por día (dic-2024) | 381.795 (día 8) y 382.033 (día 21). En 2026 son ~400.000 |
| `limit=10000` | 39 páginas por día |
| `limit=20000` | **funciona**: 20 páginas por día, ~9 s por página (respuesta + ritmo de 4 s) |
| `limit=30000` y `50000` | **HTTP 502** (repetido) |
| Orden | Las páginas vienen ordenadas por `fecha_hora`. La hora 23:00 de un día cae en las páginas 18–19 |
| Tipos presentes en dic-2024 | Solo **R, L y L_D**: "todos los tipos" = R + L + L_D. Participación del día 8: L 51 %, R 34 %, L_D 15 %. Del día 21: L 44 %, R 37 %, L_D 18 % |
| Llamadas usadas | **56**: 9 de sondeo de `limit` (7 de ellas fueron 502), 39 de los dos días, 4 de v2 y 4 de las páginas 18–19 del 7 y del 20 (para la convención UTC−4) |

**Costo de la historia 2024-06-01 → 2026-12-15:** son 928 días. A 20–21 páginas por día, salen **≈ 19.000 llamadas**, unas **46 h** a ~9 s por llamada. El recurso tiene datos al menos hasta el 2026-09-22 (inf. 12), así que el tramo útil se reduce a unos 845 días (≈ 17.000 llamadas, ~42 h). Esto sigue necesitando la autorización del CEN (`docs/fuentes.md`, términos de uso).

## 2. Convención horaria

`fecha_hora` marca el **inicio** de la hora (la página 0 de un día trae solo `00:00`). El informe 12 dijo que viene en **UTC−4 fija**. Probé las dos lecturas: en verano, UTC−4 fija equivale a correr la serie 1 h respecto de la hora local. Como referencia usé la real v2 y el pronóstico v4, ambos en hora local (`hora_cen` 1–24). Medí la correlación de las diferencias horarias.

| Día | Lectura de `fecha_hora` | Corr. Δ con real v2 | Corr. Δ con pronóstico v4 |
|---|---|---|---|
| 2024-12-08 | Hora local (Santiago) | **0,864** | **0,801** |
| 2024-12-08 | UTC−4 fija | 0,493 | 0,719 |
| 2024-12-21 | Hora local (Santiago) | **0,844** | **0,847** |
| 2024-12-21 | UTC−4 fija | 0,582 | 0,789 |

**En dic-2024, la hora local calza claramente mejor.** Esto contradice el "UTC−4 fija todo el año" del informe 12, que se midió contra la Qlik en sept-2026, y no se puede descartar que la Qlik use la misma convención que los retiros. **Estado:** no cerrado. El módulo ofrece las dos (`convencion="local"` por defecto y `"utc-4"`) y el informe reporta ambas. Los días de cambio de hora no están verificados.

## 3. MAPE diario: cada pronóstico contra cada serie "real"

MAPE = media de |pron − real| / real sobre las 24 horas. Ninguna fila queda a menos de 0,2 puntos del oficial en **los dos** días.

| Pronóstico | Serie real | 2024-12-08 | Dif. vs 4,17 | 2024-12-21 | Dif. vs 0,76 |
|---|---|---|---|---|---|
| Pronóstico v4 (Σ 136 barras) | Retiros R+L+L_D, hora local | **3,48** | −0,69 | **1,80** | +1,04 |
| Pronóstico v4 | Retiros R+L+L_D, UTC−4 fija | 3,62 | −0,55 | 2,09 | +1,33 |
| Pronóstico v4 | Retiros R+L (sin L_D), UTC−4 | 13,28 | +9,11 | 23,55 | +22,79 |
| Pronóstico v4 | Retiros solo R, UTC−4 | 186,98 | — | 177,84 | — |
| Pronóstico v4 | Real v2 (`demanda_sistema_real`) | 10,13 | +5,96 | 6,01 | +5,25 |
| Programada v2 | Retiros R+L+L_D, hora local | 3,48 | −0,69 | 3,95 | +3,19 |
| Programada v2 | Retiros R+L+L_D, UTC−4 fija | 3,62 | −0,55 | 3,72 | +2,96 |
| Programada v2 | Retiros R+L, UTC−4 | 13,28 | +9,11 | 27,40 | +26,64 |
| Programada v2 | Real v2 | 10,13 | +5,96 | 3,71 | +2,95 |

"Todos los tipos" coincide con R+L+L_D porque no hay otros tipos en dic-2024.

Sesgo (Σ pron / Σ real − 1) contra los retiros en hora local: día 8, **−3,6 %** (subestima, como dice el reporte: *"subestimó por variaciones abruptas de temperatura"*); día 21, pronóstico v4 **+0,7 %** y programada v2 **+3,8 %**. Contra la real v2, el sesgo es −10,2 % y −6,1 %: la real v2 queda ~7,3 % sobre los retiros (cociente medio de 1,074 y 1,072).

### Otras variantes (pronóstico v4, retiros en hora local)

| Métrica | 12-08 | 12-21 |
|---|---|---|
| MAPE con denominador = pronóstico | 3,67 | 1,77 |
| WAPE (Σ\|e\| / Σ real) | 3,57 | 1,73 |
| Error de la energía diaria \|Σ pron / Σ real − 1\| | 3,57 | 0,66 |
| MAPE mínimo con real × k (k óptimo) | 2,20 (k = 0,969) | **1,72** (k = 1,006) |
| Igual, contra la real v2 × k | 2,73 (k = 0,906) | 2,41 (k = 0,947) |

El MAPE mínimo con reescalado del día 21 (1,72 %) está **más de 2 veces** sobre el oficial de 0,76 %. La forma horaria del pronóstico v4 no calza lo bastante con la de los retiros: el cociente pron/retiros va de 0,96 a 1,04 a lo largo del día. Ningún factor de nivel ni corrimiento de 1 h lo arregla. Solo la métrica de energía diaria se acerca el día 21 (0,66), pero falla el día 8 (3,57 contra 4,17).

## 4. Hallazgo lateral: la programada v2 no es siempre el pronóstico v4

El 2024-12-08, la programada v2 es **idéntica** a la suma de las barras del pronóstico v4 (diferencia máxima de 0,0 MWh). El 2024-12-21 difiere en hasta **363 MWh** por hora (≈ +3,5 % en nivel). Cada una guarda, entonces, una emisión distinta en algunos días, y no sabemos cuál evaluó el Coordinador. Es una pista fuerte de que **el pronóstico evaluado puede ser otra emisión** (p. ej., una reemisión intradiaria que ninguna de nuestras fuentes guarda). Con una emisión distinta, el día 21 podría bajar a ~0,8 %. — **no verificado**

## 5. Conclusión

1. **Serie real:** la suma de retiros **R + L + L_D** es la mejor candidata. Su nivel cuadra (sesgo −3,6 % / +0,7 %, coherente con "subestimó" el día 8) y deja a la real v2 ~7 % arriba, lo que la descarta como serie evaluada (10,1 % y 6,0 % de MAPE). Sacar L_D o L rompe el nivel. — **verificado** que es la más cercana; **no verificado** que sea exactamente la oficial.
2. **Pronóstico:** el pronóstico v4 por barra sumado se acerca más que la programada v2 el día 21 (1,80 contra 3,95). Ninguno reproduce los oficiales con diferencia < 0,2: quedan a 0,55–0,69 puntos el día 8 y a ≥ 1,04 el día 21. El día 21 es imposible con estos pronósticos y cualquier reescalado de la real. **Inferencia:** el Coordinador evalúa una **emisión del pronóstico que no tenemos** (o una versión posterior del balance de retiros). — **no verificado**
3. **Convención horaria:** en dic-2024, los retiros se leen mejor en hora local. Hay que revisar el "UTC−4 fija" del informe 12 antes de construir la historia.
4. **Siguientes pasos baratos:** (a) repetir con 2–3 días más de dic-2024 (20 llamadas cada uno) para ver si la brecha es sistemática; (b) pedir al CEN, en la carta, la serie "Demanda Real SEN" **y** la emisión del pronóstico con que calculan el MAPE.

[R-2024-12]: https://www.coordinador.cl/wp-content/uploads/2025/03/Reporte_mensual_demanda_202412.pdf
