"""Estadística de C.10: captura, regret, IC por bootstrap pareado, DM y veredicto Bronce–Oro.

Entrada común: `margins`, un DataFrame con un renglón por día (índice = fecha) y una columna
por estrategia con su margen diario neto de κ, M_s(d) = Σ_t p_t·(d_t − c_t) − κ·Σ_t d_t,
liquidado con los precios reales. La columna del techo (S0, LP único del período) va como
`ceiling` (por omisión "S0").

Definiciones (PLAN.md, C.10):
- captura de s = Σ_d M_s(d) / Σ_d M_S0(d) (razón de sumas, nunca promedio de razones);
- diferencia de captura a − b = Σ_d [M_a(d) − M_b(d)] / Σ_d M_S0(d);
- regret de s = Σ_d [M_S0(d) − M_s(d)];
- IC 95 % percentil por bootstrap circular pareado de bloques (7 principal; 14 y 28 de
  robustez): cada réplica remuestrea días enteros, con los márgenes de todas las estrategias y
  del techo, y recalcula la razón;
- DM con HAC (Bartlett, L = 7) sobre M_a − M_b (mismo test que la diferencia de regret);
- días con techo < 1 USD/MW: se cuentan, nunca entran como razón diaria;
- exclusiones (lista cerrada, SINTESIS D12) como parámetro; decide "sin".

Reutiliza `energia.evaluation.stats` (bootstrap vectorizado y DM con HLN) del Proyecto B.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import date

import numpy as np
import pandas as pd

from energia.evaluation.stats import (
    BootstrapCI,
    DMResult,
    circular_block_resample_sums,
    diebold_mariano,
)

CEILING = "S0"
DEFAULT_B = 10_000
DEFAULT_SEED = 0
DEFAULT_BLOCKS = (7, 14, 28)
DM_LAG = 7
DM_HORIZON = 2  # compuerta 08:00 de D−1, igual que en B (corrección HLN)
LOW_CEILING_USD_PER_MW = 1.0
BORDERLINE_SE_FRACTION = 0.05

#: Lista cerrada de exclusiones de SINTESIS D12 (apagón). Los eventos EAF/ENS se agregan
#: por fecha cuando se identifiquen, antes de abrir la prueba.
EXCLUSIONS_D12: tuple[date, ...] = (date(2025, 2, 25), date(2025, 2, 26))

# Umbrales de C.10 (se revisan una sola vez al cerrar C3 y quedan congelados).
PLATA_CAPTURE_MIN = 0.80
PLATA_DIFF_MIN = 0.02
ORO_RATIO_MAX = 0.90
ORO_S5_SLACK = 0.01


# ---------------------------------------------------------------- definiciones puntuales


def _col(margins: pd.DataFrame, name: str) -> np.ndarray:
    if name not in margins.columns:
        raise KeyError(f"falta la estrategia {name!r} en los márgenes")
    return margins[name].to_numpy(float)


def apply_exclusions(margins: pd.DataFrame, exclude: Iterable[date] = EXCLUSIONS_D12):
    """Quita los días de `exclude` (índice de fechas o timestamps)."""
    ex = set(exclude)
    days = pd.Index(margins.index).map(lambda x: x.date() if hasattr(x, "date") else x)
    return margins.loc[~np.isin(np.asarray(days, dtype=object), list(ex))]


def capture(margins: pd.DataFrame, s: str, ceiling: str = CEILING) -> float:
    """Σ M_s / Σ M_S0."""
    return float(_col(margins, s).sum() / _col(margins, ceiling).sum())


def capture_diff(margins: pd.DataFrame, a: str, b: str, ceiling: str = CEILING) -> float:
    """Σ (M_a − M_b) / Σ M_S0, en fracción (× 100 = puntos)."""
    return float((_col(margins, a) - _col(margins, b)).sum() / _col(margins, ceiling).sum())


def regret(margins: pd.DataFrame, s: str, ceiling: str = CEILING) -> float:
    """Σ (M_S0 − M_s), en USD."""
    return float((_col(margins, ceiling) - _col(margins, s)).sum())


def regret_ratio(margins: pd.DataFrame, a: str, b: str, ceiling: str = CEILING) -> float:
    """regret(a) / regret(b)."""
    return regret(margins, a, ceiling) / regret(margins, b, ceiling)


def low_ceiling_days(
    margins: pd.DataFrame,
    power_mw: float,
    threshold: float = LOW_CEILING_USD_PER_MW,
    ceiling: str = CEILING,
) -> int:
    """Días con techo diario < `threshold` USD/MW ("días en que no conviene operar")."""
    return int((_col(margins, ceiling) / power_mw < threshold).sum())


def top_days_share(margins: pd.DataFrame, n: int = 10, ceiling: str = CEILING) -> float:
    """Fracción del techo del período aportada por los `n` días de mayor techo."""
    m0 = _col(margins, ceiling)
    return float(np.sort(m0)[::-1][:n].sum() / m0.sum())


# ---------------------------------------------------------------- bootstrap y DM


def _ci(est: float, reps: np.ndarray, block: int, level: float) -> BootstrapCI:
    a = (1.0 - level) / 2.0
    lo, hi = np.quantile(reps, [a, 1.0 - a])
    return BootstrapCI(
        float(est), float(lo), float(hi), float(np.std(reps, ddof=1)), block, len(reps), reps
    )


def bootstrap(
    margins: pd.DataFrame,
    stat: str,
    a: str,
    b: str | None = None,
    *,
    ceiling: str = CEILING,
    block: int = 7,
    B: int = DEFAULT_B,
    seed: int | None = DEFAULT_SEED,
    level: float = 0.95,
) -> BootstrapCI:
    """IC percentil por bootstrap circular pareado de bloques de días.

    `stat`: "capture" (a), "diff" (a − b) o "regret_ratio" (regret(a)/regret(b)). Con la misma
    semilla y bloque, todas las estadísticas usan los mismos días remuestreados.
    """
    m0, ma = _col(margins, ceiling), _col(margins, a)
    mb = _col(margins, b) if b is not None else np.zeros_like(ma)
    sums = circular_block_resample_sums(np.column_stack([ma, mb, m0]), block, B, seed)
    sa, sb, s0 = sums[:, 0], sums[:, 1], sums[:, 2]
    if stat == "capture":
        return _ci(capture(margins, a, ceiling), sa / s0, block, level)
    if b is None:
        raise ValueError(f"{stat} necesita b")
    if stat == "diff":
        return _ci(capture_diff(margins, a, b, ceiling), (sa - sb) / s0, block, level)
    if stat == "regret_ratio":
        return _ci(regret_ratio(margins, a, b, ceiling), (s0 - sa) / (s0 - sb), block, level)
    raise ValueError(f"estadística desconocida: {stat!r}")


def dm_test(
    margins: pd.DataFrame, a: str, b: str, lag: int = DM_LAG, horizon: int = DM_HORIZON
) -> DMResult:
    """Diebold-Mariano (HAC Bartlett L, HLN) sobre M_a − M_b; media > 0 favorece a `a`."""
    return diebold_mariano(_col(margins, a) - _col(margins, b), lag=lag, horizon=horizon)


def capture_table(
    margins: pd.DataFrame,
    strategies: Sequence[str],
    *,
    baseline: str | None = None,
    ceiling: str = CEILING,
    power_mw: float = 1.0,
    block: int = 7,
    B: int = DEFAULT_B,
    seed: int = DEFAULT_SEED,
) -> pd.DataFrame:
    """Tabla por estrategia: margen USD/MW-año, captura con IC y diferencia contra `baseline`."""
    n = len(margins)
    rows = []
    for s in strategies:
        ci = bootstrap(margins, "capture", s, ceiling=ceiling, block=block, B=B, seed=seed)
        row = {
            "strategy": s,
            "margin_usd_mw_year": float(_col(margins, s).sum() / power_mw * 365.0 / n),
            "capture": ci.estimate,
            "capture_lo": ci.lo,
            "capture_hi": ci.hi,
            "regret_usd": regret(margins, s, ceiling),
        }
        if baseline is not None and s != baseline:
            dci = bootstrap(
                margins, "diff", s, baseline, ceiling=ceiling, block=block, B=B, seed=seed
            )
            row.update(diff=dci.estimate, diff_lo=dci.lo, diff_hi=dci.hi)
        rows.append(row)
    return pd.DataFrame(rows).set_index("strategy")


# ---------------------------------------------------------------- veredicto


@dataclass(frozen=True)
class LevelResult:
    """Un nivel de la cadena: si se alcanzó, su redacción y la evidencia."""

    name: str
    evaluated: bool
    passed: bool
    reserva: bool = False
    borderline: bool = False
    wording: str = ""
    evidence: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Verdict:
    level: str  # "Sin Bronce", "Bronce", "Plata" u "Oro"
    wording: str
    levels: tuple[LevelResult, ...]


def _robust(
    margins, stat, a, b, ceiling, blocks, B, seed, main_ok, ok_fn, dm_sign, alpha
) -> dict[str, bool]:
    """¿Coinciden los bloques de robustez y el DM con el principal en signo y en el cero?"""
    out = {}
    for blk in blocks[1:]:
        ci = bootstrap(margins, stat, a, b, ceiling=ceiling, block=blk, B=B, seed=seed)
        out[f"block_{blk}"] = ok_fn(ci) == main_ok
    dm = dm_test(margins, a, b)
    dm_ok = bool(np.sign(dm.mean) == dm_sign and dm.p_two_sided < alpha)
    out["dm"] = dm_ok == main_ok
    return out


def _level(name, main_ok, borderline, robust, evidence) -> LevelResult:
    reserva = main_ok and not all(robust.values())
    if borderline:
        wording = f"{name}: no se distingue (límite)"
        passed = False
    elif main_ok:
        wording = f"{name} con reserva" if reserva else name
        passed = True
    else:
        wording = f"Sin {name}"
        passed = False
    return LevelResult(
        name,
        True,
        passed,
        bool(reserva and passed),
        borderline,
        wording,
        {**evidence, "robustness": robust},
    )


def verdict(
    margins: pd.DataFrame,
    *,
    tests_green: bool,
    highs_yalps_ok: bool,
    names: dict[str, str] | None = None,
    ceiling: str = CEILING,
    blocks: Sequence[int] = DEFAULT_BLOCKS,
    B: int = DEFAULT_B,
    seed: int = DEFAULT_SEED,
    alpha: float = 0.05,
    plata_capture_min: float = PLATA_CAPTURE_MIN,
    plata_diff_min: float = PLATA_DIFF_MIN,
    oro_ratio_max: float = ORO_RATIO_MAX,
    oro_s5_slack: float = ORO_S5_SLACK,
) -> Verdict:
    """Cadena jerárquica Bronce → Plata → Oro de C.10 (se detiene en el primer fallo).

    `names` traduce los roles {"S1b", "S3", "S4", "S4g", "S5"} a columnas de `margins`
    (si faltan S4g o S5, Oro queda "no evaluado"). Los márgenes deben venir ya sin las
    exclusiones. Principal: primer bloque de `blocks`; robustez: los demás y el DM. Si
    discrepan con el principal en el signo o en la exclusión del cero → "con reserva". Si un
    límite del IC queda a menos de 0,05·SE de su umbral → "no se distingue (límite)" y el nivel
    no se da por alcanzado (la cadena se detiene).
    """
    nm = {k: k for k in ("S1b", "S3", "S4", "S4g", "S5")}
    nm.update(names or {})
    main = blocks[0]
    kw = dict(ceiling=ceiling, block=main, B=B, seed=seed)
    levels: list[LevelResult] = []

    # Bronce: tests + techo HiGHS/YALPS + IC(S3 − S1b) > 0
    ci = bootstrap(margins, "diff", nm["S3"], nm["S1b"], **kw)
    ok_fn = lambda c: c.lo > 0  # noqa: E731
    main_ok = bool(tests_green and highs_yalps_ok and ok_fn(ci))
    bl = abs(ci.lo) < BORDERLINE_SE_FRACTION * ci.se
    rob = _robust(
        margins, "diff", nm["S3"], nm["S1b"], ceiling, blocks, B, seed, ok_fn(ci), ok_fn, 1.0, alpha
    )
    levels.append(
        _level(
            "Bronce",
            main_ok,
            bl,
            rob,
            {"tests_green": tests_green, "highs_yalps_ok": highs_yalps_ok, "diff_S3_S1b": ci},
        )
    )

    # Plata: captura(S4) ≥ 80 %, IC(S4 − S3) > 0, diferencia puntual ≥ 2 puntos
    if levels[-1].passed and nm["S4"] in margins.columns:
        cap = capture(margins, nm["S4"], ceiling)
        ci = bootstrap(margins, "diff", nm["S4"], nm["S3"], **kw)
        main_ok = bool(cap >= plata_capture_min and ok_fn(ci) and ci.estimate >= plata_diff_min)
        bl = abs(ci.lo) < BORDERLINE_SE_FRACTION * ci.se
        rob = _robust(
            margins,
            "diff",
            nm["S4"],
            nm["S3"],
            ceiling,
            blocks,
            B,
            seed,
            ok_fn(ci),
            ok_fn,
            1.0,
            alpha,
        )
        levels.append(_level("Plata", main_ok, bl, rob, {"capture_S4": cap, "diff_S4_S3": ci}))
    else:
        levels.append(LevelResult("Plata", False, False, wording="Plata: no evaluado"))

    # Oro: regret(S5)/regret(S4g) ≤ 0,90 con IC superior < 1; S5 no > 1 punto bajo S4
    have = {nm["S5"], nm["S4g"]} <= set(margins.columns)
    if levels[-1].passed and have:
        ci = bootstrap(margins, "regret_ratio", nm["S5"], nm["S4g"], **kw)
        ok_ci = lambda c: c.hi < 1.0  # noqa: E731
        gap = capture(margins, nm["S5"], ceiling) - capture(margins, nm["S4"], ceiling)
        main_ok = bool(ci.estimate <= oro_ratio_max and ok_ci(ci) and gap >= -oro_s5_slack)
        bl = abs(ci.hi - 1.0) < BORDERLINE_SE_FRACTION * ci.se
        # S5 mejor que S4g ⇔ regret menor ⇔ M_S5 − M_S4g > 0 en el DM
        rob = _robust(
            margins,
            "regret_ratio",
            nm["S5"],
            nm["S4g"],
            ceiling,
            blocks,
            B,
            seed,
            ok_ci(ci),
            ok_ci,
            1.0,
            alpha,
        )
        levels.append(_level("Oro", main_ok, bl, rob, {"regret_ratio": ci, "gap_S5_S4": gap}))
    else:
        levels.append(LevelResult("Oro", False, False, wording="Oro: no evaluado"))

    # la cadena se detiene en el primer fallo: cuenta solo el prefijo alcanzado
    prefix: list[LevelResult] = []
    for lv in levels:
        if not lv.passed:
            break
        prefix.append(lv)
    stop = levels[len(prefix)] if len(prefix) < len(levels) else None
    parts = [prefix[-1].wording] if prefix else []
    if stop is not None and stop.evaluated:
        parts.append(stop.wording)
    level = prefix[-1].name if prefix else "Sin Bronce"
    return Verdict(level, "; ".join(parts), tuple(levels))
