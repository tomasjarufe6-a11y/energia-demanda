"""Corrida confirmatoria de la ficha C01 (HC3 → HC4 → HC6), de punta a punta y sin intervención.

Dos etapas:

1. `prepare` (validación, antes de abrir; no necesita la frase): elige k de S3, S4, S4g y S5
   (λ, L2, lr y épocas) en la validación que decide; calcula el b̂ de Politis-White de los tres
   contrastes y el bloque principal; el SE_val y el MDE por contraste y la muestra de Plata y de
   Oro (2025 o agrupado). Escribe `reports/bess/C01_congelado.json` y las líneas para las
   "Anotaciones previas" de la ficha, que se completan y se suben con commit antes de abrir.
2. `run` (apertura): exige, en este orden,
   - la frase en `BESS_FINAL_TEST` (`split.final_test_open()`);
   - que el resultado no exista todavía (una mirada por versión);
   - la constancia de los tests de C.5.11 y de la reproducción del techo HiGHS/YALPS en verde
     (`reports/bess/C01_constancia.json`, o `--run-tests` para correr los tests aquí);
   - las "Anotaciones previas" de la ficha, ninguna vacía y coherentes con el congelado;
   corre las seis estrategias en 2025 y en 2026 (cada corrida con s = 0 inicial y su propio
   S0; S4, S4g y S5 con recalibración mensual e hiperparámetros congelados), renombra las
   columnas a S0, S1b, S3, S4, S4g y S5 (falla si falta alguna), aplica las exclusiones
   (decide "sin"), arma la muestra de cada nivel, calcula el veredicto en modo estricto con la
   semilla 20261215 y el bloque principal, y escribe `reports/bess/C01_resultado.json` con la
   redacción elegida por código de motivo.

`--synthetic` corre las dos etapas sobre precios sintéticos, con el calendario corrido 8 años
hacia atrás (para no tocar días protegidos) y sin la frase, con modelos abreviados. Escribe
`reports/bess/C01_resultado_sintetico.json` y nunca el resultado real.

CLI:
    uv run python -m energia.bess.confirm --synthetic
    uv run python -m energia.bess.confirm prepare --prices P.parquet --column C [--hook N=F]
    uv run python -m energia.bess.confirm run --prices P.parquet --column C [--hook N=F]
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, field, replace
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from energia.bess import split
from energia.bess.backtest import Solver, ceiling_global, code_fingerprint, run
from energia.bess.battery import REFERENCE, Battery
from energia.bess.blocklen import block_scheme, contrast_blocks
from energia.bess.contracts import gate
from energia.bess.evaluation import (
    DEFAULT_B,
    DEFAULT_SEED,
    EXCLUSIONS_D12,
    ORO_MDE_MAX,
    PLATA_MDE_MAX,
    SAMPLE_2025,
    SAMPLE_POOLED,
    Verdict,
    apply_exclusions,
    bootstrap,
    capture,
    mde_test,
    pool_runs,
    replica_code,
    sample_for_level,
    verdict,
)
from energia.bess.forecast.dfl import DFLConfig, DFLForecaster, select_twins
from energia.bess.forecast.features import ExogenousForecast
from energia.bess.s4 import S4, S4_GRID, S4Config, select_s3_k, select_s4, twin_backtest_regret
from energia.bess.strategies import Oracle, SeasonalNaive, SimpleRule

ROOT = Path(__file__).resolve().parents[3]
FICHA = ROOT / "docs" / "experimentos" / "C01-cadena-confirmatoria-baterias.md"
REPORTS = ROOT / "reports" / "bess"
RESULT = REPORTS / "C01_resultado.json"
FROZEN = REPORTS / "C01_congelado.json"
CONSTANCIA = REPORTS / "C01_constancia.json"
SYN_RESULT = REPORTS / "C01_resultado_sintetico.json"
MIRADAS = ROOT / "reports" / "miradas.json"
OPENED = REPORTS / "C01_abierta.json"
MARGINS_OUT = REPORTS / "C01_margenes.parquet"
EXCLUSIONS_CSV = ROOT / "data" / "reference" / "bess_exclusiones_eaf.csv"
FROZEN_SHA_LABEL = "sha256 de C01_congelado.json"
MIRADA_TRAMO = "bess-prueba"

ROLES_ALL = ("S0", "S1b", "S3", "S4", "S4g", "S5")
ANNOTATIONS_HEADER = "### Anotaciones previas a la apertura"
NOISE_SEED = 20261215
LAGS_NOISE_DROP = 0.01  # 1 punto de captura de S4
HIGHS_YALPS_TOL = 1e-4  # < 0,01 %


# ================================================================ períodos


@dataclass(frozen=True)
class Periods:
    stop: tuple[date, date]
    decide: tuple[date, date]
    test: tuple[date, date]
    replica: tuple[date, date]


REAL_PERIODS = Periods(
    stop=(split.VAL_START, split.VAL_DECIDE_START - timedelta(days=1)),
    decide=(split.VAL_DECIDE_START, split.VAL_END),
    test=(split.TEST_START, split.TEST_END),
    replica=(split.REPLICA_START, split.REPLICA_END),
)


def _shift(d: date, years: int) -> date:
    return d.replace(year=d.year - years)


def synthetic_periods(years: int = 8) -> Periods:
    """El calendario real corrido `years` años atrás (2024 → 2016: ambos bisiestos)."""
    if years % 4:
        raise ValueError("el corrimiento debe ser múltiplo de 4 años (bisiestos)")
    f = lambda p: (_shift(p[0], years), _shift(p[1], years))  # noqa: E731
    r = REAL_PERIODS
    return Periods(f(r.stop), f(r.decide), f(r.test), f(r.replica))


# ================================================================ chequeos previos


class ConfirmError(RuntimeError):
    """La corrida confirmatoria no puede abrir (falta una condición)."""


def require_phrase() -> None:
    if not split.final_test_open():
        raise ConfirmError("falta la frase en BESS_FINAL_TEST: la prueba sigue cerrada")


def rename_columns(margins: pd.DataFrame, mapping: Mapping[str, str]) -> pd.DataFrame:
    """Renombra {columna: rol} y deja exactamente S0, S1b, S3, S4, S4g y S5 (en ese orden).

    Falla con `KeyError` si falta alguna columna o algún rol.
    """
    miss_cols = [c for c in mapping if c not in margins.columns]
    if miss_cols:
        raise KeyError(f"faltan columnas {miss_cols} en los márgenes")
    out = margins.rename(columns=dict(mapping))
    miss = [r for r in ROLES_ALL if r not in out.columns]
    if miss:
        raise KeyError(f"faltan los roles {miss} (columnas: {list(margins.columns)})")
    if out.columns.duplicated().any():
        raise KeyError("dos columnas con el mismo rol")
    return out[list(ROLES_ALL)]


def read_annotations(text: str) -> dict[str, str]:
    """Ítems "- etiqueta: valor" de la sección "Anotaciones previas a la apertura"."""
    lines = text.splitlines()
    try:
        i = next(k for k, ln in enumerate(lines) if ln.strip().startswith(ANNOTATIONS_HEADER))
    except StopIteration:
        raise ConfirmError("la ficha no tiene la sección de anotaciones previas") from None
    out: dict[str, str] = {}
    last = None
    for ln in lines[i + 1 :]:
        st = ln.strip()
        if st.startswith("#") or st.startswith("---"):
            break
        if st.startswith("- "):
            label, sep, value = st[2:].partition(":")
            if not sep:
                raise ConfirmError(f"anotación sin ':' → {st!r}")
            last = label.strip()
            out[last] = value.strip()
        elif st and last is not None:  # continuación de la línea anterior
            out[last] = (out[last] + " " + st).strip()
    if not out:
        raise ConfirmError("la sección de anotaciones previas está vacía")
    return out


def check_annotations(ann: Mapping[str, str]) -> None:
    empty = [k for k, v in ann.items() if not v]
    if empty:
        raise ConfirmError(f"anotaciones previas vacías: {empty}")


def _find(ann: Mapping[str, str], prefix: str) -> str:
    for k, v in ann.items():
        if k.lower().startswith(prefix.lower()):
            return v
    raise ConfirmError(f"falta la anotación {prefix!r}")


def check_annotations_match(ann: Mapping[str, str], frozen: Mapping) -> None:
    """Coherencia mínima ficha ↔ congelado: S4 elegido, k de S3 y bloque principal."""
    checks = [
        ("S4 elegido", frozen["s4"]),
        ("k de S3", str(frozen["k_s3"])),
        ("b de Politis-White", str(frozen["main_block"])),
    ]
    bad = []
    for label, val in checks:
        if not re.search(rf"(?<![\w.+]){re.escape(val)}(?![\w.+])", _find(ann, label)):
            bad.append((label, val))
    if bad:
        raise ConfirmError(f"las anotaciones no coinciden con el congelado: {bad}")


def parse_exclusions(text: str) -> list[date]:
    """Fechas AAAA-MM-DD de la anotación de exclusiones EAF/ENS."""
    return sorted({date.fromisoformat(m) for m in re.findall(r"\d{4}-\d{2}-\d{2}", text)})


def exclusions_from_csv(path: Path = EXCLUSIONS_CSV) -> list[date]:
    """Días de la lista EAF/ENS: cada evento de `inicio` a `fin`, ambos incluidos."""
    df = pd.read_csv(path)
    out: set[date] = set()
    for a, b in zip(df["inicio"], df["fin"], strict=True):
        d, e = date.fromisoformat(str(a)), date.fromisoformat(str(b))
        if e < d:
            raise ConfirmError(f"evento con fin < inicio: {a} → {b}")
        while d <= e:
            out.add(d)
            d += timedelta(days=1)
    return sorted(out)


def check_exclusions_match(annotated: Sequence[date], csv_days: Sequence[date]) -> None:
    """La anotación debe listar exactamente los días del CSV (no rangos ni referencias)."""
    a, c = set(annotated), set(csv_days)
    if a != c:
        raise ConfirmError(f"las exclusiones anotadas no son las del CSV: faltan "
                           f"{sorted(c - a)[:5]}…, sobran {sorted(a - c)[:5]}…")


def check_clean_tree(paths: Sequence[Path]) -> None:
    """Nada de lo que decide la corrida puede tener cambios sin commit."""
    rel = [str(p.relative_to(ROOT)) if p.is_absolute() else str(p) for p in paths]
    r = subprocess.run(["git", "status", "--porcelain", "--", *rel], cwd=ROOT,
                       capture_output=True, text=True)
    if r.returncode != 0 or r.stdout.strip():
        raise ConfirmError("hay cambios sin commit en lo que decide la corrida:\n" + r.stdout)


def file_sha256(path: Path) -> str:
    import hashlib

    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_frozen_annotation(ann: Mapping[str, str], frozen_path: Path, frozen: Mapping) -> None:
    """El sha256 del congelado y la muestra de Plata y Oro deben coincidir con la ficha."""
    if file_sha256(frozen_path) not in _find(ann, FROZEN_SHA_LABEL):
        raise ConfirmError("el sha256 anotado no es el de C01_congelado.json")
    se_line = _find(ann, "SE_val y MDE")
    for lv in ("Plata", "Oro"):
        if f"{lv} {frozen['samples'][lv]}" not in se_line:
            raise ConfirmError(f"la muestra anotada de {lv} no es la del congelado")


def check_lags_annotation(ann: Mapping[str, str], lags: str) -> None:
    v = _find(ann, "Versión de los rezagos").lower()
    want = "en línea" if lags == "online" else "ruido"
    if want not in v:
        raise ConfirmError(f"--lags {lags} no coincide con la anotación de rezagos ({v!r})")


def check_complete_hours(prices: pd.Series, start: date, end: date) -> None:
    """Todas las horas locales de [start, end] (con cambios de hora) deben tener precio; si no,
    la corrida no se abre (la regla de imputación va en el recorte, antes de abrir)."""
    from energia.bess.contracts import day_index

    want = day_index(start, (end - start).days + 1)
    miss = want[~want.isin(prices.dropna().index)]
    if len(miss):
        raise ConfirmError(f"faltan {len(miss)} horas de precio en {start}→{end} "
                           f"(p. ej. {[str(t) for t in miss[:4]]})")


def check_mirada(path: Path = MIRADAS, *, check_git: bool = True) -> dict:
    """La apertura exige una entrada en `miradas.json` con el tramo `bess-prueba`, registrada
    y con commit antes de calcular nada (regla del registro de miradas)."""
    if not path.exists():
        raise ConfirmError(f"falta {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    hits = [m for m in data.get("miradas", []) if MIRADA_TRAMO in m.get("tramos", [])]
    if len(hits) != 1:
        raise ConfirmError(f"miradas.json debe tener exactamente una entrada con '{MIRADA_TRAMO}'"
                           f" (tiene {len(hits)})")
    if check_git:
        r = subprocess.run(["git", "status", "--porcelain", "--", str(path)], cwd=ROOT,
                           capture_output=True, text=True)
        if r.returncode != 0 or r.stdout.strip():
            raise ConfirmError("miradas.json tiene cambios sin commit: registrar la mirada primero")
    return hits[0]


def check_preconditions(
    constancia: Path = CONSTANCIA, *, run_tests: bool = False, git_sha: str | None = None
) -> dict:
    """Tests de C.5.11 y reproducción HiGHS/YALPS en verde, o no se abre.

    La constancia es un JSON con `tests_green` (bool), `highs_yalps_ok` (bool),
    `highs_yalps_max_rel_diff` (fracción) y `git_sha`. Si `git_sha` se da, debe coincidir.
    Con `run_tests`, además corre `pytest -q tests/bess -m "not slow"` y exige que pase.
    """
    if not constancia.exists():
        raise ConfirmError(f"falta la constancia {constancia}")
    c = json.loads(constancia.read_text(encoding="utf-8"))
    if c.get("tests_green") is not True or c.get("highs_yalps_ok") is not True:
        raise ConfirmError("la constancia no está en verde (tests o HiGHS/YALPS)")
    diff = c.get("highs_yalps_max_rel_diff")
    if diff is None or not float(diff) < HIGHS_YALPS_TOL:
        raise ConfirmError(f"HiGHS/YALPS difieren en {diff} (tope {HIGHS_YALPS_TOL})")
    if git_sha is not None and c.get("git_sha") != git_sha:
        raise ConfirmError("la constancia es de otro SHA del código")
    if run_tests:
        r = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "tests/bess", "-m", "not slow"],
            cwd=ROOT, capture_output=True, text=True,
        )
        if r.returncode != 0:
            raise ConfirmError("los tests de tests/bess no están en verde")
        c = {**c, "tests_rerun": True}
    return c


# ================================================================ ajustes


@dataclass
class Settings:
    """Lo que no es diseño: en la corrida real, todo en los valores por omisión del código."""

    battery: Battery = REFERENCE
    solver: Solver = "linprog"
    B: int = DEFAULT_B
    seed: int = DEFAULT_SEED
    lear_kwargs: dict = field(default_factory=dict)
    lgbm_kwargs: dict = field(default_factory=dict)
    dfl_base: DFLConfig = field(default_factory=DFLConfig)
    budget: int | None = None  # None: `dfl.DEFAULT_BUDGET`
    s3_ks: tuple[int, ...] = (1, 2, 3, 4, 6, 8)
    s4_grid: tuple[S4Config, ...] | None = None
    lags: str = "online"  # "online" o "noise"
    noise_sd: float | None = None
    online_prices: pd.Series | None = None  # CMg en línea de la barra (rezagos con lags="online")


def _dfl_from_frozen(d: Mapping, base: DFLConfig, hooks) -> DFLForecaster:
    cfg = replace(
        base, l2=d["l2"], lr=d["lr"], stop_period=None, stop_days=0,
        epochs_by_seed=tuple(tuple(x) for x in d["epochs_by_seed"]),
    )
    return DFLForecaster(d["lam"], cfg, hooks, name=d["name"])


def _dfl_summary(m: DFLForecaster) -> dict:
    return {
        "name": m.name, "lam": m.lam, "l2": m.config.l2, "lr": m.config.lr,
        "epochs_by_seed": [[lg.seed, max(1, int(lg.best_epoch))] for lg in m.logs_],
    }


def _s4_config(label: str) -> S4Config:
    model, _, h = label.partition("+")
    return S4Config(model, h == "hooks")  # type: ignore[arg-type]


# ================================================================ etapa 1: validación


def s4_grid(st: Settings, hooks: Sequence[ExogenousForecast]) -> tuple[S4Config, ...]:
    """Grilla de S4: la de `Settings`, o la del código; sin ganchos entregados, solo "sin ganchos"
    (adenda 3 de C01: no hay ganchos fuera de muestra que cubran el ajuste)."""
    if st.s4_grid:
        return tuple(st.s4_grid)
    return S4_GRID if hooks else tuple(c for c in S4_GRID if not c.hooks)


def prepare(
    prices: pd.Series,
    hooks: Sequence[ExogenousForecast],
    periods: Periods = REAL_PERIODS,
    settings: Settings | None = None,
) -> dict:
    """Elecciones de la validación que decide (ver el docstring del módulo)."""
    st = settings or Settings()
    b, a0, a1 = st.battery, *periods.decide
    win = periods.decide
    k, tab_k, m_k = select_s3_k(prices, b, a0, a1, ks=st.s3_ks, window=win, solver=st.solver)
    grid_kw = {"grid": s4_grid(st, hooks)}
    s4cfg, tab_s4, m_s4 = select_s4(
        prices, b, a0, a1, hooks, window=win, lear_kwargs=st.lear_kwargs,
        lgbm_kwargs=st.lgbm_kwargs, solver=st.solver, **grid_kw,
    )
    hook_fn = twin_backtest_regret(prices, b, a0, a1, window=win, solver=st.solver)
    budget_kw = {} if st.budget is None else {"budget": st.budget}
    sel = select_twins(
        st.dfl_base, prices, gate(a0), hooks, backtest_regret=hook_fn,
        stop_period=periods.stop, **budget_kw,
    )
    s1b = run(SimpleRule.monthly(), prices, b, a0, a1, solver=st.solver).margins
    val = pd.DataFrame({
        "S0": m_k["S0"], "S1b": s1b, "S3": m_k[str(k)], "S4": m_s4[s4cfg.label],
        "S4g": hook_fn.margins[id(sel.s4g)], "S5": hook_fn.margins[id(sel.s5)],
    })
    diffs = {
        "S3-S1b": val["S3"] - val["S1b"],
        "S4-S3": val["S4"] - val["S3"],
        "S5-S4g": val["S5"] - val["S4g"],
    }
    pw = contrast_blocks({kk: v.to_numpy() for kk, v in diffs.items()})
    main = pw["main_block"]
    kw = dict(block=main, B=st.B, seed=st.seed)
    se = {
        "S3-S1b": bootstrap(val, "diff", "S3", "S1b", **kw).se,
        "S4-S3": bootstrap(val, "diff", "S4", "S3", **kw).se,
        "S5/S4g": bootstrap(val, "regret_ratio", "S5", "S4g", **kw).se,
    }
    n_val = len(val)
    mde = {kk: mde_test(v, n_val=n_val) for kk, v in se.items()}
    samples = {
        "Bronce": SAMPLE_2025,
        "Plata": sample_for_level(mde["S4-S3"], PLATA_MDE_MAX),
        "Oro": sample_for_level(mde["S5/S4g"], ORO_MDE_MAX),
    }
    return {
        "periods": {k_: [str(x) for x in v] for k_, v in asdict(periods).items()},
        "k_s3": k,
        "s4": s4cfg.label,
        "s4g": _dfl_summary(sel.s4g),
        "s5": _dfl_summary(sel.s5),
        "lambda": sel.lam,
        "b_hat": pw["b_hat"],
        "main_block": main,
        "blocks": list(pw["blocks"]),
        "n_val": n_val,
        "se_val": se,
        "mde": mde,
        "samples": samples,
        "validation_capture": {c: capture(val, c) for c in ROLES_ALL[1:]},
        "tables": {
            "s3_k": tab_k.reset_index().to_dict("records"),
            "s4": tab_s4.reset_index().to_dict("records"),
            "s4g": sel.table_s4g.to_dict("records"),
            "s5": sel.table_s5.to_dict("records"),
            "lambda": sel.table_lambda.to_dict("records"),
        },
        "code": code_fingerprint(),
    }


def annotation_lines(frozen: Mapping, *, b_version: str, exclusions: str, lags: str,
                     code_sha: str, thresholds: str = "ninguna") -> list[str]:
    """Líneas para completar las "Anotaciones previas a la apertura" de la ficha."""
    f = frozen
    bh = ", ".join(f"{k} {v:.2f}" for k, v in f["b_hat"].items())
    se = "; ".join(
        f"{k}: SE {f['se_val'][k]:.4g}, MDE {f['mde'][k]:.4g}" for k in f["se_val"]
    )
    return [
        f"- SHA del código congelado: {code_sha}",
        f"- SHA de la versión de B usada (o \"ingenuo semanal\"): {b_version}",
        f"- S4 elegido: {f['s4']}",
        f"- k de S3: {f['k_s3']}",
        f"- λ, L2 y lr de S5; L2 y lr de S4g: S5 λ {f['s5']['lam']:.4g}, L2 {f['s5']['l2']:.4g}, "
        f"lr {f['s5']['lr']:g}; S4g L2 {f['s4g']['l2']:.4g}, lr {f['s4g']['lr']:g}",
        f"- b de Politis-White por contraste y bloque principal: {bh}; principal "
        f"{f['main_block']}",
        f"- SE_val y MDE por contraste; muestra de Plata y de Oro (2025 o agrupado): {se}; "
        f"Plata {f['samples']['Plata']}, Oro {f['samples']['Oro']}",
        f"- Lista de exclusiones EAF/ENS 2025–2026 (fechas y fuente): {exclusions}",
        f"- Versión de los rezagos (en línea, o ruido inyectado / sin ruido): {lags}",
        f"- Revisión única de umbrales (C.10), si la hubo, con su razón: {thresholds}",
        f"- {FROZEN_SHA_LABEL}: {file_sha256(FROZEN) if FROZEN.exists() else '<sha256>'}",
    ]


# ================================================================ etapa 2: apertura


def revision_noise(
    prices: pd.Series, rel_sd: float, start: date, seed: int = NOISE_SEED
) -> pd.Series:
    """Ruido de revisión multiplicativo, N(0, rel_sd), en las horas desde `start` (≥ 0)."""
    rng = np.random.default_rng(seed)
    out = prices.astype(float).copy()
    mask = np.asarray(out.index.date >= start)
    out[mask] = np.clip(out[mask] * (1.0 + rng.normal(0.0, rel_sd, mask.sum())), 0.0, None)
    return out


def choose_lags_version(capture_clean: float, capture_noise: float) -> str:
    """Sin CMg en línea: decide la corrida con ruido si la captura de S4 baja > 1 punto."""
    return "noise" if capture_clean - capture_noise > LAGS_NOISE_DROP else "clean"


def _strategies(frozen: Mapping, hooks, st: Settings) -> dict[str, object]:
    return {
        "S1b": SimpleRule.monthly(),
        "S3": SeasonalNaive(k=int(frozen["k_s3"])),
        "S4": S4(_s4_config(frozen["s4"]), hooks, lear_kwargs=st.lear_kwargs,
                 lgbm_kwargs=st.lgbm_kwargs),
        "S4g": _dfl_from_frozen(frozen["s4g"], st.dfl_base, hooks),
        "S5": _dfl_from_frozen(frozen["s5"], st.dfl_base, hooks),
    }


ONLINE_LEAD_DAYS = 35  # historia en línea mínima antes de la prueba (la ventana de S3/S4 más corta)
ONLINE_MIN_COVERAGE = 0.99


def online_history(
    prices: pd.Series, online: pd.Series | None, start: date, end: date
) -> tuple[pd.Series, dict]:
    """Rezagos con el CMg en línea (C01, adenda 1: "si hay CMg en línea para 2025–2026, decide
    la corrida con esos rezagos"). Empalma: en línea donde existe, definitivo antes. Exige
    cobertura ≥ 99 % de las horas de [start, end]; si no, falla (nunca cae en silencio a los
    definitivos, que son el sesgo optimista que la revisión pidió evitar)."""
    if online is None or online.empty:
        raise ConfirmError("lags='online' necesita la serie del CMg en línea (--online-prices)")
    online = online.astype(float).sort_index()
    online = online[~online.index.duplicated(keep="last")]
    idx = prices.index[(prices.index.date >= start) & (prices.index.date <= end)]
    cov = float(idx.isin(online.index).mean()) if len(idx) else 0.0
    if cov < ONLINE_MIN_COVERAGE:
        raise ConfirmError(f"el CMg en línea cubre {cov:.1%} de las horas de {start}→{end}"
                           f" (mínimo {ONLINE_MIN_COVERAGE:.0%})")
    hist = prices.astype(float).copy()
    common = hist.index.intersection(online.index)
    hist.loc[common] = online.loc[common]
    missing = idx[~idx.isin(online.index)]
    return hist, {"version": "online", "coverage": cov, "online_from": str(online.index.min()),
                  "online_hours_used": int(len(common)),
                  "hours_with_definitive_lags": [str(t) for t in missing]}


def run_period(
    prices: pd.Series,
    hooks,
    frozen: Mapping,
    start: date,
    end: date,
    st: Settings,
    history_prices: pd.Series | None = None,
    only: Sequence[str] | None = None,
) -> tuple[pd.DataFrame, pd.Series]:
    """Márgenes de una corrida (s = 0 inicial, su propio S0), recalibración mensual.

    Devuelve (márgenes con las columnas de las estrategias + S0, S0r descriptivo)."""
    b = st.battery
    strat = _strategies(frozen, hooks, st)
    cols = {"S0": ceiling_global(prices, b, start, end, solver=st.solver).margins}
    for role, s in strat.items():
        if only is not None and role not in only:
            continue
        r = run(s, prices, b, start, end, solver=st.solver, refit="monthly",
                history_prices=history_prices)
        cols[s.name if role not in ("S4g", "S5") else role] = r.margins
    s0r = None
    if only is None:
        s0r = run(Oracle(prices), prices, b, start, end, solver=st.solver).margins
    return pd.DataFrame(cols), s0r


def _ci(c) -> dict:
    return {"estimate": c.estimate, "lo": c.lo, "hi": c.hi, "se": c.se, "block": c.block,
            "B": c.B}


def _n(x: float, d: int = 1) -> str:
    return f"{x:.{d}f}".replace(".", ",")


def _pts(c) -> tuple[str, str]:
    return _n(100 * c["estimate"]), f"[{_n(100 * c['lo'])}, {_n(100 * c['hi'])}]"


def _vs_naive(d: Mapping, x: str, ic: str) -> str:
    """Frase honesta de S4 − S3 cuando el nivel cae por otro motivo (p. ej., el 80 %)."""
    if d["lo"] > 0:
        extra = "" if d["estimate"] >= 0.02 else ", menos de los 2 puntos de la meta"
        return f"mejora en {x} puntos {ic}{extra}"
    if d["hi"] < 0:
        return f"el ingenuo fue mejor ({x} puntos, IC {ic})"
    return f"no se distingue ({x} puntos, IC {ic})"


def render_wording(v: Verdict, figs: Mapping, *, pooled_label: str = "2025–2026") -> str:
    """Redacción por código de motivo (textos de la ficha y de la adenda, escritos antes)."""
    lv = {x.name: x for x in v.levels}
    b, p, o = lv["Bronce"], lv["Plata"], lv["Oro"]
    period = lambda x: pooled_label if x.sample == SAMPLE_POOLED else "2025"  # noqa: E731
    d31 = figs["diff_S3_S1b"]
    d43 = figs["diff_S4_S3"]
    rr = figs["regret_ratio"]
    z = _n(100 * figs["capture_S4"])
    x43, ic43 = _pts(d43)
    y = _n(100 * (1 - rr["estimate"]))
    ic_y = f"[{_n(100 * (1 - rr['hi']))}, {_n(100 * (1 - rr['lo']))}]"
    xr, ic_r = _n(rr["estimate"], 3), f"[{_n(rr['lo'], 3)}, {_n(rr['hi'], 3)}]"
    m31 = _n(100 * figs["mde"]["S3-S1b"])
    m43 = _n(100 * figs["mde"]["S4-S3"])
    mr = _n(figs["mde"]["S5/S4g"], 3)

    def bronce_text() -> str:
        x, ic = _pts(d31)
        return {
            "tests_red": "no se abre la prueba: los tests de C.5.11 o la reproducción del "
                         "techo HiGHS/YALPS no están en verde",
            "ci_includes_zero": f"en 2025 un pronóstico ingenuo no se distingue de una regla "
                                f"fija recalibrada ({x} puntos, IC {ic}; MDE {m31}); "
                                f"posiblemente porque la forma solar del precio es tan "
                                f"repetitiva que la regla captura casi lo mismo",
            "ci_negative": f"en 2025 la regla fija recalibrada le ganó al pronóstico ingenuo "
                           f"por {_n(-100 * d31['estimate'])} puntos "
                           f"[{_n(-100 * d31['hi'])}, {_n(-100 * d31['lo'])}]",
            "limit": f"en 2025, el ingenuo estacional frente a la regla fija recalibrada no se "
                     f"distingue (límite) ({x} puntos, IC {ic})",
        }[b.reason]

    def plata_text() -> str:
        per = period(p)
        one = "con un año de prueba" if p.sample != SAMPLE_POOLED else f"en {per}"
        return {
            "pct80": f"la captura total de mi pronóstico ({z} %) queda bajo el 80 % que me "
                     f"puse como meta; frente al ingenuo estacional, {_vs_naive(d43, x43, ic43)}",
            "ci_includes_zero": f"{one} no se distingue mi pronóstico del ingenuo estacional "
                                f"({x43} puntos, IC {ic43}; MDE {m43})",
            "ci_negative": f"el ingenuo estacional fue mejor que mi pronóstico ({x43} puntos, "
                           f"IC {ic43})",
            "below_2pts": f"mi pronóstico mejora al ingenuo estacional en {x43} puntos {ic43}, "
                          f"menos de los 2 puntos que me puse como meta; no alcanza Plata",
            "limit": f"mi pronóstico frente al ingenuo estacional: no se distingue (límite) "
                     f"({x43} puntos, IC {ic43})",
        }[p.reason]

    def plata_ok() -> str:
        return (f"Decidir con un pronóstico captura el {z} % del valor del arbitraje en Crucero "
                f"220 en {period(p)}, {x43} puntos {ic43} más que el ingenuo estacional")

    def oro_text() -> str:
        one = "con un año" if o.sample != SAMPLE_POOLED else f"en {period(o)}"
        w = _n(-100 * figs["gap_S5_S4"])
        return {
            "ok": f"entrenar el pronóstico con la pérdida de la decisión redujo el regret en "
                  f"{y} % {ic_y}",
            "ok_with_reserve": f"entrenar el pronóstico con la pérdida de la decisión redujo "
                               f"el regret en {y} % {ic_y}",
            "ratio_ci_includes_1": f"el cociente fue {xr}, pero {one} no se distingue de 1 "
                                   f"(IC {ic_r}; MDE {mr})",
            "ratio_between_090_1": f"redujo el regret en {y} % {ic_y}, menos del 10 % que me "
                                   f"puse como meta",
            "ratio_ci_above_1": f"entrenar con la pérdida de la decisión aumentó el regret "
                                f"(cociente {xr}, IC {ic_r})",
            "s5_below_s4_1pt": (f"S5 le gana a su gemela (cociente {xr} {ic_r}), pero captura "
                                if rr["hi"] < 1 and rr["estimate"] <= 0.90 else
                                f"S5 frente a su gemela: cociente {xr} (IC {ic_r}; MDE {mr}); "
                                f"además S5 captura ")
                               + f"{w} puntos menos que S4; el vivo sigue con S4",
            "limit": f"entrenar con la pérdida de la decisión: no se distingue (límite) "
                     f"(cociente {xr}, IC {ic_r})",
        }[o.reason]

    if not b.passed:
        parts = [bronce_text()]
    elif not p.passed:
        parts = [plata_text()]
    else:
        parts = [plata_ok() + "; " + oro_text()]
    for x in (b, p, o):
        if x.passed and x.reserva:
            why = []
            if not all(x.evidence["robustness"].values()):
                bad = [k for k, ok in x.evidence["robustness"].items() if not ok]
                why.append(f"no coincide la robustez ({', '.join(bad)})")
            if x.evidence.get("halves_opposite"):
                h = ", ".join(f"{yy}: {_n(100 * vv, 2)}" for yy, vv in x.evidence["halves"].items())
                why.append(f"las dos mitades del agrupado van en sentidos opuestos ({h})")
            parts.append(f"{x.name} con reserva: {'; '.join(why)}")
        if x.discrepancy:
            parts.append(f"{x.name}: el esquema principal no pasa y algún esquema de robustez "
                         f"sí; el nivel no se alcanza")
    if any(x.passed and x.sample == SAMPLE_POOLED for x in (p, o)):
        parts.append(f"Plata y Oro se juzgan en {pooled_label}: el agrupado ya usa 2026, así que "
                     "para esos niveles no hay réplica independiente; publico las cifras por año")
    if any(x.descriptive for x in v.levels):
        parts.append("Los contrastes posteriores al primer nivel no alcanzado se publican como "
                     "descriptivos: cifra e IC, sin 'significativo', sin medalla y sin decidir "
                     "el vivo")
    return ". ".join(s[0].upper() + s[1:] for s in parts) + "."


def replica_phrase(code: str, label: str, x: str, ic: str, test_x: str) -> str:
    if code == "sustained":
        return f"{label}: se sostuvo en 2026"
    if code == "same_sign_ns":
        return f"{label}: mismo sentido en 2026, sin distinguirse de cero ({x}, IC {ic})"
    return (f"{label}: el resultado de 2025 no se sostuvo en 2026 (régimen con ~5 GW de "
            f"baterías) (2025: {test_x}; 2026: {x}, IC {ic})")


def _jsonable(o):
    if isinstance(o, dict):
        return {str(k): _jsonable(v) for k, v in o.items()}
    if isinstance(o, list | tuple):
        return [_jsonable(v) for v in o]
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, date):
        return o.isoformat()
    if hasattr(o, "estimate") and hasattr(o, "replicates"):
        return _jsonable(_ci(o))
    return o


def _level_json(lv) -> dict:
    return _jsonable({
        "name": lv.name, "evaluated": lv.evaluated, "passed": lv.passed,
        "reason": lv.reason, "sample": lv.sample, "reserva": lv.reserva,
        "borderline": lv.borderline, "descriptive": lv.descriptive,
        "conditions_met": lv.conditions_met, "discrepancy": lv.discrepancy,
        "wording": lv.wording, "evidence": lv.evidence,
    })


def mde_for_samples(frozen: Mapping, frames: Mapping[str, pd.DataFrame]) -> dict:
    """MDE con el n de la muestra que juzga cada nivel (365 en 2025 o ~658 en el agrupado),
    a partir del SE_val congelado. Las frases del agrupado citan este, no el de 365 días."""
    se, n_val = frozen["se_val"], int(frozen["n_val"])
    lv = {"S3-S1b": "Bronce", "S4-S3": "Plata", "S5/S4g": "Oro"}
    return {c: mde_test(se[c], n_val=n_val, n_test=len(frames[lv[c]])) for c in lv}


def confirm(
    prices: pd.Series,
    hooks: Sequence[ExogenousForecast],
    frozen: Mapping,
    exclusions: Sequence[date],
    *,
    tests_green: bool,
    highs_yalps_ok: bool,
    periods: Periods = REAL_PERIODS,
    settings: Settings | None = None,
    margins_out: Path | None = None,
) -> dict:
    """Corre 2025 y 2026, arma las muestras por nivel, el veredicto y la redacción."""
    st = settings or Settings()
    t0, t1 = periods.test
    r0, r1 = periods.replica
    names = {"S1b": "S1b", f"S3(k={frozen['k_s3']})": "S3", "S4": "S4", "S4g": "S4g",
             "S5": "S5", "S0": "S0"}
    lags = {"version": "online"}
    hist = None
    if st.lags == "online":
        hist, lags = online_history(prices, st.online_prices, t0 - timedelta(days=ONLINE_LEAD_DAYS),
                                    r1)
    elif st.lags == "noise":
        if st.noise_sd is None:
            raise ConfirmError("lags='noise' necesita noise_sd (ruido de revisión medido)")
        noisy = revision_noise(prices, st.noise_sd, t0)
        clean4, _ = run_period(prices, hooks, frozen, t0, t1, st, only=("S4",))
        noise4, _ = run_period(prices, hooks, frozen, t0, t1, st, noisy, only=("S4",))
        c_clean, c_noise = capture(clean4, "S4"), capture(noise4, "S4")
        ver = choose_lags_version(c_clean, c_noise)
        lags = {"version": f"noise_{ver}", "capture_S4_clean": c_clean,
                "capture_S4_noise": c_noise, "noise_sd": st.noise_sd, "seed": NOISE_SEED}
        hist = noisy if ver == "noise" else None
    else:
        raise ConfirmError(f"lags desconocido: {st.lags!r}")
    raw_t, s0r_t = run_period(prices, hooks, frozen, t0, t1, st, hist)
    raw_r, s0r_r = run_period(prices, hooks, frozen, r0, r1, st, hist)
    test = rename_columns(raw_t, names)
    rep = rename_columns(raw_r, names)
    if margins_out is not None:  # antes del veredicto: un error después no obliga a recalcular
        pd.concat({"2025": test, "2026": rep}, names=["corrida"]).to_parquet(margins_out)
    ex = list(exclusions)
    samples = dict(frozen["samples"])

    def level_frames(exclude):
        t = apply_exclusions(test, exclude)
        pooled = pool_runs(test, rep, exclude)
        return {lv: (t if samples[lv] == SAMPLE_2025 else pooled) for lv in samples}

    blocks = tuple(frozen["blocks"])
    if blocks != block_scheme(int(frozen["main_block"])):
        raise ConfirmError("el esquema de bloques no sigue la regla de la adenda")
    vkw = dict(tests_green=tests_green, highs_yalps_ok=highs_yalps_ok, samples=samples,
               strict=True, blocks=blocks, B=st.B, seed=st.seed)
    v_sin = verdict(level_frames(ex), **vkw)
    v_con = verdict(level_frames([]), **vkw)
    lvs = {x.name: x for x in v_sin.levels}
    figs = {
        "diff_S3_S1b": _ci(lvs["Bronce"].evidence["diff_S3_S1b"]),
        "diff_S4_S3": _ci(lvs["Plata"].evidence["diff_S4_S3"]),
        "capture_S4": lvs["Plata"].evidence["capture_S4"],
        "regret_ratio": _ci(lvs["Oro"].evidence["regret_ratio"]),
        "gap_S5_S4": lvs["Oro"].evidence["gap_S5_S4"],
        "mde": mde_for_samples(frozen, level_frames(ex)),
    }
    text = render_wording(v_sin, figs)
    n_ex = len(test) - len(apply_exclusions(test, ex)) + len(rep) - len(apply_exclusions(rep, ex))
    if v_con.level != v_sin.level:
        text += (f" El resultado depende de {n_ex} días de falla del sistema (sin ellos: "
                 f"{v_sin.level}; con ellos: {v_con.level}).")
    # prueba contra réplica: solo niveles alcanzados con muestra 2025
    rep_sin = apply_exclusions(rep, ex)
    kw = dict(block=blocks[0], B=st.B, seed=st.seed)
    replica = {}
    specs = {
        "Bronce": ("S3 − S1b", "diff", "S3", "S1b", figs["diff_S3_S1b"]["estimate"], False),
        "Plata": ("S4 − S3", "diff", "S4", "S3", figs["diff_S4_S3"]["estimate"], False),
        "Oro": ("1 − cociente", "regret_ratio", "S5", "S4g",
                1 - figs["regret_ratio"]["estimate"], True),
    }
    for name, (label, stat, a, b_, tp, is_ratio) in specs.items():
        lv = lvs[name]
        if not lv.passed or lv.sample != SAMPLE_2025:
            continue
        c = bootstrap(rep_sin, stat, a, b_, **kw)
        est, lo, hi = c.estimate, c.lo, c.hi
        if is_ratio:
            est, lo, hi = 1 - c.estimate, 1 - c.hi, 1 - c.lo
        code = replica_code(tp, est, lo, hi)
        sc = 1 if is_ratio else 100
        d = 3 if is_ratio else 1
        phrase = replica_phrase(code, label, _n(sc * est, d), f"[{_n(sc * lo, d)}, "
                                f"{_n(sc * hi, d)}]", _n(sc * tp, d))
        replica[name] = {"code": code, "estimate": est, "lo": lo, "hi": hi, "phrase": phrase}
        text += f" {phrase}."
    live = {"Oro": "S5", "Plata": "S4"}.get(v_sin.level, "S3")
    return _jsonable({
        "level": v_sin.level,
        "reasons": v_sin.reasons,
        "wording": text,
        "verdict_label": v_sin.wording,
        "levels": [_level_json(x) for x in v_sin.levels],
        "with_exclusions_level": v_con.level,
        "with_exclusions_reasons": v_con.reasons,
        "exclusions": [d.isoformat() for d in ex],
        "n_excluded_days": n_ex,
        "samples": samples,
        "blocks": list(blocks),
        "seed": st.seed,
        "B": st.B,
        "lags": lags,
        "replica": replica,
        "live_strategy": live,
        "figures": figs,
        "capture_2025_sin_excluir": {c: capture(test, c) for c in ROLES_ALL[1:]},
        "capture_2026_sin_excluir": {c: capture(rep, c) for c in ROLES_ALL[1:]},
        "s0r_over_s0": {"2025": float(s0r_t.sum() / test["S0"].sum()),
                        "2026": float(s0r_r.sum() / rep["S0"].sum())},
        "n_days": {"2025": len(test), "2026": len(rep)},
        "tests_green": tests_green,
        "highs_yalps_ok": highs_yalps_ok,
        "frozen": {k: frozen[k] for k in ("k_s3", "s4", "s4g", "s5", "main_block", "mde")},
        "code": code_fingerprint(),
    })


def open_and_run(
    prices: pd.Series,
    hooks: Sequence[ExogenousForecast],
    *,
    ficha: Path = FICHA,
    frozen_path: Path = FROZEN,
    constancia: Path = CONSTANCIA,
    out: Path = RESULT,
    periods: Periods = REAL_PERIODS,
    settings: Settings | None = None,
    synthetic: bool = False,
    run_tests: bool = False,
) -> dict:
    """Todos los chequeos de apertura, la corrida y la escritura del resultado."""
    if not synthetic:
        require_phrase()
        if out.exists():
            raise ConfirmError(f"{out} ya existe: una mirada por versión")
    elif out == RESULT:
        raise ConfirmError("el ensayo sintético nunca escribe el resultado real")
    st = settings or Settings()
    if not synthetic:
        if OPENED.exists():
            raise ConfirmError(f"{OPENED} existe: la prueba ya se abrió una vez")
        check_mirada()
        check_clean_tree([ROOT / "src", ficha, frozen_path, EXCLUSIONS_CSV, MIRADAS])
    git_sha = None if synthetic else code_fingerprint()["git_sha"]
    pre = check_preconditions(constancia, run_tests=run_tests, git_sha=git_sha)
    ann = read_annotations(ficha.read_text(encoding="utf-8"))
    check_annotations(ann)
    frozen = json.loads(frozen_path.read_text(encoding="utf-8"))
    check_annotations_match(ann, frozen)
    exclusions = sorted(set(parse_exclusions(_find(ann, "Lista de exclusiones"))))
    if not synthetic:
        check_frozen_annotation(ann, frozen_path, frozen)
        check_lags_annotation(ann, st.lags)
        check_exclusions_match(exclusions, exclusions_from_csv())
        check_complete_hours(prices, periods.test[0], periods.replica[1])
        exclusions = sorted(set(exclusions) | set(EXCLUSIONS_D12))
        OPENED.parent.mkdir(parents=True, exist_ok=True)
        OPENED.write_text(json.dumps({"abierta_utc": pd.Timestamp.now(tz="UTC").isoformat(),
                                      "git_sha": git_sha, "lags": st.lags}, indent=2),
                          encoding="utf-8")
    res = confirm(
        prices, hooks, frozen, exclusions,
        tests_green=bool(pre["tests_green"]), highs_yalps_ok=bool(pre["highs_yalps_ok"]),
        periods=periods, settings=st, margins_out=None if synthetic else MARGINS_OUT,
    )
    res = {"synthetic": synthetic, "annotations": ann, "preconditions": pre, **res}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(_jsonable(res), ensure_ascii=False, indent=2), encoding="utf-8")
    return res


# ================================================================ ensayo sintético


def synthetic_settings() -> Settings:
    return Settings(
        B=2000,
        lear_kwargs={"windows": (56, 84)},
        lgbm_kwargs={"window_days": 364, "rounds": 40},
        dfl_base=DFLConfig(epochs=6, eval_every=2, patience=2, seeds=(0, 1)),
        budget=2,
        s3_ks=(1, 2, 4),
        lags="noise",
        noise_sd=0.05,
    )


def synthetic_world(periods: Periods, seed: int = 0):
    from energia.bess.forecast.synthetic import synthetic_cmg, synthetic_hook

    a = periods.stop[0] - timedelta(days=800)
    b = periods.replica[1] + timedelta(days=2)
    prices = synthetic_cmg(a, b, seed=seed)
    hooks = (
        synthetic_hook(a, b, seed=seed, name="solar_fc"),
        synthetic_hook(a, b, seed=seed + 7, name="demand_b", noise=0.1),
    )
    return prices, hooks


def synthetic_run(out: Path = SYN_RESULT, seed: int = 0, log=print) -> dict:
    """Las dos etapas de punta a punta sobre datos sintéticos (sin la frase)."""
    periods = synthetic_periods()
    st = synthetic_settings()
    prices, hooks = synthetic_world(periods, seed)
    log(f"[1/3] validación que decide {periods.decide[0]} → {periods.decide[1]} (sintético)")
    frozen = prepare(prices, hooks, periods, st)
    log(f"      S4 = {frozen['s4']}, k = {frozen['k_s3']}, λ = {frozen['lambda']:.3g}, "
        f"bloque {frozen['main_block']}, muestras {frozen['samples']}")
    t0 = periods.test[0]
    ex = [_shift(d, 8) for d in EXCLUSIONS_D12] + [t0 + timedelta(days=200)]
    with tempfile.TemporaryDirectory() as tmp:
        tmpd = Path(tmp)
        fz = tmpd / "congelado.json"
        fz.write_text(json.dumps(_jsonable(frozen), ensure_ascii=False), encoding="utf-8")
        ficha = tmpd / "ficha.md"
        lines = annotation_lines(
            frozen, b_version="ingenuo semanal (sintético)",
            exclusions=", ".join(d.isoformat() for d in ex) + " (sintéticas)",
            lags="ruido inyectado (regla de 1 punto)", code_sha="sintético",
        )
        ficha.write_text("# ficha sintética\n\n" + ANNOTATIONS_HEADER + "\n" + "\n".join(lines)
                         + "\n\n---\n", encoding="utf-8")
        cons = tmpd / "constancia.json"
        cons.write_text(json.dumps({
            "tests_green": True, "highs_yalps_ok": True, "highs_yalps_max_rel_diff": 0.0,
            "git_sha": None, "nota": "sintética: no verifica nada",
        }), encoding="utf-8")
        log(f"[2/3] apertura sintética {periods.test[0]} → {periods.replica[1]}")
        res = open_and_run(
            prices, hooks, ficha=ficha, frozen_path=fz, constancia=cons, out=out,
            periods=periods, settings=st, synthetic=True,
        )
    res["prepare"] = frozen
    out.write_text(json.dumps(_jsonable(res), ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"[3/3] nivel: {res['level']}; motivos: {res['reasons']}")
    log(f"      {res['wording']}")
    log(f"      escrito en {out}")
    return res


# ================================================================ CLI


def _load_prices(path: str, column: str | None) -> pd.Series:
    df = pd.read_parquet(path)
    if "ts_local_inicio" in df.columns:
        df = df.set_index("ts_local_inicio")
    s = df[column] if column else df.iloc[:, 0]
    if getattr(s.index, "tz", None) is None:
        raise ValueError("los precios deben venir con índice tz-aware (America/Santiago)")
    return s.astype(float).sort_index()


def _load_hooks(specs: Sequence[str]) -> tuple[ExogenousForecast, ...]:
    out = []
    for sp in specs:
        name, _, path = sp.partition("=")
        out.append(ExogenousForecast(name=name, frame=pd.read_parquet(path)))
    return tuple(out)


def main(argv: Sequence[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("stage", nargs="?", choices=("prepare", "run"))
    ap.add_argument("--synthetic", action="store_true", help="ensayo sintético de punta a punta")
    ap.add_argument("--prices", help="parquet de precios horarios (real)")
    ap.add_argument("--column", help="columna de la barra (Crucero 220)")
    ap.add_argument("--hook", action="append", default=[], help="NOMBRE=parquet de un gancho")
    ap.add_argument("--run-tests", action="store_true", help="corre los tests antes de abrir")
    ap.add_argument("--lags", choices=("online", "noise"), default="online")
    ap.add_argument("--noise-sd", type=float, default=None)
    ap.add_argument("--online-prices", help="parquet del CMg en línea de la barra (lags=online)")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if args.synthetic:
        synthetic_run()
        return
    if args.stage is None or not args.prices:
        ap.print_help()
        return
    if args.stage == "run":
        require_phrase()  # antes de cargar nada
    online = _load_prices(args.online_prices, args.column) if args.online_prices else None
    st = Settings(lags=args.lags, noise_sd=args.noise_sd, online_prices=online)
    prices, hooks = _load_prices(args.prices, args.column), _load_hooks(args.hook)
    if args.stage == "prepare":
        frozen = prepare(prices, hooks, REAL_PERIODS, st)
        FROZEN.parent.mkdir(parents=True, exist_ok=True)
        FROZEN.write_text(json.dumps(_jsonable(frozen), ensure_ascii=False, indent=2),
                          encoding="utf-8")
        print(f"escrito {FROZEN}; completar en la ficha:")
        print("\n".join(annotation_lines(
            frozen, b_version="<SHA o ingenuo semanal>", exclusions="<fechas y fuente>",
            lags="<en línea | ruido inyectado / sin ruido>",
            code_sha=str(frozen["code"]["git_sha"]),
        )))
        return
    res = open_and_run(prices, hooks, settings=st, run_tests=args.run_tests)
    print(f"nivel: {res['level']}; {res['wording']}")


if __name__ == "__main__":
    main()
