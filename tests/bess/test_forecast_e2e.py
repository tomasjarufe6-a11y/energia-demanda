"""De punta a punta en un año sintético: ajuste trimestral y pronóstico diario de LEAR,
LightGBM, S4g y S5, con tiempos de ajuste y de pronóstico por día (se imprimen con `pytest -s`).

Walk-forward como lo haría el backtest: el día 1 de cada trimestre se recalibra con
`until = gate(D)` y cada día se pronostica en su compuerta. Datos sintéticos."""

import time
from datetime import date, timedelta

import numpy as np
import pytest

from energia.bess.battery import REFERENCE
from energia.bess.contracts import day_index, gate
from energia.bess.forecast.dfl import BatchLP, DFLConfig, make_twins, regret
from energia.bess.forecast.features import daily_matrix, to_hourly
from energia.bess.forecast.gbm import LGBMForecaster
from energia.bess.forecast.lear import LEARForecaster
from energia.bess.forecast.synthetic import synthetic_cmg, synthetic_hook

START, END = date(2019, 1, 1), date(2020, 12, 31)
EVAL_START, EVAL_DAYS = date(2020, 1, 1), 366  # un año completo (con sus dos cambios de hora)


@pytest.mark.slow
def test_synthetic_year_end_to_end():
    hist = synthetic_cmg(START, END, seed=21)
    hook = synthetic_hook(START, END + timedelta(days=1), seed=21)  # cubre D+1 del último día
    dfl_cfg = DFLConfig(epochs=30, eval_every=5, stop_days=56, window_days=364)
    s4g, s5 = make_twins(1.0, dfl_cfg, hooks=(hook,))
    models = {
        "lear": LEARForecaster(windows=(56, 84, 364), hooks=(hook,)),
        "lgbm": LGBMForecaster(window_days=364, rounds=300, hooks=(hook,)),
        "S4g": s4g,
        "S5": s5,
    }
    dm = daily_matrix(hist)
    lp = BatchLP(REFERENCE)
    days = [EVAL_START + timedelta(days=i) for i in range(EVAL_DAYS)]
    Y = np.stack([dm.values[dm.index_of(d)] for d in days])
    naive = np.stack([dm.values[dm.index_of(d - timedelta(days=7))] for d in days])
    rows = []
    for name, m in models.items():
        fit_s, pred_s, P = [], [], []
        for d in days:
            if d.day == 1 and d.month in (1, 4, 7, 10):  # recalibración trimestral
                t0 = time.perf_counter()
                m.fit(hist, gate(d))
                fit_s.append(time.perf_counter() - t0)
            t0 = time.perf_counter()
            mat = m.predict_matrix(d, hist)
            s = to_hourly(d, mat)  # lo mismo que `predict`, sin pronosticar dos veces
            pred_s.append(time.perf_counter() - t0)
            assert s.index.equals(day_index(d, 2))
            assert np.isfinite(s.to_numpy()).all()
            P.append(mat[0])
        P = np.stack(P)
        rows.append(
            (name, np.mean(fit_s), np.mean(pred_s), np.abs(P - Y).mean(),
             regret(P, Y, lp).mean())
        )
    base = (np.abs(naive - Y).mean(), regret(naive, Y, lp).mean())
    print(f"\n{'modelo':6} {'ajuste s':>9} {'pron. s/día':>11} {'MAE':>7} {'regret USD/día':>15}")
    for name, f, p, mae, reg in rows:
        print(f"{name:6} {f:9.2f} {p:11.3f} {mae:7.2f} {reg:15.1f}")
    print(f"{'naive7':6} {'':9} {'':11} {base[0]:7.2f} {base[1]:15.1f}")
    for name, f, p, mae, _reg in rows:
        assert mae < base[0], name
        assert p < 2.0 and f < 120.0, name  # presupuesto holgado por día y por recalibración
