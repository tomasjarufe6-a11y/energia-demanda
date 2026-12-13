from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest
from scipy import stats as sps

from energia.evaluation import metrics as M
from energia.timeutil import local_day_hours_utc


def frame(days, y=1000.0, **forecasts) -> pd.DataFrame:
    """Marco horario de los días locales dados; los pronósticos son constantes o callables."""
    rows = []
    for d in days:
        for ts in local_day_hours_utc(d):
            rows.append({"ts_utc": ts, "day": d})
    df = pd.DataFrame(rows)
    df["y"] = y
    for name, v in forecasts.items():
        df[name] = v(df) if callable(v) else v
    return df


def month_days(year, month):
    d = date(year, month, 1)
    out = []
    while d.month == month:
        out.append(d)
        d += timedelta(days=1)
    return out


# --------------------------------------------------------------------------- MAPE


def test_ape_y_mape_hourly_a_mano():
    assert M.ape([100, 200], [90, 210]) == pytest.approx([10.0, 5.0])
    df = frame([date(2024, 6, 3)], f=900.0)
    assert (M.mape_hourly(df, "f") == 10.0).all()


def test_y_no_positivo_falla():
    df = frame([date(2024, 6, 3)], f=900.0)
    df.loc[3, "y"] = 0.0
    with pytest.raises(ValueError):
        M.mape_daily(df, "f")


def test_dias_de_23_y_25_horas():
    assert len(local_day_hours_utc(date(2026, 4, 4))) == 25  # sábado de abril
    assert len(local_day_hours_utc(date(2026, 9, 6))) == 23  # domingo de septiembre


def _ape_to_f(df, ape):
    return df["y"] * (1 - ape / 100.0)


def test_mape_oficial_mes_con_dia_de_25_horas():
    df = frame(month_days(2026, 4))
    ape = pd.Series(1.0, index=df.index)
    last_of_25h = df.index[df["day"] == date(2026, 4, 4)][-1]
    ape[last_of_25h] = 50.0
    df["f"] = _ape_to_f(df, ape)
    assert len(df) == 30 * 24 + 1
    # Regla oficial: primeras 24 h del día local -> la hora 25 se descarta.
    assert M.mape_month_official(df, "f").iloc[0] == pytest.approx(1.0)
    # Con todas las horas: media de los 721 APE (no media de diarios).
    todas = M.mape_month_official(df, "f", max_hours_per_day=None).iloc[0]
    assert todas == pytest.approx((720 * 1.0 + 50.0) / 721)
    media_diarios = M.mape_daily(df, "f").mean()
    assert media_diarios == pytest.approx((29 + (24 + 50) / 25) / 30)
    assert todas != pytest.approx(media_diarios)


def test_mape_oficial_mes_con_dia_de_23_horas_y_dos_meses():
    df = frame(month_days(2026, 9) + month_days(2026, 4))
    ape = pd.Series(1.0, index=df.index)
    ape[df["day"] == date(2026, 9, 6)] = 10.0
    df["f"] = _ape_to_f(df, ape)
    out = M.mape_month_official(df, "f")
    assert list(out.index) == [pd.Period("2026-04"), pd.Period("2026-09")]
    sep = out[pd.Period("2026-09")]
    assert sep == pytest.approx((23 * 10.0 + 696 * 1.0) / 719)  # media horaria
    assert sep != pytest.approx((10.0 + 29 * 1.0) / 30)  # no la media de los diarios
    assert out[pd.Period("2026-04")] == pytest.approx(1.0)


def test_mes_del_dia_local_no_del_utc():
    # 2024-06-30 local: sus horas de 20:00 a 23:00 caen el 1-jul en UTC; cuentan para junio.
    df = frame([date(2024, 6, 30)], f=990.0)
    out = M.mape_month_official(df, "f")
    assert list(out.index) == [pd.Period("2024-06")]


