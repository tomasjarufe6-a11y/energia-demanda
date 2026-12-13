"""Inferencia sobre pérdidas diarias pareadas (SINTESIS D7–D8, 06-evaluacion §1–§3 y §6).

- Bootstrap circular de bloques de días, pareado, vectorizado (B = 10.000 en < 1 s).
- Diebold-Mariano con HAC Bartlett y corrección de Harvey-Leybourne-Newbold, t(n − 1).
- Holm, potencia (MDE = 2,8·SE) y el veredicto de Plata 1 y Oro 1–4.

Todo trabaja sobre la tabla de `metrics.paired_daily_table` (un renglón por día local).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy import stats as sps

DEFAULT_B = 10_000
DEFAULT_SEED = 0
DEFAULT_BLOCKS = (7, 14, 28)
DM_LAG = 7
DM_HORIZON = 2  # compuerta 08:00 de D−1: horizonte 2 en escala diaria (06 §1.2c)
PLATA1_RATIO_MAX = 1.075
ORO_SKILL_MIN = 0.05
ORO10_SKILL_MIN = 0.10
BORDERLINE_SE_FRACTION = 0.05
MDE_FACTOR = 2.8  # 1,96 + 0,84: bilateral 5 %, potencia 80 %


# --------------------------------------------------------------------------- bootstrap


def _circular_block_sums(x: np.ndarray, length: int) -> np.ndarray:
    """S[s] = Σ_{j<length} x[(s + j) mod n] para cada inicio s; x es (n, p)."""
    n = x.shape[0]
    idx = (np.arange(n)[:, None] + np.arange(length)[None, :]) % n
    return x[idx].sum(axis=1)


def circular_block_resample_sums(
    x, block: int, B: int = DEFAULT_B, seed: int | None = DEFAULT_SEED
) -> np.ndarray:
    """Sumas por columna de B series remuestreadas por bloques circulares.

    Cada réplica concatena ⌈n/b⌉ bloques de b días con inicio uniforme (envolviendo el final con
    el principio) y trunca a n días; el último bloque aporta n − (k−1)·b días. En vez de armar
    las series, suma bloques precalculados: devuelve un arreglo (B, p) con las sumas de cada
    columna de `x` (n, p) en cada réplica. Las columnas comparten los mismos días (pareado).
    """
    x = np.asarray(x, dtype=float)
    if x.ndim == 1:
        x = x[:, None]
    n = x.shape[0]
    if not 1 <= block <= n:
        raise ValueError(f"bloque {block} fuera de 1..{n}")
    k = -(-n // block)
    last = n - (k - 1) * block
    full = _circular_block_sums(x, block)
    tail = full if last == block else _circular_block_sums(x, last)
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, n, size=(B, k), dtype=np.int64)
    out = tail[starts[:, -1]]
    if k > 1:
        out = out + full[starts[:, :-1]].sum(axis=1)
    return out


@dataclass(frozen=True)
class BootstrapCI:
    """Estimación puntual, IC percentil y SE (desviación de las réplicas)."""

    estimate: float
    lo: float
    hi: float
    se: float
    block: int
    B: int
    replicates: np.ndarray = field(repr=False, compare=False)


def _ci(est: float, reps: np.ndarray, block: int, level: float) -> BootstrapCI:
    a = (1.0 - level) / 2.0
    lo, hi = np.quantile(reps, [a, 1.0 - a])
    return BootstrapCI(float(est), float(lo), float(hi), float(np.std(reps, ddof=1)), block,
                       len(reps), reps)  # fmt: skip


def paired_block_bootstrap(
    abs_m,
    abs_r,
    n_hours=None,
    block: int = 7,
    B: int = DEFAULT_B,
    seed: int | None = DEFAULT_SEED,
    level: float = 0.95,
) -> dict[str, BootstrapCI]:
    """Bootstrap circular pareado de días para Δ MAE, cociente MAE_m/MAE_r y skill.

    `abs_m`, `abs_r`: suma diaria de |e| de modelo y rival; `n_hours`: horas del día (por
    omisión 1, es decir, las entradas ya son MAE diarios). Estadísticos (cocientes de sumas):
    Δ MAE = (Σ abs_m − Σ abs_r) / Σ n_hours; cociente = Σ abs_m / Σ abs_r; skill = 1 − cociente.
    """
    m, r = np.asarray(abs_m, dtype=float), np.asarray(abs_r, dtype=float)
    w = np.ones_like(m) if n_hours is None else np.asarray(n_hours, dtype=float)
    sums = circular_block_resample_sums(np.column_stack([m, r, w]), block, B, seed)
    sm, sr, sw = sums[:, 0], sums[:, 1], sums[:, 2]
    ratio_reps = sm / sr
    ratio = m.sum() / r.sum()
    return {
        "delta_mae": _ci((m.sum() - r.sum()) / w.sum(), (sm - sr) / sw, block, level),
        "ratio": _ci(ratio, ratio_reps, block, level),
        "skill": _ci(1.0 - ratio, 1.0 - ratio_reps, block, level),
    }


def block_bootstrap_mean(
    x, weights=None, block: int = 7, B: int = DEFAULT_B, seed: int | None = DEFAULT_SEED,
    level: float = 0.95,
) -> BootstrapCI:  # fmt: skip
    """IC de bloques de una media ponderada Σx/Σw (p. ej. cobertura con x = aciertos del día)."""
    x = np.asarray(x, dtype=float)
    w = np.ones_like(x) if weights is None else np.asarray(weights, dtype=float)
    sums = circular_block_resample_sums(np.column_stack([x, w]), block, B, seed)
    return _ci(x.sum() / w.sum(), sums[:, 0] / sums[:, 1], block, level)


# --------------------------------------------------------------------------- Diebold-Mariano


def bartlett_lrv(d, lag: int = DM_LAG) -> float:
    """Varianza de largo plazo con núcleo de Bartlett: γ₀ + 2 Σ_{k≤L} (1 − k/(L+1)) γ_k.

    Autocovarianzas con divisor n (garantiza LRV ≥ 0).
    """
    d = np.asarray(d, dtype=float)
    n = len(d)
    u = d - d.mean()
    lrv = u @ u / n
    for k in range(1, min(lag, n - 1) + 1):
        lrv += 2.0 * (1.0 - k / (lag + 1.0)) * (u[k:] @ u[:-k]) / n
    return float(lrv)


@dataclass(frozen=True)
class DMResult:
    """DM con HLN. `p_less`: H1 media < 0 (gana el modelo si d = L_m − L_r)."""

    mean: float
    se: float
    stat: float
    p_two_sided: float
    p_less: float
    p_greater: float
    n: int
    lag: int
    horizon: int


def diebold_mariano(d, lag: int = DM_LAG, horizon: int = DM_HORIZON) -> DMResult:
    """Diebold-Mariano sobre la serie diaria de diferencias de pérdida `d = L_m − L_r`.

    DM = d̄ / √(LRV/n) con LRV de Bartlett (L = `lag`); corrección HLN (1997):
    DM* = DM · √[(n + 1 − 2h + h(h − 1)/n) / n]; p-valores con t de Student de n − 1 g.l.
    `horizon` = 2 por la compuerta (06 §1.2c); con h = 1 el factor es √((n − 1)/n).
    """
    d = np.asarray(d, dtype=float)
    d = d[np.isfinite(d)]
    n = len(d)
    if n < 3:
        raise ValueError("DM necesita al menos 3 días")
    lrv = bartlett_lrv(d, lag)
    se = np.sqrt(lrv / n)
    h = horizon
    hln = np.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
    stat = float(d.mean() / se * hln) if se > 0 else float(np.sign(d.mean()) * np.inf)
    df = n - 1
    return DMResult(
        mean=float(d.mean()),
        se=float(se),
        stat=stat,
        p_two_sided=float(2.0 * sps.t.sf(abs(stat), df)),
        p_less=float(sps.t.cdf(stat, df)),
        p_greater=float(sps.t.sf(stat, df)),
        n=n,
        lag=lag,
        horizon=h,
    )


# --------------------------------------------------------------------------- Holm


def holm(pvalues: Sequence[float], alpha: float = 0.05) -> tuple[np.ndarray, np.ndarray]:
    """Holm (1979): p-valores ajustados (orden original) y rechazos al nivel `alpha`.

    p_adj(i) = max_{j ≤ i} min(1, (m − j + 1) · p_(j)) sobre los p ordenados.
    """
    p = np.asarray(pvalues, dtype=float)
    m = len(p)
    order = np.argsort(p, kind="stable")
    adj_sorted = np.minimum(1.0, np.maximum.accumulate((m - np.arange(m)) * p[order]))
    adj = np.empty(m)
    adj[order] = adj_sorted
    return adj, adj <= alpha


# --------------------------------------------------------------------------- potencia


@dataclass(frozen=True)
class PowerResult:
    se_fit: float
    n_fit: int
    se_target: float
    n_target: int
    mde: float
    mde_rel: float | None  # MDE / pérdida media del rival, si se entrega


def power_analysis(
    delta_fit, n_target: int, lag: int = DM_LAG, se_fit: float | None = None,
    ref_loss: float | None = None,
) -> PowerResult:  # fmt: skip
    """SE de Δ̄ medido en ajuste, escalado a la n de validación/prueba, y MDE = 2,8·SE.

    SE_ajuste = √(LRV/n) con Bartlett (o `se_fit`, p. ej. el SE del bootstrap);
    SE_objetivo = SE_ajuste · √(n_ajuste / n_objetivo). `ref_loss` expresa el MDE en
    fracción del MAE del rival.
    """
    d = np.asarray(delta_fit, dtype=float)
    d = d[np.isfinite(d)]
    n_fit = len(d)
    if se_fit is None:
        se_fit = float(np.sqrt(bartlett_lrv(d, lag) / n_fit))
    se_t = se_fit * np.sqrt(n_fit / n_target)
    mde = MDE_FACTOR * se_t
    return PowerResult(float(se_fit), n_fit, float(se_t), int(n_target), float(mde),
                       None if ref_loss is None else float(mde / ref_loss))  # fmt: skip


def power(effect: float, se: float, z: float = 1.959964) -> float:
    """Potencia bilateral para un efecto real δ: Φ(δ/SE − z) + Φ(−δ/SE − z)."""
    r = abs(effect) / se
    return float(sps.norm.cdf(r - z) + sps.norm.cdf(-r - z))


# --------------------------------------------------------------------------- criterios D7


@dataclass(frozen=True)
class CriteriaResult:
    """Veredicto de Plata 1 y Oro 1–4 (SINTESIS D7) más la evidencia que lo sostiene."""

    plata1: bool
    oro1: bool
    oro2: bool
    oro3: bool
    oro4: bool
    oro: bool
    oro_reserva: bool
    oro10: bool
    verdict: str
    borderline: list[str]
    boot: dict[int, dict[str, BootstrapCI]] = field(repr=False)
    dm: DMResult = field(repr=False)
    winter_delta_mae: float = float("nan")
    p90_mape_m: float = float("nan")
    p90_mape_r: float = float("nan")
    robustness: dict[str, bool] = field(default_factory=dict)


def evaluate_criteria(
    daily: pd.DataFrame,
    *,
    blocks: Sequence[int] = DEFAULT_BLOCKS,
    B: int = DEFAULT_B,
    seed: int = DEFAULT_SEED,
    dm_lag: int = DM_LAG,
    dm_horizon: int = DM_HORIZON,
    winter_months: Sequence[int] = (6, 7, 8),
    alpha: float = 0.05,
) -> CriteriaResult:
    """Plata 1 y Oro 1–4 de SINTESIS D7 sobre la tabla de `paired_daily_table` (rival = oficial).

    Principal con el primer bloque de `blocks` (7):
    - Plata 1: límite superior del IC 95 % de MAE_m/MAE_r < 1,075.
    - Oro 1: límite inferior del IC 95 % del skill > 0.
    - Oro 2: skill puntual ≥ 5 %.
    - Oro 3: Δ MAE puntual < 0 en junio–agosto agrupado (cociente de sumas de esos días).
    - Oro 4: P90 del MAPE diario del modelo < P90 del oficial (cuantil lineal de numpy).
    Oro = los cuatro. Robustez del signo de Oro 1: con los demás bloques el límite inferior del
    skill sigue > 0, y el DM (Bartlett L, HLN) es significativo a `alpha` bilateral a favor del
    modelo. Si Oro se cumple y alguno falla: "Oro con reserva". "Oro 10": skill ≥ 10 % (mención).
    Caso límite: si un límite del IC queda a menos de 0,05·SE de su umbral se anota en
    `borderline` ("no se distingue (límite)"); no se repite con otra semilla.
    """
    req = {"abs_m", "abs_r", "n_hours", "mape_m", "mape_r"}
    if not req <= set(daily.columns):
        raise KeyError(f"faltan columnas: {sorted(req - set(daily.columns))}")
    daily = daily.sort_index()
    am, ar, nh = (daily[c].to_numpy(float) for c in ("abs_m", "abs_r", "n_hours"))
    boot = {b: paired_block_bootstrap(am, ar, nh, block=b, B=B, seed=seed) for b in blocks}
    main = boot[blocks[0]]
    ratio, sk = main["ratio"], main["skill"]

    plata1 = ratio.hi < PLATA1_RATIO_MAX
    oro1 = sk.lo > 0
    oro2 = sk.estimate >= ORO_SKILL_MIN
    months = pd.to_datetime(pd.Index(daily.index)).month
    win = np.isin(months, list(winter_months))
    winter_delta = (
        float((am[win].sum() - ar[win].sum()) / nh[win].sum()) if win.any() else float("nan")
    )
    oro3 = bool(winter_delta < 0)
    p90_m = float(np.quantile(daily["mape_m"], 0.9))
    p90_r = float(np.quantile(daily["mape_r"], 0.9))
    oro4 = p90_m < p90_r
    oro = bool(plata1 and oro1 and oro2 and oro3 and oro4)

    dm = diebold_mariano((am - ar) / nh, lag=dm_lag, horizon=dm_horizon)  # Δ de MAE diario
    robustness = {f"block_{b}": bool(boot[b]["skill"].lo > 0) for b in blocks[1:]}
    robustness["dm"] = bool(dm.mean < 0 and dm.p_two_sided < alpha)
    reserva = oro and not all(robustness.values())

    borderline = []
    if abs(ratio.hi - PLATA1_RATIO_MAX) < BORDERLINE_SE_FRACTION * ratio.se:
        borderline.append("plata1")
    if abs(sk.lo) < BORDERLINE_SE_FRACTION * sk.se:
        borderline.append("oro1")

    oro10 = bool(oro and sk.estimate >= ORO10_SKILL_MIN)
    if oro:
        verdict = "Oro con reserva" if reserva else "Oro"
        if oro10:
            verdict += " (mención Oro 10)"
    elif plata1:
        verdict = "Plata 1"
    else:
        verdict = "Sin Plata 1"
    return CriteriaResult(
        plata1=bool(plata1), oro1=bool(oro1), oro2=bool(oro2), oro3=oro3, oro4=bool(oro4),
        oro=oro, oro_reserva=bool(reserva), oro10=oro10, verdict=verdict, borderline=borderline,
        boot=boot, dm=dm, winter_delta_mae=winter_delta, p90_mape_m=p90_m, p90_mape_r=p90_r,
        robustness=robustness,
    )  # fmt: skip
