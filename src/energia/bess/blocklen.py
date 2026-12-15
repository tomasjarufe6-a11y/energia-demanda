"""Bloque óptimo del bootstrap circular (Politis y White 2004; corrección de Patton, Politis y
White 2009) y regla del bloque principal de la ficha C01 (adenda).

Estimador (para el bootstrap **circular** de bloques, CB):

    b̂_CB = (2·Ĝ² / D̂_CB)^(1/3) · n^(1/3),   D̂_CB = (4/3)·ĝ(0)²

con Ĝ = Σ_{|k|≤M} λ(k/M)·|k|·R̂(k) y ĝ(0) = Σ_{|k|≤M} λ(k/M)·R̂(k), R̂ la autocovarianza
muestral (dividida por n), λ el núcleo trapezoidal "flat-top" (1 si |t| ≤ 1/2, 2·(1 − |t|) si
1/2 < |t| ≤ 1, 0 si no) y M = 2·m̂, con m̂ el menor rezago tal que las K_n autocorrelaciones
siguientes son no significativas: |ρ̂(m̂ + k)| < c·√(log10(n)/n), k = 1..K_n. Constantes de
Patton et al. (2009): c = 2, K_n = max(5, ⌈√log10(n)⌉), M ≤ m_max = ⌈√n⌉ + K_n, y b̂ ≤
b_max = ⌈min(3·√n, n/3)⌉. La corrección de 2009 es la constante de D̂_CB (4/3 y no la de
2004).

Regla de la adenda: se calcula b̂ sobre la serie diaria M_a − M_b de cada uno de los tres
contrastes (S3 − S1b, S4 − S3, S5 − S4g) en la validación que decide; el bloque principal es
el máximo, subido al múltiplo de 7 siguiente (mínimo 7, tope 28). Los otros dos de {7, 14, 28}
quedan de robustez.
"""

from __future__ import annotations

import math
from collections.abc import Iterable

import numpy as np

C_THRESHOLD = 2.0
BLOCK_STEP = 7
BLOCK_CAP = 28
CANDIDATE_BLOCKS = (7, 14, 28)


def _flat_top(t: np.ndarray) -> np.ndarray:
    a = np.abs(t)
    return np.where(a <= 0.5, 1.0, np.where(a <= 1.0, 2.0 * (1.0 - a), 0.0))


def politis_white(x: Iterable[float]) -> float:
    """b̂ óptimo (en días) del bootstrap circular de bloques para la serie `x`."""
    x = np.asarray(list(x) if not isinstance(x, np.ndarray) else x, dtype=float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 10:
        raise ValueError("Politis-White necesita al menos 10 observaciones")
    e = x - x.mean()
    kn = max(5, math.ceil(math.sqrt(math.log10(n))))
    m_max = math.ceil(math.sqrt(n)) + kn
    b_max = math.ceil(min(3.0 * math.sqrt(n), n / 3.0))
    lags = min(m_max + kn, n - 1)
    acv = np.array([e[k:] @ e[: n - k] / n for k in range(lags + 1)])
    if acv[0] <= 0:
        return 1.0  # serie constante: sin dependencia
    rho = acv / acv[0]
    cv = C_THRESHOLD * math.sqrt(math.log10(n) / n)
    m_hat = None
    for m in range(0, lags - kn + 1):
        if np.all(np.abs(rho[m + 1 : m + kn + 1]) < cv):
            m_hat = m
            break
    M = m_max if m_hat is None else min(2 * max(m_hat, 1), m_max)
    M = min(M, lags)
    k = np.arange(1, M + 1)
    lam = _flat_top(k / M)
    G = 2.0 * np.sum(lam * k * acv[1 : M + 1])
    g0 = acv[0] + 2.0 * np.sum(lam * acv[1 : M + 1])
    D_cb = (4.0 / 3.0) * g0**2
    if D_cb <= 0:
        return 1.0
    b = (2.0 * G**2 / D_cb) ** (1.0 / 3.0) * n ** (1.0 / 3.0)
    return float(min(max(b, 1.0), b_max))


def main_block(bs: Iterable[float], step: int = BLOCK_STEP, cap: int = BLOCK_CAP) -> int:
    """Bloque principal: máx(b̂) subido al múltiplo de `step` siguiente (mínimo `step`, tope
    `cap`). Un b̂ ≤ 7 deja el bloque en 7."""
    vals = [float(b) for b in bs]
    if not vals or not all(np.isfinite(vals)):
        raise ValueError("se necesitan b̂ finitos")
    b = max(vals)
    return int(min(cap, max(step, step * math.ceil(b / step - 1e-12))))


def block_scheme(main: int, candidates: tuple[int, ...] = CANDIDATE_BLOCKS) -> tuple[int, ...]:
    """(principal, robustez...): el principal primero y los otros de {7, 14, 28} después.

    La adenda no fija la robustez si el principal es 21 (múltiplo de 7 que no está en
    {7, 14, 28}); elección conservadora declarada: los tres de {7, 14, 28} quedan de robustez.
    """
    if main % BLOCK_STEP or not BLOCK_STEP <= main <= BLOCK_CAP:
        raise ValueError(f"bloque principal inválido: {main}")
    return (main, *[b for b in candidates if b != main])


def contrast_blocks(diffs: dict[str, Iterable[float]]) -> dict[str, object]:
    """b̂ por contraste, bloque principal y esquema completo (para las anotaciones previas)."""
    bs = {k: politis_white(v) for k, v in diffs.items()}
    main = main_block(bs.values())
    return {"b_hat": bs, "main_block": main, "blocks": block_scheme(main)}
