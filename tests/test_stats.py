import time
from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest
from statsmodels.stats.multitest import multipletests

from energia.evaluation import stats as S


def ar1(rng, n, phi, sd, size=None):
    shape = (n,) if size is None else (size, n)
    eps = rng.normal(0.0, sd * np.sqrt(1 - phi**2), shape)
    x = np.empty(shape)
    x[..., 0] = rng.normal(0.0, sd, shape[:-1])
    for t in range(1, n):
        x[..., t] = phi * x[..., t - 1] + eps[..., t]
    return x


def daily_table(abs_m, abs_r, start=date(2024, 1, 1), n_hours=24, mape_m=None, mape_r=None):
    n = len(abs_m)
    idx = [start + timedelta(days=i) for i in range(n)]
    nh = np.full(n, n_hours, dtype=float)
    am, ar = np.asarray(abs_m, float), np.asarray(abs_r, float)
    return pd.DataFrame(
        {
            "n_hours": nh, "abs_m": am, "abs_r": ar, "mae_m": am / nh, "mae_r": ar / nh,
            "mape_m": am / nh / 100 if mape_m is None else mape_m,
            "mape_r": ar / nh / 100 if mape_r is None else mape_r,
        },
        index=idx,
    )  # fmt: skip


# --------------------------------------------------------------------------- bootstrap


