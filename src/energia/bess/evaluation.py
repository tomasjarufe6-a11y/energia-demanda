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

Ficha C01 (adenda): semilla del bootstrap 20261215; `verdict` en modo estricto (falta una
columna → `KeyError`), con una muestra por nivel (Bronce: 2025; Plata y Oro: 2025 o el agrupado
de `pool_runs`) y un código de motivo por nivel (`REASONS`); `mde_test` y `sample_for_level`
deciden la muestra; `replica_code` compara prueba y réplica.

Reutiliza `energia.evaluation.stats` (bootstrap vectorizado y DM con HLN) del Proyecto B.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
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
DEFAULT_SEED = 20261215  # ficha C01, adenda: semilla del bootstrap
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


# ---------------------------------------------------------------- muestras y potencia

MDE_FACTOR = 2.8  # 1,96 + 0,84: bilateral 5 %, potencia 80 %
N_VAL_DECIDE = 292  # días de 2024-03-15 → 2024-12-31
N_TEST = 365
PLATA_MDE_MAX = 0.02  # 2 puntos de captura (S4 − S3)
ORO_MDE_MAX = 0.10  # en unidades de cociente (S5/S4g)

LEVELS = ("Bronce", "Plata", "Oro")
ROLES = ("S1b", "S3", "S4", "S4g", "S5")
SAMPLE_2025 = "2025"
SAMPLE_POOLED = "pooled"


def mde_test(se_val: float, n_val: int = N_VAL_DECIDE, n_test: int = N_TEST) -> float:
    """MDE en la prueba: 2,8·SE_val·√(n_val/n_test) (SE del bloque principal en la validación)."""
    return MDE_FACTOR * float(se_val) * float(np.sqrt(n_val / n_test))


def sample_for_level(mde: float, mde_max: float) -> str:
    """"2025" si el MDE cabe en el umbral (≤); si no, el agrupado 2025 + 2026."""
    return SAMPLE_2025 if mde <= mde_max else SAMPLE_POOLED


def pool_runs(
    first: pd.DataFrame, second: pd.DataFrame, exclude: Iterable[date] = ()
) -> pd.DataFrame:
    """Agrupado: concatena los márgenes diarios de dos corridas separadas.

    Cada corrida trae su propio techo S0 (LP único con s = 0 inicial). Captura, diferencia y
    cociente sobre el resultado son razones de sumas sobre el total (las funciones puntuales de
    este módulo ya lo son). Falla si las columnas no coinciden o si los días se traslapan.
    """
    if list(first.columns) != list(second.columns):
        raise ValueError("las dos corridas deben tener las mismas columnas")
    ex = list(exclude)
    a, b = apply_exclusions(first, ex), apply_exclusions(second, ex)
    if len(a) and len(b) and not max(a.index) < min(b.index):
        raise ValueError("las corridas se traslapan o vienen en desorden")
    return pd.concat([a, b])


def _years(margins: pd.DataFrame) -> np.ndarray:
    return np.array([getattr(x, "year", None) for x in margins.index])


def split_halves(margins: pd.DataFrame) -> dict[int, pd.DataFrame]:
    """Mitades del agrupado, por año calendario del índice."""
    y = _years(margins)
    return {int(k): margins.loc[y == k] for k in sorted(set(y))}


def pooled_summary(
    runs: Sequence[pd.DataFrame], names: Mapping[str, str] | None = None, ceiling: str = CEILING
) -> dict[str, float]:
    """Captura, diferencias y cociente del agrupado de `runs` (razones de sumas sobre el total)."""
    nm = {k: k for k in ROLES} | dict(names or {})
    m = pd.concat(list(runs))
    return {
        "n_days": len(m),
        "capture_S4": capture(m, nm["S4"], ceiling),
        "capture_S5": capture(m, nm["S5"], ceiling),
        "diff_S3_S1b": capture_diff(m, nm["S3"], nm["S1b"], ceiling),
        "diff_S4_S3": capture_diff(m, nm["S4"], nm["S3"], ceiling),
        "regret_ratio_S5_S4g": regret_ratio(m, nm["S5"], nm["S4g"], ceiling),
    }


