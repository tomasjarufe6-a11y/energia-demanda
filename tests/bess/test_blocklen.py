"""Bloque óptimo de Politis-White (con la corrección de 2009) y regla del bloque principal."""

from __future__ import annotations

import numpy as np
import pytest

from energia.bess.blocklen import block_scheme, contrast_blocks, main_block, politis_white


def _ar1(phi: float, n: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    e = rng.normal(0, 1, n + 200)
    x = np.zeros_like(e)
    for t in range(1, len(e)):
        x[t] = phi * x[t - 1] + e[t]
    return x[200:]


def _theory_cb(phi: float, n: int) -> float:
    """b_CB teórico del AR(1): (1,5·(G/g0)²)^(1/3)·n^(1/3), G/g0 = 2φ/(1 − φ²)."""
    r = 2 * phi / (1 - phi**2)
    return (1.5 * r**2) ** (1 / 3) * n ** (1 / 3)


def test_larger_rho_gives_larger_block():
    for n in (292, 2000):
        b = {phi: np.median([politis_white(_ar1(phi, n, s)) for s in range(15)])
             for phi in (0.2, 0.5, 0.8)}
        assert b[0.2] < b[0.5] < b[0.8], (n, b)


def test_white_noise_gives_small_block():
    rng = np.random.default_rng(0)
    bs = [politis_white(rng.normal(0, 1, 292)) for _ in range(30)]
    assert np.median(bs) <= 3.0
    assert np.quantile(bs, 0.9) < 7.0  # el estimador es ruidoso: alguna réplica pasa de 7
    assert main_block(bs[:3]) == 7


def test_matches_ar1_theory_on_long_series():
    n = 5000
    est = np.median([politis_white(_ar1(0.5, n, s)) for s in range(10)])
    assert est == pytest.approx(_theory_cb(0.5, n), rel=0.35)


def test_cap_and_degenerate_inputs():
    x = _ar1(0.99, 100, 1)
    assert politis_white(x) <= np.ceil(min(3 * np.sqrt(100), 100 / 3))
    assert politis_white(np.ones(50)) == 1.0
    with pytest.raises(ValueError):
        politis_white([1.0, 2.0])


@pytest.mark.parametrize(
    ("bs", "main"),
    [([1.2, 3.0, 6.9], 7), ([7.0], 7), ([7.01, 2.0], 14), ([14.5, 1.0, 1.0], 21),
     ([20.9], 21), ([21.2], 28), ([90.0], 28)],
)
def test_main_block_rule(bs, main):
    assert main_block(bs) == main


def test_block_scheme_and_contrasts():
    assert block_scheme(7) == (7, 14, 28)
    assert block_scheme(14) == (14, 7, 28)
    assert block_scheme(28) == (28, 7, 14)
    assert block_scheme(21) == (21, 7, 14, 28)  # elección conservadora declarada
    with pytest.raises(ValueError):
        block_scheme(10)
    out = contrast_blocks({"S3-S1b": _ar1(0.1, 292, 0), "S4-S3": _ar1(0.7, 292, 1)})
    assert out["main_block"] == main_block(out["b_hat"].values())
    assert out["b_hat"]["S4-S3"] > out["b_hat"]["S3-S1b"]
