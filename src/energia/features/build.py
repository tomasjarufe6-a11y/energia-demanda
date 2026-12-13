"""Matriz de variables horaria por día objetivo, con `disponible_desde` por celda.

`build_features(target_days, sources, as_of)` devuelve una fila por hora local de cada día
objetivo D (23, 24 o 25) y, para cada columna, el `disponible_desde` máximo de los datos que
usó esa celda (`FeatureMatrix.avail`). La compuerta se comprueba celda a celda
(`FeatureMatrix.assert_gate`): ninguna celda puede usar información posterior a su corte.

Corte de cada fila:
- `as_of=None`: la compuerta de su propio día, `gate(D)` (modo pronóstico).
- `as_of=t` (escalar): el mismo instante para todas las filas (modo historia/entrenamiento: las
  filas de días pasados se construyen con lo que se sabía en `t`; los rezagos siguen siendo
  relativos a cada día, así que imitan lo que se sabía en la compuerta de ese día).

Variables:
- Demanda (D10: el día d se conoce a las 08:00 de d+1): misma hora local de D−2, D−7 y D−14;
  promedio de la misma hora en las últimas 4 semanas del mismo tipo de día
  (`y_same_type_4w`: D−7, D−14, D−21 y D−28 que tengan el tipo de día de D; si ninguno lo
  tiene, los 4 días más recientes del mismo tipo en el último año hasta D−2); nivel medio de
  los 7 y 28 días que terminan en D−2.
- Clima: solo la corrida Single Runs asignada (00z de D−1), agregada por macrozona con
  `peso_poblacion` de `clima_puntos.csv`: temperatura, aparente, punto de rocío, radiación,
  nubosidad y viento; grados-hora de calefacción y enfriamiento; máxima y mínima del día;
  temperatura nacional con rezagos de 1–3 h y media de las 24 h previas (recencia, de la
  misma corrida); temperatura de un punto (`temp_pt`, Quinta Normal). ERA5 (observado) solo
  entra en filas de historia y solo si se pide (`allow_observed_weather=True`).
- Calendario: `calendar_features(days, as_of)`.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from functools import lru_cache

import numpy as np
import pandas as pd

from energia.data.sources import Sources
from energia.data.target import publication_time
from energia.data.weather import WEATHER_VARS
from energia.features.calendar import COLUMN_AVAILABILITY, calendar_features, day_type
from energia.timeutil import TZ_LOCAL, gate, local_day_hours_utc

LAG_DAYS: tuple[int, ...] = (2, 7, 14)
LEVEL_WINDOWS: tuple[int, ...] = (7, 28)
SAME_TYPE_WEEKS = 4
SAME_TYPE_FALLBACK_DAYS = 366
HEAT_BASE_C = 18.0  # provisorio: se ajusta en el tramo de ajuste
COOL_BASE_C = 22.0
REF_POINT = "quinta_normal"
DEFAULT_ZONES = ("norte", "centro", "sur")
RECENCY_LAGS_H = (1, 2, 3)
ALWAYS = pd.Timestamp("1970-01-01", tz="UTC")
KEY_COLUMNS = ("ts_utc", "date_local")
PEAK_COLUMNS = tuple(c for c, v in COLUMN_AVAILABILITY.items() if v.startswith("horas_punta"))
_HISTORY_DAYS = SAME_TYPE_FALLBACK_DAYS + 2 + 7 * SAME_TYPE_WEEKS


class GateViolation(AssertionError):
    """Alguna celda usa información con `disponible_desde` posterior a su corte."""


@dataclass
class FeatureMatrix:
    """Variables (`X`), disponibilidad por celda (`avail`), corte por fila y trazas de clima."""

    X: pd.DataFrame
    avail: pd.DataFrame
    cutoff: pd.Series
    meta: pd.DataFrame

    @property
    def feature_names(self) -> list[str]:
        return [c for c in self.X.columns if c not in KEY_COLUMNS]

    def violations(self) -> pd.Series:
        """Filas que violan la compuerta, por columna."""
        bad = self.avail.gt(self.cutoff, axis=0)
        return bad.sum()[bad.sum() > 0]

    def assert_gate(self) -> None:
        if self.avail.isna().any().any():
            cols = self.avail.columns[self.avail.isna().any()].tolist()
            raise GateViolation(f"columnas sin disponible_desde: {cols}")
        v = self.violations()
        if len(v):
            raise GateViolation(f"compuerta violada en {dict(v)}")


# --------------------------------------------------------------------------- utilidades
@lru_cache(maxsize=8192)
def _day_len(d: date) -> int:
    return len(local_day_hours_utc(d))


@lru_cache(maxsize=8192)
def _day_type(d: date) -> str:
    return day_type(d)


@lru_cache(maxsize=8192)
def _pub_ns(d: date) -> int:
    return publication_time(d).value


def _as_days(days: Iterable) -> list[date]:
    out = []
    for d in days:
        out.append(d.date() if isinstance(d, pd.Timestamp) else d)
    return sorted(set(out))


def _ns(ts: pd.Series | pd.DatetimeIndex) -> np.ndarray:
    return pd.DatetimeIndex(ts).tz_convert("UTC").as_unit("ns").asi8


def _to_ts(a: np.ndarray) -> pd.DatetimeIndex:
    return pd.DatetimeIndex(pd.to_datetime(a, unit="ns", utc=True))


# --------------------------------------------------------------------------- demanda
def _target_tables(target: pd.DataFrame, d0: date, n: int) -> tuple[np.ndarray, np.ndarray]:
    """Y[día, hora local] y A[día, hora local] (disponible_desde en ns) desde `d0`."""
    Y = np.full((n, 24), np.nan)
    A = np.array([[_pub_ns(d0 + timedelta(days=i))] * 24 for i in range(n)], dtype="int64")
    if len(target):
        local = target["ts_utc"].dt.tz_convert(TZ_LOCAL)
        off = (pd.to_datetime(local.dt.date) - pd.Timestamp(d0)).dt.days.to_numpy()
        keep = (off >= 0) & (off < n)
        g = pd.DataFrame({"off": off[keep], "h": local.dt.hour.to_numpy()[keep],
                          "y": target["y"].to_numpy()[keep],
                          "a": _ns(target["disponible_desde"])[keep]})
        g = g.groupby(["off", "h"]).agg(y=("y", "mean"), a=("a", "max")).reset_index()
        Y[g["off"], g["h"]] = g["y"]
        A[g["off"], g["h"]] = g["a"]
    # días de 23 h: la hora local inexistente toma el valor de la hora vecina
    for i in range(n):
        d = d0 + timedelta(days=i)
        if _day_len(d) == 23:
            row = pd.Series(Y[i])
            missing = row.isna()
            if 0 < missing.sum() <= 1:
                filled = row.ffill().bfill()
                src = filled.index[missing]
                Y[i] = filled.to_numpy()
                for h in src:
                    j = h - 1 if h > 0 else h + 1
                    A[i, h] = A[i, j]
    return Y, A


def _same_type_days(d: date) -> list[int]:
    """Desfases (en días) de los días usados en `y_same_type_4w` para el día `d`."""
    t = _day_type(d)
    lags = [7 * j for j in range(1, SAME_TYPE_WEEKS + 1) if _day_type(d - timedelta(7 * j)) == t]
    if lags:
        return lags
    out = []
    for k in range(2, SAME_TYPE_FALLBACK_DAYS + 1):
        if _day_type(d - timedelta(days=k)) == t:
            out.append(k)
            if len(out) == SAME_TYPE_WEEKS:
                break
    return out


def _target_features(rows: pd.DataFrame, target: pd.DataFrame, lag_days: Sequence[int]
                     ) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
    days = rows["date_local"]
    dmin, dmax = min(days), max(days)
    d0 = dmin - timedelta(days=max(_HISTORY_DAYS, max(lag_days) + 1,
                                   max(LEVEL_WINDOWS) + 2))
    n = (dmax - d0).days + 1
    Y, A = _target_tables(target, d0, n)
    ri = np.array([(d - d0).days for d in days])
    hh = rows["hour_local"].to_numpy()
    vals: dict[str, np.ndarray] = {}
    avs: dict[str, np.ndarray] = {}
    for k in lag_days:
        vals[f"y_lag{k}d"] = Y[ri - k, hh]
        avs[f"y_lag{k}d"] = A[ri - k, hh]
    # mismo tipo de día, últimas 4 semanas
    st_v = np.full(len(rows), np.nan)
    st_a = np.full(len(rows), ALWAYS.value, dtype="int64")
    for d in sorted(set(days)):
        mask = (days == d).to_numpy()
        offs = _same_type_days(d)
        if not offs:
            continue
        idx = np.array([(d - d0).days - k for k in offs])
        sub_y = Y[idx][:, hh[mask]]
        with np.errstate(all="ignore"):
            cnt = np.sum(~np.isnan(sub_y), axis=0)
            st_v[mask] = np.where(cnt > 0, np.nansum(sub_y, axis=0) / np.maximum(cnt, 1), np.nan)
        st_a[mask] = A[idx][:, hh[mask]].max(axis=0)
    vals["y_same_type_4w"] = st_v
    avs["y_same_type_4w"] = st_a
    # nivel medio de w días hasta D−2
    with np.errstate(all="ignore"):
        cnt_d = np.sum(~np.isnan(Y), axis=1)
        mean_d = np.where(cnt_d > 0, np.nansum(Y, axis=1) / np.maximum(cnt_d, 1), np.nan)
    amax_d = A.max(axis=1)
    for w in LEVEL_WINDOWS:
        lv = np.full(len(rows), np.nan)
        la = np.full(len(rows), ALWAYS.value, dtype="int64")
        for d in sorted(set(days)):
            mask = (days == d).to_numpy()
            i = (d - d0).days
            sl = slice(i - w - 1, i - 1)  # días D−w−1 … D−2
            m = mean_d[sl]
            lv[mask] = np.nanmean(m) if np.any(~np.isnan(m)) else np.nan
            la[mask] = amax_d[sl].max()
        vals[f"y_level{w}d"] = lv
        avs[f"y_level{w}d"] = la
    return vals, avs


# --------------------------------------------------------------------------- clima
def _zones(points: pd.DataFrame) -> list[str]:
    return sorted(points["macrozona"].str.lower().unique())


def _aggregate_weather(w: pd.DataFrame, points: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """Promedios ponderados por macrozona y nacional + punto de referencia, por `keys`."""
    pts = points[["punto", "macrozona", "peso_poblacion"]].copy()
    pts["zona"] = pts["macrozona"].str.lower()
    m = w.merge(pts[["punto", "zona", "peso_poblacion"]], on="punto", how="inner")
    shorts = [s for v, s in WEATHER_VARS.items() if v in m.columns]
    num = []
    for v, s in WEATHER_VARS.items():
        if v not in m.columns:
            continue
        val = pd.to_numeric(m[v], errors="coerce")
        wt = m["peso_poblacion"].where(val.notna(), 0.0)
        m[f"_n_{s}"] = val.fillna(0.0) * wt
        m[f"_d_{s}"] = wt
        num += [f"_n_{s}", f"_d_{s}"]
    out = m.groupby(keys)["disponible_desde"].max().to_frame("w_avail")
    zone = m.groupby([*keys, "zona"])[num].sum()
    nat = m.groupby(keys)[num].sum()
    for s in shorts:
        z = (zone[f"_n_{s}"] / zone[f"_d_{s}"].replace(0, np.nan)).unstack("zona")
        for zn in z.columns:
            out[f"{s}_{zn}"] = z[zn]
        out[f"{s}_nat"] = nat[f"_n_{s}"] / nat[f"_d_{s}"].replace(0, np.nan)
    ref = m[m["punto"] == REF_POINT].groupby(keys)
    if "temperature_2m" in m.columns and len(m[m["punto"] == REF_POINT]):
        out["temp_pt"] = ref["temperature_2m"].mean()
    else:
        out["temp_pt"] = np.nan
    return out.reset_index()


def _recency(df: pd.DataFrame, group: str | None) -> pd.DataFrame:
    df = df.sort_values([*([group] if group else []), "ts_utc"]).reset_index(drop=True)
    t = df["temp_nat"]
    g = t.groupby(df[group]) if group else t
    for k in RECENCY_LAGS_H:
        df[f"temp_nat_lag{k}h"] = g.shift(k)
    prev = g.shift(1)
    roll = prev.groupby(df[group]) if group else prev
    df["temp_nat_ma24h"] = roll.rolling(24, min_periods=24).mean().reset_index(
        level=0, drop=True) if group else roll.rolling(24, min_periods=24).mean()
    return df


def _assigned_runs(sr: pd.DataFrame, points: pd.DataFrame) -> pd.DataFrame:
    """Clima agregado de la corrida asignada a cada hora (00z del día local anterior)."""
    agg = _aggregate_weather(sr, points, ["run_utc", "ts_utc"])
    agg = _recency(agg, "run_utc")
    ld = agg["ts_utc"].dt.tz_convert(TZ_LOCAL).dt.date
    expected = pd.to_datetime(ld - timedelta(days=1)).dt.tz_localize("UTC").dt.as_unit("ns")
    agg = agg[agg["run_utc"] == expected]
    return agg.drop_duplicates("ts_utc").set_index("ts_utc")


def _observed(obs: pd.DataFrame, points: pd.DataFrame) -> pd.DataFrame:
    agg = _aggregate_weather(obs, points, ["ts_utc"]).set_index("ts_utc").sort_index()
    if len(agg):
        full = pd.date_range(agg.index.min(), agg.index.max(), freq="h")
        agg = agg.reindex(full)
        agg.index.name = "ts_utc"
    agg = _recency(agg.reset_index(), None).set_index("ts_utc")
    return agg.dropna(subset=["w_avail"])


def _weather_columns(zones: Sequence[str]) -> list[str]:
    cols = []
    for s in WEATHER_VARS.values():
        cols += [f"{s}_{z}" for z in zones] + [f"{s}_nat"]
    cols += ["temp_pt", *[f"temp_nat_lag{k}h" for k in RECENCY_LAGS_H], "temp_nat_ma24h"]
    return cols


def _weather_features(rows: pd.DataFrame, sources: Sources, points: pd.DataFrame,
                      allow_observed: bool) -> tuple[pd.DataFrame, np.ndarray, pd.DataFrame]:
    zones = _zones(points)
    base_cols = _weather_columns(zones)
    ts = pd.DatetimeIndex(rows["ts_utc"])
    out = pd.DataFrame(np.nan, index=range(len(rows)), columns=base_cols)
    av = np.full(len(rows), ALWAYS.value, dtype="int64")
    run = pd.Series(pd.NaT, index=range(len(rows)), dtype="datetime64[ns, UTC]")
    src = np.array(["none"] * len(rows), dtype=object)
    days = sorted(set(rows["date_local"]))
    runs = pd.DatetimeIndex([pd.Timestamp(d - timedelta(days=1)) for d in days]
                            ).tz_localize("UTC").as_unit("ns")
    w = sources.weather
    if w is not None and len(w):
        w = w[w["run_utc"].isin(runs)]
    if w is not None and len(w):
        sr = _assigned_runs(w, points)
        hit = ts.isin(sr.index)
        if hit.any():
            sel = sr.loc[ts[hit]]
            for c in base_cols:
                if c in sel.columns:
                    out.loc[hit, c] = sel[c].to_numpy()
            av[hit] = _ns(sel["w_avail"])
            run[hit] = sel["run_utc"].to_numpy()
            src[hit] = "singlerun"
    if allow_observed and sources.weather_train is not None and len(sources.weather_train):
        need = src == "none"
        wt = sources.weather_train
        lo = ts.min() - pd.Timedelta(max(RECENCY_LAGS_H) + 25, unit="h")
        obs = _observed(wt[(wt["ts_utc"] >= lo) & (wt["ts_utc"] <= ts.max())], points)
        hit = need & ts.isin(obs.index)
        if hit.any():
            sel = obs.loc[ts[hit]]
            for c in base_cols:
                if c in sel.columns:
                    out.loc[hit, c] = sel[c].to_numpy()
            av[hit] = _ns(sel["w_avail"])
            src[hit] = "era5"
    # grados-hora y extremos del día por zona
    dl = rows["date_local"].to_numpy()
    av_day = pd.Series(av).groupby(dl).transform("max").to_numpy()
    extra = {}
    for z in [*zones, "nat"]:
        t = out[f"temp_{z}"]
        extra[f"hdh_{z}"] = (HEAT_BASE_C - t).clip(lower=0)
        extra[f"cdh_{z}"] = (t - COOL_BASE_C).clip(lower=0)
        grp = t.groupby(dl)
        extra[f"tmax_{z}"] = grp.transform("max")
        extra[f"tmin_{z}"] = grp.transform("min")
    out = pd.concat([out, pd.DataFrame(extra)], axis=1)
    avail = pd.DataFrame({c: av for c in out.columns})
    for c in out.columns:
        if c.startswith(("tmax_", "tmin_")):
            avail[c] = av_day
    meta = pd.DataFrame({"weather_run_utc": run, "weather_source": src})
    return out, avail.to_numpy(), meta


# --------------------------------------------------------------------------- principal
def build_features(target_days: Iterable[date], sources: Sources,
                   as_of: pd.Timestamp | None = None, *,
                   lag_days: Sequence[int] = LAG_DAYS,
                   allow_observed_weather: bool = False,
                   strict: bool = True) -> FeatureMatrix:
    """Matriz horaria para cada día de `target_days` (ver el docstring del módulo)."""
    days = _as_days(target_days)
    if not days:
        raise ValueError("sin días objetivo")
    gates = {d: gate(d) for d in days}
    global_cut = pd.Timestamp(as_of) if as_of is not None else max(gates.values())
    src = sources.cut(global_cut)
    points = sources.points
    if points is None:
        from energia.ingest.openmeteo import load_points

        points = load_points()

    cal = calendar_features(days, as_of=as_of).reset_index(drop=True)
    cal["ts_utc"] = pd.DatetimeIndex(cal["ts_utc"]).as_unit("ns")
    if as_of is None:
        cutoff = cal["date_local"].map(gates)
    else:
        cutoff = pd.Series([global_cut] * len(cal))
    cutoff = pd.Series(pd.DatetimeIndex(cutoff).as_unit("ns"), name="cutoff")
    cut_ns = _ns(cutoff)

    t_vals, t_avs = _target_features(cal, src.target, lag_days)
    w_vals, w_avs, meta = _weather_features(cal, src, points, allow_observed_weather)

    cal_cols = [c for c in cal.columns if c not in KEY_COLUMNS]
    avail_ns: dict[str, np.ndarray] = {}
    for c in cal_cols:
        avail_ns[c] = cut_ns if c in PEAK_COLUMNS else np.full(len(cal), ALWAYS.value)
    avail_ns.update(t_avs)
    for j, c in enumerate(w_vals.columns):
        avail_ns[c] = w_avs[:, j]

    X = pd.concat([cal, pd.DataFrame(t_vals), w_vals], axis=1)
    avail = pd.DataFrame({c: _to_ts(np.asarray(v, dtype="int64")) for c, v in avail_ns.items()})
    avail = avail[[c for c in X.columns if c not in KEY_COLUMNS]]
    fm = FeatureMatrix(X=X, avail=avail, cutoff=cutoff, meta=meta)
    if strict:
        fm.assert_gate()
    return fm