def replica_code(test_point: float, rep_est: float, rep_lo: float, rep_hi: float) -> str:
    """Prueba contra réplica (adenda), con la cifra orientada (positivo = favorable).

    `sustained`: mismo signo y el IC de 2026 excluye el cero; `same_sign_ns`: mismo signo con
    IC que incluye el cero; `opposite`: signo opuesto. La réplica nunca da ni quita medalla.
    """
    if np.sign(test_point) != np.sign(rep_est):
        return "opposite"
    return "sustained" if (rep_lo > 0 or rep_hi < 0) else "same_sign_ns"


# ---------------------------------------------------------------- veredicto

#: Códigos de motivo por nivel (adenda). Los no estadísticos mandan sobre el límite, y el
#: límite manda sobre la reserva y sobre los motivos estadísticos.
NONSTAT_REASONS = ("tests_red", "pct80", "s5_below_s4_1pt")
STAT_REASONS = (
    "ci_includes_zero",
    "ci_negative",
    "below_2pts",
    "ratio_ci_includes_1",
    "ratio_between_090_1",
    "ratio_ci_above_1",
)
REASONS = ("ok", "ok_with_reserve", "limit", *NONSTAT_REASONS, *STAT_REASONS)


@dataclass(frozen=True)
class LevelResult:
    """Un nivel de la cadena.

    `passed`: el nivel se alcanzó en la cadena. `conditions_met`: sus condiciones se cumplen
    (también en los niveles descriptivos, posteriores al primer fallo). `reason`: código de
    motivo (ver `REASONS`). `sample`: "2025", "pooled" u otra etiqueta.
    """

    name: str
    evaluated: bool
    passed: bool
    reserva: bool = False
    borderline: bool = False
    wording: str = ""
    evidence: dict = field(default_factory=dict)
    reason: str = ""
    sample: str = ""
    descriptive: bool = False
    conditions_met: bool = False
    discrepancy: bool = False


@dataclass(frozen=True)
class Verdict:
    level: str  # "Sin Bronce", "Bronce", "Plata" u "Oro"
    wording: str
    levels: tuple[LevelResult, ...]

    @property
    def reasons(self) -> dict[str, str]:
        return {lv.name: lv.reason for lv in self.levels}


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


def resolve_reason(
    nonstat: str | None, borderline: bool, stat_fail: str | None, reserve: bool
) -> str:
    """Prioridad de la adenda: no estadístico > límite > estadístico > reserva > ok."""
    if nonstat:
        return nonstat
    if borderline:
        return "limit"
    if stat_fail:
        return stat_fail
    return "ok_with_reserve" if reserve else "ok"


def _label(name: str, reason: str) -> str:
    if reason == "ok":
        return name
    if reason == "ok_with_reserve":
        return f"{name} con reserva"
    if reason == "limit":
        return f"{name}: no se distingue (límite)"
    return f"Sin {name}"


def _level(
    name: str,
    reason: str,
    robust: dict[str, bool],
    evidence: dict,
    *,
    ci_ok: bool,
    borderline: bool,
    sample: str = "",
) -> LevelResult:
    if reason not in REASONS:
        raise ValueError(f"motivo desconocido: {reason!r}")
    met = reason in ("ok", "ok_with_reserve")
    return LevelResult(
        name,
        True,
        met,
        reason == "ok_with_reserve",
        bool(borderline),
        _label(name, reason),
        {**evidence, "robustness": robust},
        reason,
        sample,
        False,
        met,
        bool(not ci_ok and not all(robust.values())),
    )


def _halves_opposite(frame: pd.DataFrame, point_fn) -> tuple[bool, dict[int, float]]:
    halves = split_halves(frame)
    vals = {y: float(point_fn(h)) for y, h in halves.items() if len(h)}
    signs = {np.sign(v) for v in vals.values()}
    return (1.0 in signs and -1.0 in signs), vals