def test_day_se_deriva_si_falta():
    df = frame([date(2024, 6, 30), date(2024, 7, 1)], f=990.0).drop(columns="day")
    assert M.mape_daily(df, "f").index.tolist() == [date(2024, 6, 30), date(2024, 7, 1)]


def test_huella_mensual():
    days = month_days(2024, 12)
    df = frame(days)
    local_hour = pd.DatetimeIndex(df["ts_utc"]).tz_convert("America/Santiago").hour
    ape = pd.Series(local_hour + 1.0, index=df.index)  # hora h -> APE h + 1
    ape[df["day"] == date(2024, 12, 8)] += 5.0  # peor día
    ape[df["day"] == date(2024, 12, 21)] -= 0.5  # mejor día
    df["f"] = _ape_to_f(df, ape)
    fp = M.monthly_fingerprint(df, "f", "2024-12")
    assert len(fp.hourly) == 24
    assert fp.hourly[15] == pytest.approx(16.0 + (5.0 - 0.5) / 31)
    assert fp.worst_day == date(2024, 12, 8) and fp.worst_day_mape == pytest.approx(17.5)
    assert fp.best_day == date(2024, 12, 21) and fp.best_day_mape == pytest.approx(12.0)
    assert fp.mape == pytest.approx(ape.mean())
    assert fp.bias_report > 0  # f < y: subestima -> sesgo del reporte positivo
    assert len(fp.daily) == 31


# --------------------------------------------------------------------------- puntuales


def test_mae_rmse_bias():
    y, f = [100, 200, 300], [110, 190, 330]
    assert M.mae(y, f) == pytest.approx(50 / 3)
    assert M.rmse(y, f) == pytest.approx(np.sqrt((100 + 100 + 900) / 3))
    assert M.bias_report(y, f) == pytest.approx((-10 + 10 - 30) / 3)


def test_indices_norma_signo_opuesto():
    y, f = [100.0, 200.0], [110.0, 210.0]  # sobreestima
    n = M.norm_indices(y, f)
    assert n["dmax"] == 200.0
    assert n["bias_norm"] == pytest.approx(5.0)  # estimado − real, positivo
    assert M.bias_report(y, f) == pytest.approx(-10.0)  # real − pron, negativo
    assert n["mae_norm"] == pytest.approx(5.0) and n["rmse_norm"] == pytest.approx(5.0)
    n2 = M.norm_indices([100, 200], [110, 190], dmax=400)
    assert n2["bias_norm"] == pytest.approx(0.0)
    assert n2["mae_norm"] == pytest.approx(2.5) and n2["rmse_norm"] == pytest.approx(2.5)


def test_skill_cociente_de_sumas_y_coherencia():
    y = np.array([100.0, 100.0])
    fm = np.array([99.0, 90.0])  # |e| = 1, 10
    fr = np.array([98.0, 80.0])  # |e| = 2, 20
    assert M.skill(y, fm, fr) == pytest.approx(1 - 11 / 22)
    assert M.mae_ratio(y, fm, fr) == pytest.approx(M.mae(y, fm) / M.mae(y, fr))
    assert M.skill(y, fm, fr) + M.mae_ratio(y, fm, fr) == pytest.approx(1.0)
    fm2 = np.array([99.0, 95.0])  # |e| = 1, 5 -> cocientes 0.5 y 0.25: media 0.375
    assert M.mae_ratio(y, fm2, fr) == pytest.approx(6 / 22)  # no 0.375


def test_perdida_diaria_y_tabla_pareada():
    days = [date(2026, 4, 3), date(2026, 4, 4)]
    df = frame(days, m=990.0, r=980.0)
    df.loc[0, "r"] = np.nan  # una hora sin rival: fuera de la muestra pareada
    assert M.daily_loss(df, "m").tolist() == [10.0, 10.0]
    assert M.daily_loss(df, "m", "mape").tolist() == [1.0, 1.0]
    t = M.paired_daily_table(df, "m", "r")
    assert t["n_hours"].tolist() == [23, 25]
    assert t["abs_m"].tolist() == [230.0, 250.0]
    assert (t["delta"] == -10.0).all()
    assert t["mape_r"].tolist() == pytest.approx([2.0, 2.0])
    df.loc[1:4, "m"] = np.nan  # 1.er día queda con 19 horas válidas
    assert M.paired_daily_table(df, "m", "r").index.tolist() == [date(2026, 4, 4)]


