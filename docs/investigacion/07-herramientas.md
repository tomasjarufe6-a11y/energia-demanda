# 07 — Herramientas y reproducibilidad

Investigación hecha el 13 de diciembre de 2026. Todas las fuentes se consultaron ese día. Cada afirmación lleva su estado:

- **verificado**: lo leí en la fuente primaria (PyPI, npm, documentación oficial o GitHub del proyecto).
- **no verificado**: viene de fuentes secundarias o de inferencia mía.
- **contradice el PLAN**: lo que encontré choca con lo que dice `PLAN.md` (B.7, 0.2 o "Stack común").

Para las versiones de PyPI usé `https://pypi.org/pypi/<paquete>/json` y el feed `https://pypi.org/rss/project/<paquete>/releases.xml`. Para npm usé `https://registry.npmjs.org/<paquete>/latest`.

---

## 1. Ecosistema Nixtla

| Paquete | Última versión (fecha) | Python | Dependencias que importan | Estado |
|---|---|---|---|---|
| `statsforecast` | 2.1.1 (2026-07-16) | >=3.10, clasificadores 3.10–3.14 | **`pandas<3.0.0`**, statsmodels>=0.14.5, coreforecast>=0.0.17, fugue | verificado ([json](https://pypi.org/pypi/statsforecast/2.1.1/json), [rss](https://pypi.org/rss/project/statsforecast/releases.xml)) |
| `mlforecast` | 1.1.0 (2026-07-10) | >=3.10, 3.10–3.14 | **`pandas<3.0`**, optuna, coreforecast>=0.0.15, utilsforecast>=0.2.9 | verificado ([json](https://pypi.org/pypi/mlforecast/json), [rss](https://pypi.org/rss/project/mlforecast/releases.xml)) |
| `neuralforecast` | 3.4.0 (2026-11-24) | **>=3.11**, 3.11–3.14 | **torch>=2.9.1**, pytorch-lightning>=2.6.6, **ray[train,tune]>=2.58.0**, optuna, pandas>=2.3.3 | verificado ([json](https://pypi.org/pypi/neuralforecast/3.4.0/json)) |
| `hierarchicalforecast` | 1.5.3 (2026-09-24) | >=3.10,<4, 3.10–3.14 | pandas>=2.1, qpsolvers[clarabel], narwhals>=2, matplotlib | verificado ([json](https://pypi.org/pypi/hierarchicalforecast/1.5.3/json)) |
| `utilsforecast` | 0.2.17 (2026-10-05) | — | pandas sin cota | verificado ([json](https://pypi.org/pypi/utilsforecast/json)) |

Lo que importa:

- **pandas 3.x ya salió** (3.1.2 del 2026-11-30, [rss](https://pypi.org/rss/project/pandas/releases.xml), verificado), pero `statsforecast` y `mlforecast` todavía piden `pandas<3`. Si no fijo pandas, `uv` resuelve a 2.x por ellos. Lo mejor es fijarlo explícito en `pandas>=2.3.3,<3`, que también es el mínimo de neuralforecast. No encontré ningún issue público de Nixtla con fecha para pandas 3 (búsqueda web, **no verificado**).
- `neuralforecast` arrastra `ray[train,tune]` y `torch` aunque solo vaya a hacer inferencia. Es la dependencia más pesada del proyecto. Conviene ponerla en un grupo opcional (`[dependency-groups] neural`) para que el workflow diario no la instale si N-HiTS no entra al ensamble (inferencia propia mía, **no verificado** en tiempo de instalación).
- Los cuatro están mantenidos: todos tuvieron release en 2026 (**verificado**).

## 2. LightGBM

- 4.7.0 (2026-07-18), Python >=3.10 (3.10–3.14). Trae wheels `win_amd64`, `manylinux_2_28_x86_64` y macOS. El wheel de PyPI incluye CPU y GPU (OpenCL) en Windows y Linux; CUDA no está soportado en Windows. **Verificado** ([json 4.7.0](https://pypi.org/pypi/lightgbm/4.7.0/json), [rss](https://pypi.org/rss/project/lightgbm/releases.xml)).
- La versión anterior es 4.6.0, de febrero de 2025. El ritmo de releases es lento pero el proyecto está vivo (**verificado**).

## 3. GAM: `pygam` y alternativas

| Opción | Estado | Comentario |
|---|---|---|
| `pygam` 0.12.0 (2025-12-18) | **Verificado** ([json](https://pypi.org/pypi/pygam/json)). Revivió en 2025 (0.10.0 jul-2025, 0.11.0 nov-2025, 0.12.0 dic-2025) después de estar parado entre 2024 y 2025. No ha publicado nada en los últimos ~12 meses. El repo tiene 129 issues abiertos y pide ayuda ("HELP REQUESTED") ([GitHub](https://github.com/dswah/pyGAM)). | **Cota dura `scipy<1.17`**, y scipy ya va en 1.18.1 ([json](https://pypi.org/pypi/scipy/json)). Eso obliga a fijar `scipy` en 1.16.x en todo el proyecto. Python <3.15. |
| `sklearn.preprocessing.SplineTransformer` + `Ridge` / mínimos cuadrados penalizados | sklearn está mantenido (**verificado** por ser dependencia estándar; no revisé la versión). | **Mi recomendación para el núcleo.** El GAM adaptativo de de Vilmarest/Obst es lineal en una base de splines fija: se ajusta la base una vez y el Kalman actúa sobre los coeficientes. Una base propia (B-splines cíclicos para hora y día del año, `SplineTransformer(extrapolation="periodic")`) me da control total de la matriz de diseño sin depender de las cotas de `pygam` (razonamiento propio, **no verificado** en benchmark). |
| `statsmodels` GAM (`GLMGam`, `BSplines`, `CyclicCubicSplines`) | statsmodels 0.15.0 (2026-08-27) **verificado** ([rss](https://pypi.org/rss/project/statsmodels/releases.xml)) | Sirve para validar la base y la penalización. Además ya viene como dependencia de statsforecast. |
| `glum` 3.5.0 (2026-11-16) | **verificado** ([rss](https://pypi.org/rss/project/glum/releases.xml)) | GLM con penalización P-spline (matriz de penalización propia), rápido. Buena opción si la regresión penalizada se vuelve el cuello de botella. |
| `interpret` (EBM) 0.7.8 (2026-03-17) | **verificado** ([rss](https://pypi.org/rss/project/interpret/releases.xml)) | Es GAM por boosting, no por splines. No sirve como base para Kalman; podría ser un experto más. |
| `mgcv` vía `rpy2` | — | Descartado por la consigna: añade R al runner y a Windows. |

**Contradice el PLAN (0.2: "GAM adaptativo = `pygam` + Kalman propio").** `pygam` funciona, pero su cota de scipy y su poco mantenimiento lo vuelven un riesgo para un pipeline diario. Propongo usarlo para explorar y ajustar suavizados en notebooks, y que la base de producción sea `SplineTransformer` (o la matriz que exporta `pygam`, congelada) con un Kalman sobre los coeficientes.

## 4. Filtros de Kalman y el Kalman de "viking"

| Paquete | Último release | Estado |
|---|---|---|
| `filterpy` | 2.0.0 (2026-10-26). Es un *fork*/relanzamiento 2.x; los clasificadores siguen siendo los viejos (Py2–3.6) y `requires_python` está vacío | **verificado** ([json](https://pypi.org/pypi/filterpy/json)) |
| `pykalman` | 0.11.2 (2026-01-31) | **verificado** ([rss](https://pypi.org/rss/project/pykalman/releases.xml)) |
| `simdkalman` | 1.0.4 (2023-12-16), sin cambios desde entonces | **verificado** ([rss](https://pypi.org/rss/project/simdkalman/releases.xml)) |
| `statsmodels.tsa.statespace` | 0.15.0 (2026-08-27) | **verificado**. Sirve para el filtro estático con verosimilitud. Hacer el filtro dinámico con Q estimada exige subclasear `MLEModel`. |
| **`viking-kalman`** 0.1.0 (2026-05-11) | Port a Python del paquete R `viking`, en el repo **EDF-Lab/viking_kalman**, licencia LGPL-3. Incluye `kalman_filtering`, `kalman_smoothing`, `expectation_maximization`, `iterative_grid_search` y VIKING (seguimiento variacional de varianzas). Wheels para CPython 3.8–3.13 en Windows, Linux y macOS. Tiene **un solo release**; la página no declara tests de paridad con R. | **verificado** ([json](https://pypi.org/pypi/viking-kalman/json)) |
| Paquete R `viking` 1.0.2 (2023-10-06) | Referencia original, LGPL-3 | **verificado** vía búsqueda ([CRAN refman](https://cran.r-project.org/web/packages/viking/refman/viking.html)) |

Cómo implementar el Kalman de de Vilmarest en Python. Es un diseño propio basado en lo anterior y en la tesis/[arXiv 2104.10777](https://arxiv.org/abs/2104.10777); **no verificado** en código:

1. Para cada hora h (24 modelos), el estado θ_t son los coeficientes de la base del GAM. Se observa y_t = x_tᵀ θ_t + ε_t con ε ~ N(0, σ²), y el estado evoluciona como θ_{t+1} = θ_t + η_t con η ~ N(0, Q).
2. **Estático**: Q = 0, que equivale a mínimos cuadrados recursivos. **Dinámico**: Q y σ² constantes, estimados en el tramo de validación con `iterative_grid_search` (o EM) de `viking-kalman`. **VIKING**: σ² y Q variables en el tiempo, para capturar cambios bruscos como el COVID.
3. Mi propia versión es de unas 60 líneas de numpy (predicción/actualización de Joseph). Valido contra `viking-kalman` en datos sintéticos (tolerancia 1e-8) y uso el port de EDF como oráculo, sin depender de él en producción. Si su API es estable, puedo usarlo directo: tiene licencia LGPL y lo usaría como dependencia sin modificarlo, lo que es compatible con un repo público MIT (**no verificado** jurídicamente).
4. Respetar la compuerta: la actualización del día D solo usa reales que estaban publicados a las 08:00 de D−1.

**Contradice parcialmente el PLAN.** "Kalman propio" sigue siendo válido, pero ahora existe un port oficial de EDF que conviene usar como referencia. El PLAN no lo menciona.

## 5. Agregación de expertos (BOA, ML-Poly, EWA) y conformal

- **No existe un port de `opera` a Python.** El paquete `opera` de PyPI es un orquestador TOSCA de XLAB, sin relación ([json](https://pypi.org/pypi/opera/json)). `opera` sigue siendo solo de R, versión 1.2.0 ([refman](https://search.r-project.org/CRAN/refmans/opera/html/opera-package.html)). En PyPI, "boa-framework" es optimización bayesiana. Estado: **verificado**, y **contradice el PLAN** (B.7, Nivel 4: "paquete `opera` (R, con versión en Python)").
- `river` 0.27.0 (2026-11-13) tiene `ensemble.EWARegressor` (EWA) y `conf.RegressionJackknife`, pero no tiene BOA, ML-Poly ni ACI ([API](https://riverml.xyz/latest/api/overview/), [rss](https://pypi.org/rss/project/river/releases.xml)). **Verificado.**
- `ondil` 0.4.8 (2026-05-23) hace regresión distribucional online (GAMLSS online), no agregación de expertos. Python <3.14, `numpy<=2.4.0`. **Verificado** ([json](https://pypi.org/pypi/ondil/json)). Puede servir para cuantiles en línea (Nivel 5).
- **Recomendación:** implementar BOA (Wintenberger 2017, gradiente lineal con refinamiento de segundo orden), ML-Poly y EWA en un módulo propio (`src/energia/aggregation.py`, ~150 líneas en total), con pérdida cuadrática o pinball y pesos por hora del día. Para validar, exporto una vez a CSV los pesos que da `opera::mixture` en R sobre un caso de juguete y lo dejo como test de regresión. Así R no entra al pipeline. (Diseño propio, **no verificado**.)
- **ACI:** `mapie` 1.6.0 (2026-10-19) tiene `mapie.regression.TimeSeriesRegressor(method="aci")` con `adapt_conformal_inference(X, y, gamma, ...)`, y la firma cambió entre 1.0, 1.2 y 1.4 ([docs](https://mapie.readthedocs.io/en/stable/generated/mapie.regression.TimeSeriesRegressor.html), [fuente 1.4.1](https://mapie.readthedocs.io/en/v1.4.1/_modules/mapie/regression/time_series_regression.html), [rss](https://pypi.org/rss/project/mapie/releases.xml)). **Verificado.** El problema es que envuelve un estimador sklearn, y mi caso es "cuantiles de un ensamble externo + corrección α_t". ACI son 5 líneas (α_{t+1} = α_t + γ(α − err_t)), así que conviene escribirlo a mano y usar MAPIE solo como chequeo.
- `crepes` 0.9.1 (2026-06-12): regresores conformales, Mondrian y sistemas predictivos conformales con `online=True` semi-online. No tiene ACI. **Verificado** ([json](https://pypi.org/pypi/crepes/json)). Sirve para intervalos Mondrian por tipo de día.

## 6. Modelos fundacionales

### Chronos (chronos-forecasting)
- **`chronos-forecasting` 3.0.0 (2026-12-04)**, Python >=3.10, `torch>=2.7,<3`, **`transformers>=5,<6`**, `pandas>=2.2.2,<4`. **Verificado** ([json](https://pypi.org/pypi/chronos-forecasting/json)).
- **Chronos-3 salió el 4 de diciembre de 2026** (algunas notas de prensa dicen el 5) en tamaños tiny 25M, mini 46M, small 156M, base 473M y large 1.5B. Admite covariables y "text steering". Según el README, tiny y mini sirven para CPU, small para CPU con muchos núcleos, y base y large requieren GPU. El fine-tuning está "coming soon", según una fuente secundaria. **Verificado** el README ([GitHub](https://github.com/amazon-science/chronos-forecasting), [releases](https://github.com/amazon-science/chronos-forecasting/releases)); el fine-tuning pendiente está **no verificado** ([marktechpost](https://www.marktechpost.com/2026/12/05/amazon-chronos-3-time-series-foundation-model/)).
- **Chronos-2**: 120M (`amazon/chronos-2`) y 28M (`autogluon/chronos-2-small`). Acepta covariables pasadas y futuras, reales y categóricas ([informe técnico arXiv 2510.15821](https://arxiv.org/html/2510.15821v1), **verificado** vía búsqueda). Admite fine-tuning completo y LoRA con `Chronos2Pipeline.fit()` desde la 2.2.0 (dic-2025); la 2.3.0 añadió datasets más grandes que la memoria y soporte de pandas 3. **Verificado** ([releases](https://github.com/amazon-science/chronos-forecasting/releases)).
- **Tiempo en CPU:** no hay cifra oficial. La única cifra del informe es de GPU: A10G, unas 300 series/s con contexto 2048 y horizonte 64. Un caso de producción (Decathlon) reporta ~40 s para 7.000 series en CPU m6i.8xlarge ([fuente secundaria](https://aihub.hkuspace.hku.hk/?p=8156), **no verificado**). Para mi caso (1–30 series, contexto ~2–4 semanas horarias, horizonte 24–40 h) estimo **segundos a pocas decenas de segundos** en un runner de 4 vCPU (extrapolación propia, **no verificado**; hay que medirlo en la fase B correspondiente).
- **Contradice parcialmente el PLAN (0.2: "Modelo fundacional = Chronos-2").** Chronos-2 sigue siendo la elección correcta para el **ajuste fino** (Chronos-3 todavía no lo trae). Hay que agregar a Chronos-3 mini/small zero-shot como experimento, y la versión 3.0.0 obliga a usar transformers 5.

### TimesFM
- `timesfm` 3.0.2 (2026-09-09). TimesFM 3.0 tiene covariables pasadas y futuras. **Los pesos de 3.0 tienen licencia "non-commercial, non-production use"** y el extra `xreg` trae `jax[cuda]`. **Verificado** ([json](https://pypi.org/pypi/timesfm/json)). → **No usar** en el pipeline público.

### TabPFN-TS
- `tabpfn-time-series` 1.4.0 (2026-10-28). El modo por defecto es CLIENT, que manda los datos a la nube de Prior Labs. Tiene **telemetría activada por defecto** (se apaga con `TABPFN_DISABLE_TELEMETRY=1`). El modo LOCAL exige aceptar una licencia en la web antes de descargar el checkpoint. Descarta las covariables pasadas dinámicas. Arrastra `autogluon`/`gluonts`/`datasets`. **Verificado** ([json](https://pypi.org/pypi/tabpfn-time-series/json)). → **No usar**, lo que coincide con el PLAN.

## 7. Utilidades

| Paquete | Versión (fecha) | Nota | Estado |
|---|---|---|---|
| `holidays` | 0.110 estable (Python **>=3.11**); dev 0.111 con builds diarios | Chile `CL` con 16 regiones, idioma `es` por defecto. Los feriados regionales (p. ej. Arica, Chillán) se piden por subdivisión. Hay que contrastarlos con la ley vigente: los "feriados irrenunciables" y los feriados electorales nuevos se agregan por ley y la librería los incorpora tarde. | **verificado** ([json](https://pypi.org/pypi/holidays/json), [rss](https://pypi.org/rss/project/holidays/releases.xml)); el retraso con las leyes nuevas está **no verificado** |
| `properscoring` | 0.1 (2015-11-12), clasificadores Py2.7/3.5 | **Abandonado** | **verificado** ([json](https://pypi.org/pypi/properscoring/json)) |
| `scoringrules` | 0.12.0 (2026-11-08), Python **>=3.12** | `crps_ensemble` (estimador `pwm`), `crps_quantile` (pinball promedio), `crps_normal`, twCRPS y más. Backends NumPy/Numba/JAX/Torch | **verificado** ([json](https://pypi.org/pypi/scoringrules/json), [API](https://frazane.github.io/scoringrules/api/crps/)) |
| `arch` | 9.0.0 (2026-11-11), Python 3.10–3.15 | Bootstrap estacionario, circular y de bloques móviles; SPA, StepM y **MCS**. **No trae Diebold-Mariano** → implementarlo (DM con corrección Harvey-Leybourne-Newbold y varianza HAC, ~20 líneas) | **verificado** ([json](https://pypi.org/pypi/arch/json), [rss](https://pypi.org/rss/project/arch/releases.xml)) |
| `duckdb` | 2.0.1 (2026-11-20), Python **>=3.11** | Salto de versión mayor (1.x → 2.0). Hay que revisar el formato de archivo `.duckdb` si se persiste una base; con Parquet como almacén no afecta | **verificado** ([json](https://pypi.org/pypi/duckdb/json), [rss](https://pypi.org/rss/project/duckdb/releases.xml)); la compatibilidad del formato está **no verificada** |
| `polars` | 2.2.0 (2026-11-24) | Polars ya está en 2.x, pero `hierarchicalforecast[polars]` pide `polars<=1.32.0` y `utilsforecast[polars]` pide `<=1.31` | **verificado** ([rss](https://pypi.org/rss/project/polars/releases.xml), json de cada paquete) |
| `numpyro` | 0.22.0 (2026-09-18) | "untested on Windows"; recomienda WSL. JAX 0.12.1 sí soporta CPU en Windows nativo | **verificado** ([numpyro json](https://pypi.org/pypi/numpyro/json), [jax json](https://pypi.org/pypi/jax/json)) |
| `torch` | 2.15.0 (2026-10-28) | En Linux, el wheel de PyPI trae CUDA; para CPU hay que usar el índice `pytorch-cpu` de uv | **verificado** ([rss](https://pypi.org/rss/project/torch/releases.xml), [uv docs](https://docs.astral.sh/uv/guides/integration/pytorch/)) |

**Polars vs. pandas:** me quedo con **pandas 2.3 + duckdb**, como en el PLAN. Nixtla pide `pandas<3` y su soporte de polars está fijado a 1.x, mientras polars va en 2.x. Mezclar polars agrega conversiones sin ganar nada a la escala de este proyecto (unas 200k filas horarias por serie). DuckDB hace el trabajo pesado sobre Parquet. (Decisión **coherente con el PLAN**.)

## 8. Cómputo: qué cabe en GitHub Actions y qué no

**GitHub Actions** (todo **verificado**):
- Los runners estándar son **gratis en repos públicos**; los "larger runners" se cobran siempre ([billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions)).
- Runner Linux estándar en repo público: **4 vCPU, 16 GB RAM, 14 GB SSD**. `ubuntu-latest` = Ubuntu 24.04 ([runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)).
- 6 h por job, 20 jobs concurrentes en Free, caché de 10 GB por repo, 500 MB de artefactos en Free ([limits](https://docs.github.com/en/actions/reference/limits)).
- `schedule`: puede **retrasarse** con carga alta, sobre todo a la hora en punto, e incluso **descartarse**. Corre solo en la rama por defecto. **Se desactiva tras 60 días sin actividad en repos públicos.** Acepta `timezone` IANA (p. ej. `America/Santiago`) ([eventos](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows)).
- No verifiqué si los commits automáticos del propio workflow cuentan como "actividad" para la regla de 60 días (**no verificado**). Por precaución: un workflow mensual de *keepalive* o commits manuales.

**Presupuesto diario (< 10 min en 4 vCPU), estimación propia, no verificada; medir en la fase 1:**

| Paso | ¿CPU en GHA? | Estimación |
|---|---|---|
| `uv sync` con caché (sin torch) | Sí | 20–60 s |
| `uv sync` con torch CPU + chronos | Sí | +1–2 min sin caché; con caché de uv, < 30 s |
| Descarga de datos (CEN, Open-Meteo) | Sí | 1–3 min (depende de las APIs) |
| Baselines, MSTL (statsforecast) | Sí | segundos |
| GAM + Kalman (24 modelos, actualización de 1 día) | Sí | < 5 s |
| LightGBM: **inferencia** diaria | Sí | segundos; reentrenar semanal o mensual (minutos) en otro workflow |
| Agregación BOA/ML-Poly + ACI | Sí | < 1 s |
| N-HiTS: inferencia con pesos ya entrenados | Sí | segundos (con `ray` instalado de todas formas) |
| Chronos-2 120M / Chronos-3 mini zero-shot | Sí | segundos a decenas de segundos |
| Chronos-2 fine-tuning, N-HiTS entrenamiento/tuning | **GPU** (Kaggle) | minutos a horas |
| Chronos-3 base/large | **GPU** | no cabe |
| Escenarios con ensamble meteorológico (~50 miembros × modelos) | Sí, si solo se repiten GAM y LightGBM; con Chronos ×50 se va del presupuesto | — |

**Kaggle:** la cuota de GPU es de **~30 h/semana** según guías de terceros, y no hay cifra oficial en la documentación: la cuota "flota" y se ve en la configuración de la cuenta. Las sesiones son de 12 h para CPU/GPU según la documentación de notebooks citada en 2026. Las GPU son P100 o 2×T4. Estado: **no verificado** ([gpuperhour](https://gpuperhour.com/blog/free-cloud-gpus-and-credits), [resourify](https://resourify.com/resources/kaggle)). Lo que el plan necesita (reentrenos mensuales, unas pocas horas) cabe de sobra. Los pesos resultantes se guardan como release asset del repo o en un dataset privado de Kaggle, con su SHA-256 anotado.

## 9. Determinismo y sello de predicciones

- **LightGBM:** `deterministic=True` (solo CPU) "should ensure the stable results when using the same data and the same parameters". La documentación advierte que con otra versión, otro compilador u otro sistema "the results are expected to be different", recomienda poner `force_col_wise=True` o `force_row_wise=True`, y dice que no hay que cambiar `num_threads` durante el entrenamiento ([Parameters](https://lightgbm.readthedocs.io/en/latest/Parameters.html), **verificado**). → Fijar `seed`, `deterministic=True`, `force_row_wise=True` y `num_threads=4`, el mismo valor en la PC y en GHA.
- **PyTorch:** `torch.manual_seed`, `torch.use_deterministic_algorithms(True)` y `cudnn.benchmark=False`. La documentación dice que la reproducibilidad completa "is not guaranteed across PyTorch releases, individual commits, or different platforms", ni entre CPU y GPU ([randomness 2.15](https://docs.pytorch.org/docs/2.15/notes/randomness.html), **verificado**).
- **numpy:** usar `np.random.default_rng(seed)` pasado explícitamente, nunca el estado global. Fijar `PYTHONHASHSEED=0` y `OMP_NUM_THREADS`/`MKL_NUM_THREADS` en el workflow (buena práctica, **no verificado** con fuente).
- **Consecuencia:** Windows y Ubuntu **no van a dar resultados idénticos bit a bit**. La predicción oficial es **la que genera GHA**. La PC sirve para desarrollar, y la paridad entre ambas se mide con tolerancia (p. ej. |Δ| < 0.1 MW) y no con el hash.
- **Hash canónico** (diseño propio, **no verificado** con fuente externa):
  1. Columnas fijas y ordenadas: `target_time_utc` (ISO-8601 con `Z`), `horizon_h`, `model_id`, `quantile`, `value_mw`.
  2. Filas ordenadas por esas claves; `value_mw` redondeado a 1 decimal con formato fijo (`f"{x:.1f}"`), `-0.0` convertido a `0.0` y NaN como cadena vacía.
  3. UTF-8 sin BOM, separador `,`, fin de línea `\n` y un salto de línea final. Nada de `to_csv` con valores por defecto, que cambian entre versiones de pandas.
  4. `hashlib.sha256(bytes).hexdigest()`, guardado junto al archivo en `predictions/YYYY-MM-DD.sha256` y en el mensaje del commit. El commit de GHA con fecha anterior a la compuerta es el sello; el hash permite verificar que el CSV no se tocó después.
  5. Registrar en el manifiesto el `uv.lock` hash, la versión de Python y el SHA del commit del código.

## 10. Stack web

| Pieza | Versión | Estado |
|---|---|---|
| Astro | **7.5.1**, Node >=22.23.4 | **verificado** ([npm](https://registry.npmjs.org/astro/latest)) |
| Tailwind CSS | **4.3.5** (v4: configuración CSS-first, sin `tailwind.config.js` obligatorio; esto último **no verificado** en esta sesión) | **verificado** ([npm](https://registry.npmjs.org/tailwindcss/latest)) |
| ECharts | **6.1.0**, Apache-2.0 | **verificado** ([npm](https://registry.npmjs.org/echarts/latest)) |
| Despliegue | `actions/checkout@v7` → `withastro/action@v6` (Node 24 por defecto) → `actions/deploy-pages@v5`; permisos `contents: read`, `pages: write`, `id-token: write`; Pages con origen "GitHub Actions"; dominio propio con `public/CNAME`, `site` = dominio y sin `base` | **verificado** ([Astro docs](https://docs.astro.build/en/guides/deploy/github/), [deploy-pages releases](https://github.com/actions/deploy-pages/releases)) |

Coherente con el PLAN (sección 2). Para no traer el bundle completo, importar ECharts de forma modular (`echarts/core` + los gráficos que se usen).

## 11. Versión de Python

- `scipy` 1.18 y `scoringrules` 0.12 piden >=3.12. `ondil` pide <3.14. `neuralforecast`, `numpyro`, `holidays` y `duckdb` piden >=3.11 (**verificado**, tablas arriba).
- **Recomendación: Python 3.12 fijo** (`requires-python = ">=3.12,<3.13"` y `.python-version = 3.12`). La 3.13 funcionaría con casi todo, pero 3.12 es la versión con más wheels probados para torch, ray, lightgbm y viking-kalman (que publica hasta 3.13) (**no verificado** caso a caso).

## 12. `pyproject.toml` propuesto

Las cotas siguen lo verificado arriba. Los números exactos de parche se cierran con `uv lock` y el `uv.lock` es la fuente de verdad.

```toml
[project]
name = "energia-demanda"
requires-python = ">=3.12,<3.13"
dependencies = [
  "numpy>=2.2,<2.4",            # ondil (opcional) pide <=2.4.0
  "scipy>=1.14,<1.17",          # forzado por pygam (<1.17)
  "pandas>=2.3.3,<3",           # statsforecast/mlforecast piden <3; neuralforecast >=2.3.3
  "pyarrow>=16",
  "duckdb>=2.0.1,<2.1",
  "scikit-learn>=1.5,<2",
  "statsmodels>=0.15,<0.16",
  "lightgbm==4.7.0",
  "statsforecast==2.1.1",
  "mlforecast==1.1.0",
  "hierarchicalforecast==1.5.3",
  "utilsforecast==0.2.17",
  "pygam==0.12.0",
  "viking-kalman==0.1.0",       # oráculo/validación del Kalman propio
  "holidays==0.110",
  "scoringrules==0.12.0",
  "arch==9.0.0",
  "mapie==1.6.0",               # solo para chequear el ACI propio
  "crepes==0.9.1",
  "optuna>=4,<5",
  "shap",
  "httpx",
]

[dependency-groups]
dev = ["pytest", "ruff", "ipykernel", "streamlit"]
neural = [
  "torch==2.15.0",
  "neuralforecast==3.4.0",      # arrastra ray[train,tune]
]
foundation = [
  "torch==2.15.0",
  "chronos-forecasting==3.0.0", # Chronos-2 (fine-tune) y Chronos-3 (zero-shot); transformers 5
]

[[tool.uv.index]]
name = "pytorch-cpu"
url = "https://download.pytorch.org/whl/cpu"
explicit = true

[tool.uv.sources]
torch = [{ index = "pytorch-cpu", marker = "sys_platform == 'linux'" }]
```

Las cotas de `optuna`, `shap` y `httpx` no las verifiqué en esta sesión. Antes de fijar `torch==2.15.0` hay que comprobar que `neuralforecast` 3.4 y `chronos-forecasting` 3.0 resuelven juntos (**no verificado**: no corrí `uv lock`, la consigna era no instalar).

## 13. Lista de "no usar"

| Herramienta | Razón |
|---|---|
| `properscoring` | Sin releases desde 2015, clasificadores Py2.7/3.5. Lo reemplaza `scoringrules`. |
| `opera` (PyPI) | Es otro proyecto (orquestador TOSCA). No hay port Python de `opera` (R). |
| `boa-framework` | Optimización bayesiana, no Bernstein Online Aggregation. |
| `timesfm` 3.0 | Pesos con licencia no comercial / no producción; el extra de covariables trae `jax[cuda]`. |
| `tabpfn-time-series` | Por defecto manda los datos a la nube y tiene telemetría activada; necesita licencia web para el modo local y descarta covariables pasadas. |
| Chronos-3 base/large | Requieren GPU para inferencia y aún no se pueden ajustar finamente. |
| `simdkalman` | Sin releases desde 2023. Pensado para muchas series con el mismo modelo; no tiene Q variable al estilo VIKING. |
| `filterpy` 2.0 | Relanzamiento reciente con metadatos inconsistentes (`requires_python` vacío). No hace falta: el filtro propio es corto. |
| `pykalman` | Usable, pero no agrega nada frente al filtro propio + `viking-kalman`. |
| `polars` en el pipeline | Nixtla fija polars a 1.x y pandas a <3; mezclarlo solo agrega conversiones. |
| `pandas` 3.x | Incompatible con statsforecast 2.1.1 y mlforecast 1.1.0 (`pandas<3`). |
| `numpyro` en el proyecto de energía | "Untested on Windows". Para Kalman no hace falta: el filtro es cerrado y analítico. Se reserva para fútbol. |
| `mgcv` vía `rpy2` | Mete R en GHA y en Windows. |
| Larger runners de GitHub | Se cobran incluso en repos públicos. |
| `cron` a la hora en punto | GitHub documenta retrasos y descartes con carga alta. |

---

## Qué cambia en el plan

1. **B.7 Nivel 4 y 0.2 "Agregación de expertos = BOA":** se mantiene BOA, pero **`opera` no tiene versión Python** (contradice el PLAN). BOA, ML-Poly y EWA se implementan en un módulo propio, con un test de regresión contra salidas exportadas una vez desde `opera` en R.
2. **B.7 Nivel 2 y 0.2 "GAM adaptativo = `pygam` + Kalman propio":** la base de producción pasa a ser `SplineTransformer` o una matriz congelada, y `pygam` queda para exploración, porque fija `scipy<1.17` y tiene poco mantenimiento. El Kalman propio se valida contra **`viking-kalman`** (port Python oficial de EDF-Lab, mayo de 2026), que el PLAN no mencionaba.
3. **0.2 "Modelo fundacional = Chronos-2":** se mantiene Chronos-2 para el **fine-tuning** (`fit`/LoRA en Kaggle), y se agrega **Chronos-3 mini/small zero-shot** (salió el 4 de diciembre de 2026) como experimento. `chronos-forecasting` 3.0 exige transformers 5.
4. **Nivel 5 ACI:** ACI propio en pocas líneas; MAPIE `TimeSeriesRegressor(method="aci")` queda solo como chequeo y `crepes` sirve para Mondrian por tipo de día.
5. **Stack común:** se fija **`pandas<3`** (por Nixtla), **`scipy<1.17`** (por pygam) y **Python 3.12**. `properscoring` se reemplaza por **`scoringrules`**, y `arch` se usa para bootstrap y MCS, con **Diebold-Mariano implementado aparte**. torch va desde el índice CPU en Linux, y `neuralforecast` y `chronos-forecasting` van en grupos opcionales.
6. **`numpyro`:** queda fuera del proyecto de energía (no está probado en Windows).
7. **Operación (B.9):** el cron de GHA va con `timezone: America/Santiago` y a un minuto que no sea la hora en punto, con holgura de 1–2 h antes de la compuerta de las 08:00 de D−1, más un *keepalive* contra la desactivación a los 60 días.
8. **Reproducibilidad:** la predicción sellada es la de GHA (Ubuntu). La paridad con la PC Windows se mide con tolerancia, no con hash. El hash SHA-256 se calcula sobre un CSV canónico con las reglas de la sección 9.
9. **Web:** se confirman Astro 7.5, Tailwind 4.3, ECharts 6.1, `withastro/action@v6` y `actions/deploy-pages@v5`; Astro pide Node >=22.
10. **Kaggle:** la cuota de ~30 h/semana no está documentada oficialmente. Basta para reentrenos mensuales; los pesos se versionan con su SHA-256.