def _check_sample_labels(samples: Mapping[str, str]) -> None:
    if samples.get("Bronce", SAMPLE_2025) != SAMPLE_2025:
        raise ValueError("Bronce se juzga siempre en 2025")
    for lv in ("Plata", "Oro"):
        if samples.get(lv, SAMPLE_2025) not in (SAMPLE_2025, SAMPLE_POOLED):
            raise ValueError(f"muestra de {lv} debe ser '2025' o 'pooled'")


def verdict(
    margins: pd.DataFrame | Mapping[str, pd.DataFrame],
    *,
    tests_green: bool,
    highs_yalps_ok: bool,
    names: dict[str, str] | None = None,
    samples: Mapping[str, str] | None = None,
    strict: bool = True,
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
    """Cadena de niveles Bronce → Plata → Oro de C.10 con la adenda de la ficha C01.

    `margins`: un DataFrame para los tres niveles o un dict {"Bronce", "Plata", "Oro"} → muestra
    de cada nivel (Bronce: 2025; Plata y Oro: 2025 o el agrupado de `pool_runs`). `samples`
    etiqueta cada muestra ("2025" o "pooled"); en el agrupado, si las dos mitades (por año) van
    en sentidos opuestos, el nivel queda "con reserva" y se guardan las cifras por año.

    `strict` (por omisión, y siempre en la corrida confirmatoria): si a una muestra le falta
    el techo o alguna de S1b, S3, S4, S4g y S5, `KeyError`. Sin `strict`, el nivel sin columnas
    queda "no evaluado".

    Cada nivel devuelve un código de motivo (`REASONS`), con la prioridad de la adenda: el
    motivo no estadístico (tests, 80 %, holgura de S5) manda sobre el límite; el límite (un
    límite del IC a menos de 0,05·SE de su umbral, SE del esquema principal) manda sobre la
    reserva y sobre el motivo estadístico. Principal: primer bloque de `blocks`; robustez: los
    demás y el DM (HLN, h = 2; en Oro sobre M_S5 − M_S4g). Si el principal pasa y la robustez
    no coincide → "con reserva" (la cadena sigue); si el principal no pasa y alguna robustez sí
    → no se alcanza y `discrepancy` queda en True. Los umbrales puntuales no se redondean.

    La cadena es de niveles: cuenta el prefijo de niveles alcanzados; los posteriores al primer
    fallo se calculan igual, pero quedan como descriptivos (`descriptive`, sin medalla).
    """
    nm = {k: k for k in ROLES}
    nm.update(names or {})
    if isinstance(margins, pd.DataFrame):
        frames = {lv: margins for lv in LEVELS}
    else:
        miss = [lv for lv in LEVELS if lv not in margins]
        if miss:
            raise KeyError(f"faltan muestras para {miss}")
        frames = {lv: margins[lv] for lv in LEVELS}
    labels = dict(samples or {})
    if samples is not None:
        _check_sample_labels(labels)
    need = {
        "Bronce": [ceiling, nm["S1b"], nm["S3"]],
        "Plata": [ceiling, nm["S3"], nm["S4"]],
        "Oro": [ceiling, nm["S4"], nm["S4g"], nm["S5"]],
    }
    if strict:
        every = [ceiling, *(nm[r] for r in ROLES)]
        for lv, fr in frames.items():
            miss = [c for c in every if c not in fr.columns]
            if miss:
                raise KeyError(f"modo estricto: faltan {miss} en la muestra de {lv}")
    main = blocks[0]
    kw = dict(ceiling=ceiling, block=main, B=B, seed=seed)
    f = BORDERLINE_SE_FRACTION
    pos = lambda c: c.lo > 0  # noqa: E731
    below1 = lambda c: c.hi < 1.0  # noqa: E731
    raw: list[LevelResult] = []

    for name in LEVELS:
        fr = frames[name]
        sample = labels.get(name, "")
        if any(c not in fr.columns for c in need[name]):
            raw.append(LevelResult(name, False, False, wording=f"{name}: no evaluado"))
            continue
        halves_opp, halves = False, {}
        if name == "Bronce":
            a, b, stat, ok_fn = nm["S3"], nm["S1b"], "diff", pos
            ci = bootstrap(fr, stat, a, b, **kw)
            ci_ok = ok_fn(ci)
            nonstat = None if (tests_green and highs_yalps_ok) else "tests_red"
            stat_fail = None if ci_ok else ("ci_negative" if ci.hi < 0 else "ci_includes_zero")
            bl = abs(ci.lo) < f * ci.se
            ev = {"tests_green": tests_green, "highs_yalps_ok": highs_yalps_ok, "diff_S3_S1b": ci}
        elif name == "Plata":
            a, b, stat, ok_fn = nm["S4"], nm["S3"], "diff", pos
            cap = capture(fr, a, ceiling)
            ci = bootstrap(fr, stat, a, b, **kw)
            ci_ok = ok_fn(ci)
            nonstat = "pct80" if cap < plata_capture_min else None
            if ci.hi < 0:
                stat_fail = "ci_negative"
            elif not ci_ok:
                stat_fail = "ci_includes_zero"
            elif ci.estimate < plata_diff_min:
                stat_fail = "below_2pts"
            else:
                stat_fail = None
            bl = abs(ci.lo) < f * ci.se
            ev = {"capture_S4": cap, "diff_S4_S3": ci}
            if sample == SAMPLE_POOLED:
                halves_opp, halves = _halves_opposite(
                    fr, lambda h: capture_diff(h, nm["S4"], nm["S3"], ceiling)
                )
        else:
            a, b, stat, ok_fn = nm["S5"], nm["S4g"], "regret_ratio", below1
            ci = bootstrap(fr, stat, a, b, **kw)
            ci_ok = ok_fn(ci)
            gap = capture(fr, nm["S5"], ceiling) - capture(fr, nm["S4"], ceiling)
            nonstat = "s5_below_s4_1pt" if gap < -oro_s5_slack else None
            if ci.lo > 1.0:
                stat_fail = "ratio_ci_above_1"
            elif not ci_ok:
                stat_fail = "ratio_ci_includes_1"
            elif ci.estimate > oro_ratio_max:
                stat_fail = "ratio_between_090_1"
            else:
                stat_fail = None
            bl = abs(ci.hi - 1.0) < f * ci.se
            ev = {"regret_ratio": ci, "gap_S5_S4": gap}
            if sample == SAMPLE_POOLED:
                halves_opp, halves = _halves_opposite(
                    fr, lambda h: 1.0 - regret_ratio(h, nm["S5"], nm["S4g"], ceiling)
                )
        # S5 mejor que S4g ⇔ regret menor ⇔ M_S5 − M_S4g > 0 en el DM
        rob = _robust(fr, stat, a, b, ceiling, blocks, B, seed, ci_ok, ok_fn, 1.0, alpha)
        reserve = (ci_ok and not all(rob.values())) or halves_opp
        reason = resolve_reason(nonstat, bl, stat_fail, reserve)
        if halves:
            ev = {**ev, "halves": halves, "halves_opposite": halves_opp}
        raw.append(_level(name, reason, rob, ev, ci_ok=ci_ok, borderline=bl, sample=sample))

    # la cadena se detiene en el primer nivel no alcanzado; lo posterior es descriptivo
    levels: list[LevelResult] = []
    stopped = False
    for lv in raw:
        if stopped and lv.evaluated:
            lv = replace(lv, passed=False, reserva=False, descriptive=True,
                         wording=f"{lv.name}: descriptivo")
        elif not lv.passed:
            stopped = True
        levels.append(lv)
    prefix = [lv for lv in levels if lv.passed and not lv.descriptive]
    stop = levels[len(prefix)] if len(prefix) < len(levels) else None
    parts = [prefix[-1].wording] if prefix else []
    if stop is not None and stop.evaluated:
        parts.append(stop.wording)
    level = prefix[-1].name if prefix else "Sin Bronce"
    return Verdict(level, "; ".join(parts), tuple(levels))