def test_falta_columna():
    with pytest.raises(KeyError):
        M.mape_daily(frame([date(2024, 1, 2)]), "nope")


# --------------------------------------------------------------------------- peak


def test_error_de_peak_en_magnitud_y_hora():
    d = date(2026, 4, 4)  # 25 h: hay dos 23:00 locales
    df = frame([d])
    df["y"] = 1000.0 + np.arange(len(df))  # máximo en la última hora (segunda 23:00)
    df["f"] = 1000.0
    df.loc[20, "f"] = 1100.0  # máximo del pronóstico 4 h antes
    p = M.daily_peak_errors(df, "f").loc[d]
    assert p["y_peak"] == 1024.0 and p["f_peak"] == 1100.0
    assert p["peak_err"] == pytest.approx(-76.0)
    assert p["peak_ape"] == pytest.approx(76 / 1024 * 100)
    assert p["y_peak_hour"] == 23 and p["f_peak_hour"] == 20
    assert p["hour_err"] == pytest.approx(-4.0)  # en UTC: correcto con la hora repetida


def test_porcentaje_horas_sobre_5_y_win_rate():
    y = np.full(4, 100.0)
    assert M.share_hours_ape_above(y, [94, 95, 96, 106]) == pytest.approx(50.0)
    assert M.win_rate_hourly(y, [99, 98, 90, 100], [98, 98, 95, 101]) == pytest.approx(
        (1 + 0.5 + 0 + 1) / 4
    )


# --------------------------------------------------------------------------- probabilísticas


def test_pinball_a_mano():
    assert M.pinball([10, 10], [8, 12], 0.9) == pytest.approx([1.8, 0.2])
    s = M.pinball_by_quantile([10, 10], np.array([[8, 12], [12, 8]]), [0.1, 0.9])
    assert s[0.1] == pytest.approx((0.2 + 1.8) / 2) and s[0.9] == pytest.approx(1.0)


def test_crps_por_cuantiles_converge_al_normal():
    K = 999
    taus = (np.arange(K) + 0.5) / K
    q = sps.norm.ppf(taus)[None, :].repeat(3, axis=0)
    y = np.array([0.0, 0.5, -2.0])
    z = y
    exact = z * (2 * sps.norm.cdf(z) - 1) + 2 * sps.norm.pdf(z) - 1 / np.sqrt(np.pi)
    assert M.crps_quantiles(y, q, taus) == pytest.approx(exact, abs=2e-3)


def test_cuantiles_mal_formados():
    with pytest.raises(ValueError):
        M.crps_quantiles([1.0], np.ones((1, 3)), [0.5])


def test_intervalos():
    y = np.array([15.0, 5.0, 25.0, 10.0])
    lo, hi = np.full(4, 10.0), np.full(4, 20.0)
    assert M.interval_score(y, lo, hi, 0.1) == pytest.approx([10, 110, 110, 10])
    assert M.coverage(y, lo, hi) == pytest.approx(0.5)
    assert M.miss_rates(y, lo, hi) == {"below": 0.25, "above": 0.25}
    assert M.mean_width(lo, hi) == 10.0
    assert M.share_infinite([1, -np.inf, 1], [2, 2, np.inf]) == pytest.approx(2 / 3)
    cc = M.conditional_coverage(y, lo, hi, ["a", "a", "b", "b"])
    assert cc.loc["a", "coverage"] == 0.5 and cc.loc["b", "coverage"] == 0.5
    assert cc.loc["a", "below"] == 0.5 and cc.loc["b", "above"] == 0.5
    assert cc["n"].tolist() == [2, 2]