@pytest.mark.parametrize("n,block", [(10, 3), (10, 5), (11, 11), (7, 1)])
def test_remuestreo_coincide_con_construccion_explicita(n, block):
    rng = np.random.default_rng(1)
    x = rng.normal(size=(n, 2))
    B, seed = 50, 123
    got = S.circular_block_resample_sums(x, block, B, seed)
    k = -(-n // block)
    starts = np.random.default_rng(seed).integers(0, n, size=(B, k), dtype=np.int64)
    for b in range(B):
        idx = np.concatenate([(s + np.arange(block)) % n for s in starts[b]])[:n]
        assert got[b] == pytest.approx(x[idx].sum(axis=0))


def test_bloque_igual_a_n_es_rotacion():
    x = np.arange(12.0)
    sums = S.circular_block_resample_sums(x, 12, B=20, seed=0)
    assert np.allclose(sums, x.sum())


def test_bloque_invalido():
    with pytest.raises(ValueError):
        S.circular_block_resample_sums(np.ones(5), 6, B=2)


def test_bootstrap_pareado_puntual_coherente_y_determinista():
    rng = np.random.default_rng(0)
    r = 100 + np.abs(rng.normal(0, 30, 200))
    m = 0.9 * r + rng.normal(0, 5, 200)
    nh = rng.choice([23, 24, 25], 200)
    out = S.paired_block_bootstrap(m, r, nh, block=7, B=2000, seed=3)
    assert out["ratio"].estimate == pytest.approx(m.sum() / r.sum())
    assert out["skill"].estimate == pytest.approx(1 - m.sum() / r.sum())
    assert out["delta_mae"].estimate == pytest.approx((m.sum() - r.sum()) / nh.sum())
    assert np.allclose(out["skill"].replicates, 1 - out["ratio"].replicates)
    assert out["skill"].lo == pytest.approx(1 - out["ratio"].hi)
    assert out["ratio"].lo < out["ratio"].estimate < out["ratio"].hi
    again = S.paired_block_bootstrap(m, r, nh, block=7, B=2000, seed=3)
    assert again["ratio"].hi == out["ratio"].hi
    # Δ MAE < 0 en cada réplica <=> cociente < 1 (mismas horas en numerador y denominador)
    assert np.array_equal(out["delta_mae"].replicates < 0, out["ratio"].replicates < 1)


def test_bootstrap_b10000_rapido():
    rng = np.random.default_rng(0)
    r = 100 + np.abs(rng.normal(0, 30, 365))
    m = r * 0.95
    t0 = time.perf_counter()
    for b in (7, 14, 28):
        S.paired_block_bootstrap(m, r, np.full(365, 24), block=b)
    assert time.perf_counter() - t0 < 5.0


def test_bootstrap_media():
    x = np.array([1.0, 0.0, 1.0, 1.0])
    ci = S.block_bootstrap_mean(x * 24, np.full(4, 24), block=2, B=500)
    assert ci.estimate == pytest.approx(0.75)
    assert 0 <= ci.lo <= ci.hi <= 1


def test_cobertura_ic_bootstrap_cerca_de_95():
    # ~2-3 s: no se marca slow (el marcador es para > 30 s). Con phi = 0.5 la cobertura cae a
    # ~92 % (bloque 7) y ~94 % (bloque 14): sesgo conocido del IC percentil con dependencia.
    rng = np.random.default_rng(2024)
    reps, n, hits = 1000, 365, 0
    for i in range(reps):
        r = 100 + ar1(rng, n, 0.3, 20)
        m = 0.9 * r + ar1(rng, n, 0.3, 10)  # E[m]/E[r] = 0.9
        ci = S.paired_block_bootstrap(m, r, block=7, B=1000, seed=i)["ratio"]
        hits += ci.lo <= 0.9 <= ci.hi
    assert 0.925 <= hits / reps <= 0.97  # observado: 0.946


# --------------------------------------------------------------------------- DM


def test_lrv_bartlett_a_mano():
    d = np.array([1.0, 2.0, 3.0, 4.0])
    assert S.bartlett_lrv(d, 0) == pytest.approx(1.25)
    assert S.bartlett_lrv(d, 1) == pytest.approx(1.25 + 2 * 0.5 * 0.3125)


def test_dm_a_mano():
    d = np.array([1.0, 2.0, 3.0, 4.0])
    r1 = S.diebold_mariano(d, lag=1, horizon=1)
    assert r1.se == pytest.approx(0.625)
    assert r1.stat == pytest.approx(4.0 * np.sqrt(3 / 4))
    r2 = S.diebold_mariano(d, lag=1, horizon=2)
    assert r2.stat == pytest.approx(4.0 * np.sqrt(1.5 / 4))
    from scipy.stats import t

    assert r1.p_two_sided == pytest.approx(2 * t.sf(r1.stat, 3))
    assert r1.p_greater == pytest.approx(t.sf(r1.stat, 3))
    assert r1.p_less + r1.p_greater == pytest.approx(1.0)


def test_dm_signo():
    rng = np.random.default_rng(0)
    d = -1 + rng.normal(size=365)
    r = S.diebold_mariano(d)
    assert r.stat < 0 and r.p_less < 1e-6 and r.p_two_sided < 1e-6


def test_dm_tamano_cerca_de_5_con_ar1():
    rng = np.random.default_rng(7)
    sims = ar1(rng, 365, 0.3, 1.0, size=500)  # diferencia nula, autocorrelada
    p = np.array([S.diebold_mariano(s).p_two_sided for s in sims])
    rate = np.mean(p < 0.05)
    # Observado 0.068 aquí; con 5000 réplicas 0.064 (leve exceso del HAC con L = 7).
    assert 0.025 <= rate <= 0.09
    # p-valores ≈ uniformes: cuartiles cerca de 0.25/0.5/0.75
    assert np.quantile(p, [0.25, 0.5, 0.75]) == pytest.approx([0.25, 0.5, 0.75], abs=0.07)


# --------------------------------------------------------------------------- Holm


def test_holm_ejemplo_de_libro():
    p = [0.01, 0.04, 0.03, 0.005]
    adj, rej = S.holm(p)
    # ordenados 0.005, 0.01, 0.03, 0.04 -> 0.02, 0.03, 0.06, max(0.06, 0.04)
    assert adj == pytest.approx([0.03, 0.06, 0.06, 0.02])
    assert rej.tolist() == [True, False, False, True]
    ref = multipletests(p, method="holm")
    assert adj == pytest.approx(ref[1])


def test_holm_tope_en_uno():
    adj, rej = S.holm([0.5, 0.9])
    assert adj.tolist() == [1.0, 1.0] and not rej.any()


# --------------------------------------------------------------------------- potencia


def test_potencia_a_mano():
    d = np.array([1.0, -1.0, 1.0, -1.0])
    p = S.power_analysis(d, n_target=16, lag=0, ref_loss=7.0)
    assert p.se_fit == pytest.approx(0.5)
    assert p.se_target == pytest.approx(0.25)
    assert p.mde == pytest.approx(0.7)
    assert p.mde_rel == pytest.approx(0.1)
    assert S.power_analysis(d, 4, se_fit=2.0).mde == pytest.approx(5.6)
    assert S.power(2.8 * 0.25, 0.25) == pytest.approx(0.80, abs=0.002)
    assert S.power(0.0, 1.0) == pytest.approx(0.05, abs=1e-4)


# --------------------------------------------------------------------------- criterios


def _sim(effect, n=365, seed=0, winter_worse=False):
    rng = np.random.default_rng(seed)
    r = 24 * (100 + np.abs(ar1(rng, n, 0.3, 40)))
    m = (1 - effect) * r * np.exp(ar1(rng, n, 0.3, 0.05))
    t = daily_table(m, r)
    if winter_worse:
        w = pd.to_datetime(t.index).month.isin([6, 7, 8])
        t.loc[w, "abs_m"] = t.loc[w, "abs_r"] * 1.05
        t["mae_m"] = t["abs_m"] / t["n_hours"]
        t["mape_m"] = t["mae_m"] / 100
    return t


def test_criterios_oro():
    res = S.evaluate_criteria(_sim(0.15), B=2000)
    assert res.plata1 and res.oro1 and res.oro2 and res.oro3 and res.oro4
    assert res.oro and not res.oro_reserva and res.oro10
    assert res.verdict == "Oro (mención Oro 10)"
    assert res.robustness == {"block_14": True, "block_28": True, "dm": True}
    assert set(res.boot) == {7, 14, 28}


def test_criterios_oro_sin_mencion():
    res = S.evaluate_criteria(_sim(0.07), B=2000)
    assert res.verdict == "Oro"
    assert res.boot[7]["skill"].estimate < 0.10


def test_criterios_iguales_y_peor():
    same = S.evaluate_criteria(_sim(0.0), B=2000)
    assert same.plata1 and not same.oro and same.verdict == "Plata 1"
    worse = S.evaluate_criteria(_sim(-0.15), B=2000)
    assert not worse.plata1 and worse.verdict == "Sin Plata 1"


def test_criterio_oro3_invierno():
    res = S.evaluate_criteria(_sim(0.15, winter_worse=True), B=2000)
    assert res.winter_delta_mae > 0 and not res.oro3 and not res.oro


def test_criterio_oro4_p90():
    t = _sim(0.15)
    t["mape_m"] = t["mape_r"] * 1.2
    res = S.evaluate_criteria(t, B=2000)
    assert not res.oro4 and not res.oro and res.p90_mape_m > res.p90_mape_r


def test_oro_con_reserva_si_dm_discrepa(monkeypatch):
    real = S.diebold_mariano

    def dm_no_signif(d, lag, horizon):
        r = real(d, lag=lag, horizon=horizon)
        return S.DMResult(r.mean, r.se, r.stat, 0.2, 0.1, 0.9, r.n, lag, horizon)

    monkeypatch.setattr(S, "diebold_mariano", dm_no_signif)
    res = S.evaluate_criteria(_sim(0.15), B=2000)
    assert res.oro and res.oro_reserva and res.robustness["dm"] is False
    assert res.verdict.startswith("Oro con reserva")


def test_caso_limite_marcado():
    t = _sim(0.0, seed=5)
    res0 = S.evaluate_criteria(t, B=2000, blocks=(7,))
    # Escalo el modelo para que el límite inferior del skill caiga justo en 0.
    lo = res0.boot[7]["skill"].lo
    t2 = t.copy()
    t2["abs_m"] = t["abs_m"] / (1 - lo)  # cociente_hi pasa a 1 exacto
    t2["mae_m"] = t2["abs_m"] / t2["n_hours"]
    res = S.evaluate_criteria(t2, B=2000, blocks=(7,))
    assert abs(res.boot[7]["skill"].lo) < 0.05 * res.boot[7]["skill"].se
    assert "oro1" in res.borderline


def test_criterios_faltan_columnas():
    with pytest.raises(KeyError):
        S.evaluate_criteria(pd.DataFrame({"abs_m": [1.0]}))
