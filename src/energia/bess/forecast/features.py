"""Tabla de variables del pronóstico de precios, con `disponible_desde` por celda (PLAN.md, C.5.1).

Una fila por (día de emisión D, adelanto k ∈ {0, 1}, hora de reloj h ∈ 0..23). El día objetivo
es T = D + k y todo se emite en la compuerta de D (08:00 de D−1, `contracts.gate`). Así, el
pronóstico de D+1 (horas 25–48 del plan) usa exactamente la información de la misma compuerta
(REVISION.md, I11).

Disponibilidad del CMg (C.5.1): el precio del día X se conoce completo a las 08:00 de X+1, es
decir en la compuerta de X+2 (margen 0, inclusive, igual que la demanda de D−2 en el Proyecto
B). En la compuerta de D se conoce hasta D−2 y nada de D−1. En backtest la serie es la versión
declarada (definitivo antes de 2025; en línea en la prueba y la réplica, I1): este módulo no
distingue versiones, recibe la que le pasen.

Columnas (todas con `disponible_desde` ≤ `gate(D)`; `FeatureTable.assert_gate` lo comprueba):
- rezagos por hora: `p_last` (D−2), `p_last2` (D−3) y `p_week` (T−7: D−7 si k = 0 y D−6 si
  k = 1); con `wide=True`, además los 24 valores de cada uno (`pl2_hXX`, `pl3_hXX`, `pw_hXX`),
  como en LEAR;
- semana anterior disponible (D−8..D−2): `wk_mean_h` (media de la hora h), `wk_mean`, `wk_std`,
  `wk_min_mean`, `wk_max_mean`; último día (D−2): `last_mean`, `last_min`, `last_max`,
  `last_spread`;
- calendario del día objetivo (conocido de antemano; se fecha en la compuerta como cota):
  `hour_num`, `hour_sin`, `hour_cos`, `month`, `doy_sin`, `doy_cos`, `dow`, `lead_num`,
  `is_holiday` y el tipo de día en una codificación one-hot (`dt_<tipo>`, 8 clases de
  `energia.features.calendar.DAY_TYPES`);
- **ganchos opcionales** (`ExogenousForecast`): demanda pronosticada de B y solar pronosticado
  de Single Runs, por hora objetivo, con su propio `disponible_desde` (hora de emisión). Se
  toma, por as-of join, la última emisión con `disponible_desde` ≤ `gate(D)`. Si un gancho no
  existe o no cubre todas las filas pedidas, **la tabla lo omite y lo registra** en `log`;
  nunca rellena con valores observados (B3: lo observado sería "clima perfecto" o demanda en
  muestra). Columnas: `<nombre>` (hora h) y `<nombre>_daymean` (media del día objetivo).

Horas y cambios de hora: los modelos trabajan con 24 horas de reloj por día. Los días de 25 h
promedian la hora repetida; en los de 23 h la hora que falta se rellena con la vecina del
**mismo día** (nunca con otro día). `to_hourly` devuelve el pronóstico al índice real
(`contracts.day_index`), con la hora repetida o sin la hora faltante.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

import numpy as np
import pandas as pd

from energia.bess.contracts import GATE_HOUR, TZ, day_index, gate
from energia.features.calendar import DAY_TYPES, day_type

log = logging.getLogger(__name__)

KEY_COLUMNS = ["issue_day", "lead", "target_day", "hour"]
HOURS = 24
LEADS = (0, 1)
WEEK = 7  # días de la "semana anterior disponible" (D−8..D−2)
FIRST_LAG = 2  # D−2: último día completo en la compuerta
MIN_HISTORY_DAYS = FIRST_LAG + WEEK  # la fila de D necesita D−8..D−2 (y T−7 ≥ D−7)

PRICE_LAG_COLUMNS = ["p_last", "p_last2", "p_week"]
WEEK_COLUMNS = [
    "wk_mean_h", "wk_mean", "wk_std", "wk_min_mean", "wk_max_mean",
    "last_mean", "last_min", "last_max", "last_spread",
]
CALENDAR_COLUMNS = [
    "hour_num", "hour_sin", "hour_cos", "month", "doy_sin", "doy_cos", "dow", "lead_num",
    "is_holiday", *[f"dt_{t}" for t in DAY_TYPES],
]
#: Columnas en unidades de precio (se transforman con asinh en LEAR).
PRICE_COLUMNS = PRICE_LAG_COLUMNS + WEEK_COLUMNS
WIDE_PREFIXES = ("pl2", "pl3", "pw")


class GateViolation(AssertionError):
    """Alguna celda usa información con `disponible_desde` posterior a la compuerta."""


# ---------------------------------------------------------------- disponibilidad


def price_available_at(day: date) -> datetime:
    """`disponible_desde` del CMg completo del día `day`: 08:00 locales de day+1."""
    return datetime.combine(day + timedelta(days=1), time(GATE_HOUR), tzinfo=TZ)


def last_available_price_day(until: datetime) -> date:
    """Último día X con `price_available_at(X)` ≤ `until`."""
    u = pd.Timestamp(until).tz_convert(TZ)
    x = u.date() - timedelta(days=1)
    if price_available_at(x) > u:
        x -= timedelta(days=1)
    return x


def truncate_history(history: pd.Series, last_day: date) -> pd.Series:
    """Filas de `history` hasta el final del día local `last_day` (inclusive)."""
    end = pd.Timestamp(datetime.combine(last_day + timedelta(days=1), time(0)), tz=TZ)
    h = _as_local(history)
    return h[h.index < end]


def _as_local(history: pd.Series) -> pd.Series:
    if not isinstance(history.index, pd.DatetimeIndex) or history.index.tz is None:
        raise ValueError("history debe estar indexada por un DatetimeIndex con zona horaria")
    h = history.astype(float)
    if str(h.index.tz) != str(TZ):
        h = h.tz_convert(TZ)
    return h


# ---------------------------------------------------------------- matriz diaria


@dataclass(frozen=True)
class DailyMatrix:
    """Precios por día y hora de reloj: `values[i, h]` es el día `start + i`, hora `h`."""

    start: date
    values: np.ndarray  # (n_días, 24); NaN si el día falta

    @property
    def n(self) -> int:
        return self.values.shape[0]

    def index_of(self, d: date) -> int:
        return (d - self.start).days

    def day(self, i: int) -> date:
        return self.start + timedelta(days=int(i))


def daily_matrix(history: pd.Series) -> DailyMatrix:
    """Pasa la serie horaria a una matriz (día × hora de reloj).

    La hora repetida de un día de 25 h se promedia; la que falta en uno de 23 h se rellena con
    la hora vecina del mismo día. Un día sin datos queda en NaN.
    """
    h = _as_local(history).dropna()
    if h.empty:
        raise ValueError("history no tiene datos")
    idx = h.index
    df = pd.DataFrame({"d": idx.date, "h": idx.hour, "v": h.to_numpy()})
    piv = df.groupby(["d", "h"])["v"].mean().unstack("h")
    piv = piv.reindex(columns=range(HOURS))
    start, end = piv.index.min(), piv.index.max()
    all_days = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    piv = piv.reindex(all_days)
    piv = piv.ffill(axis=1, limit=1).bfill(axis=1, limit=1)  # solo dentro del día
    vals = piv.to_numpy(dtype=float)
    vals[np.isnan(vals).any(axis=1)] = np.nan  # un día incompleto no se usa
    return DailyMatrix(start=start, values=vals)


# ---------------------------------------------------------------- ganchos exógenos


@dataclass(frozen=True)
class ExogenousForecast:
    """Pronóstico exógeno por hora objetivo, con su hora de emisión.

    `frame` tiene `ts_local_inicio` (hora objetivo, con zona), `value` y `disponible_desde`
    (cuándo se publicó esa emisión, con zona). Debe ser un pronóstico **fuera de muestra**
    (B3): demanda de B congelada con SHA y emitida walk-forward, o Single Runs. Nunca
    valores observados.
    """

    name: str
    frame: pd.DataFrame
    description: str = ""

    def __post_init__(self) -> None:
        need = {"ts_local_inicio", "value", "disponible_desde"}
        miss = need - set(self.frame.columns)
        if miss:
            raise ValueError(f"gancho {self.name}: faltan columnas {sorted(miss)}")
        if self.frame["disponible_desde"].isna().any():
            raise ValueError(f"gancho {self.name}: hay filas sin disponible_desde")


def _hook_columns(
    hook: ExogenousForecast, keys: pd.DataFrame, cutoff: pd.Series
) -> tuple[pd.DataFrame | None, str]:
    """As-of join del gancho: por fila, la última emisión con disponible_desde ≤ compuerta."""
    f = hook.frame
    lo = pd.Timestamp(datetime.combine(min(keys["target_day"]), time(0)), tz=TZ)
    hi = pd.Timestamp(datetime.combine(max(keys["target_day"]) + timedelta(days=1), time(0)), tz=TZ)
    tcol = pd.to_datetime(f["ts_local_inicio"])
    f = f[(tcol >= lo) & (tcol < hi)]
    ts = pd.DatetimeIndex(pd.to_datetime(f["ts_local_inicio"])).tz_convert(TZ)
    avail = pd.DatetimeIndex(pd.to_datetime(f["disponible_desde"])).tz_convert(TZ)
    src = pd.DataFrame(
        {
            "target_day": ts.date,
            "hour": np.asarray(ts.hour, dtype=np.int64),
            "avail": avail.tz_convert("UTC").as_unit("ns"),
            "value": f["value"].astype(float).to_numpy(),
        }
    )
    src = src.dropna(subset=["value"])
    if src.empty:
        return None, f"gancho {hook.name}: sin datos; se omite"
    # Hora repetida (día de 25 h): media por emisión.
    src = src.groupby(["target_day", "hour", "avail"], as_index=False)["value"].mean()
    src = src.sort_values("avail", kind="stable")
    left = keys[["target_day", "hour"]].copy()
    left["cut"] = pd.DatetimeIndex(cutoff).as_unit("ns")
    left["_row"] = np.arange(len(left))
    left = left.sort_values("cut", kind="stable")
    m = pd.merge_asof(
        left, src, left_on="cut", right_on="avail", by=["target_day", "hour"],
        direction="backward",
    ).sort_values("_row")
    # Hora faltante de un día de 23 h: la vecina del mismo día y la misma emisión.
    m["value"] = m.groupby(["target_day", "cut"])["value"].transform(
        lambda s: s.ffill(limit=1).bfill(limit=1)
    )
    m["avail"] = m.groupby(["target_day", "cut"])["avail"].transform(
        lambda s: s.ffill(limit=1).bfill(limit=1)
    )
    n_miss = int(m["value"].isna().sum())
    if n_miss:
        return None, (
            f"gancho {hook.name}: {n_miss} de {len(m)} filas sin emisión disponible en la "
            "compuerta; se omite (no se rellena con observados)"
        )
    out = pd.DataFrame(index=keys.index)
    out[hook.name] = m["value"].to_numpy()
    out[f"{hook.name}_daymean"] = (
        pd.Series(m["value"].to_numpy(), index=keys.index)
        .groupby([keys["issue_day"], keys["lead"]])
        .transform("mean")
    )
    av = pd.Series(pd.DatetimeIndex(m["avail"]).tz_convert("UTC"), index=keys.index)
    av_day = av.groupby([keys["issue_day"], keys["lead"]]).transform("max")
    out.attrs["avail"] = {hook.name: av, f"{hook.name}_daymean": av_day}
    return out, f"gancho {hook.name}: usado ({hook.description or 'sin descripción'})"


# ---------------------------------------------------------------- tabla


@dataclass
class FeatureTable:
    """Variables (`X`), su `disponible_desde` por celda (`avail`), la compuerta por fila
    (`cutoff`) y el precio objetivo (`y`, NaN si aún no existe; no es variable)."""

    X: pd.DataFrame
    avail: pd.DataFrame
    cutoff: pd.Series
    y: pd.Series
    y_avail: pd.Series
    log: list[str] = field(default_factory=list)

    @property
    def feature_names(self) -> list[str]:
        return [c for c in self.X.columns if c not in KEY_COLUMNS]

    def violations(self) -> pd.Series:
        """Filas que violan la compuerta, por columna (solo las que tienen alguna)."""
        bad = {c: int((self.avail[c] > self.cutoff).sum()) for c in self.avail.columns}
        s = pd.Series(bad, dtype=int)
        return s[s > 0]

    def assert_gate(self) -> None:
        miss = sorted(set(self.feature_names) - set(self.avail.columns))
        if miss:
            raise GateViolation(f"columnas sin disponible_desde: {miss}")
        if self.avail.isna().any().any():
            raise GateViolation("hay celdas con disponible_desde vacío")
        v = self.violations()
        if len(v):
            raise GateViolation(f"celdas después de la compuerta: {v.to_dict()}")


def _gate_ts(days: Sequence[date]) -> pd.DatetimeIndex:
    return pd.DatetimeIndex([gate(d) for d in days]).tz_convert("UTC")


def _avail_days(dm: DailyMatrix, idx: np.ndarray) -> pd.DatetimeIndex:
    """`price_available_at` de los días con índice `idx` de la matriz (vectorizado)."""
    base = pd.Timestamp(datetime.combine(dm.start + timedelta(days=1), time(GATE_HOUR)))
    naive = base + pd.to_timedelta(idx, unit="D")
    return pd.DatetimeIndex(naive).tz_localize(TZ).tz_convert("UTC")


def build_features(
    issue_days: Iterable[date],
    history: pd.Series,
    hooks: Sequence[ExogenousForecast] = (),
    wide: bool = False,
    leads: Sequence[int] = LEADS,
    strict: bool = True,
) -> FeatureTable:
    """Tabla de variables para los días de emisión `issue_days` (ver docstring del módulo).

    Las filas de D usan solo días ≤ D−2 de `history` (y ganchos emitidos ≤ `gate(D)`): lo que
    venga después se ignora. Si a D le falta historia (D−8..D−2) se lanza `ValueError`.
    """
    days = sorted(set(issue_days))
    if not days:
        raise ValueError("no hay días de emisión")
    if any(k not in (0, 1) for k in leads):
        raise ValueError("leads debe estar en {0, 1}")
    h = truncate_history(history, days[-1] - timedelta(days=FIRST_LAG))
    first_needed = days[0] - timedelta(days=FIRST_LAG + WEEK)  # D−9 (holgura de un día)
    h = h[h.index >= pd.Timestamp(datetime.combine(first_needed, time(0)), tz=TZ)]
    dm = daily_matrix(h)
    need = dm.index_of(days[-1] - timedelta(days=FIRST_LAG)) + 1
    if need > dm.n:  # la historia termina antes de D−2: días faltantes en NaN (no se rellenan)
        pad = np.full((need - dm.n, HOURS), np.nan)
        dm = DailyMatrix(dm.start, np.vstack([dm.values, pad]))
    P = dm.values
    iD = np.array([dm.index_of(d) for d in days])
    if (iD - FIRST_LAG - WEEK + 1 < 0).any():
        bad = days[int(np.argmax(iD - FIRST_LAG - WEEK + 1 < 0))]
        raise ValueError(f"historia insuficiente para {bad}: se necesitan D−8..D−2")

    n_d, n_k = len(days), len(leads)
    # orden de filas: día de emisión, adelanto, hora
    r_iD = np.repeat(iD, n_k * HOURS)
    r_k = np.tile(np.repeat(np.asarray(leads), HOURS), n_d)
    r_h = np.tile(np.arange(HOURS, dtype=np.int64), n_d * n_k)
    r_issue = np.repeat(np.array(days, dtype=object), n_k * HOURS)
    r_target = np.array([d + timedelta(days=int(k)) for d, k in zip(r_issue, r_k, strict=True)])
    keys = pd.DataFrame(
        {"issue_day": r_issue, "lead": r_k, "target_day": r_target, "hour": r_h}
    )
    cutoff = pd.Series(np.repeat(_gate_ts(days), n_k * HOURS), name="cutoff")
    cols: dict[str, np.ndarray] = {}
    avail: dict[str, pd.DatetimeIndex] = {}

    i_last, i_last2 = r_iD - FIRST_LAG, r_iD - FIRST_LAG - 1
    i_week = r_iD + r_k - WEEK
    cols["p_last"] = P[i_last, r_h]
    cols["p_last2"] = P[i_last2, r_h]
    cols["p_week"] = P[i_week, r_h]
    avail["p_last"] = _avail_days(dm, i_last)
    avail["p_last2"] = _avail_days(dm, i_last2)
    avail["p_week"] = _avail_days(dm, i_week)

    # semana anterior disponible: D−8..D−2, por día de emisión
    win = np.stack([P[i - FIRST_LAG - WEEK + 1 : i - FIRST_LAG + 1] for i in iD])  # (n_d,7,24)
    last = P[iD - FIRST_LAG]  # (n_d, 24)
    per_day = {
        "wk_mean": win.mean(axis=(1, 2)),
        "wk_std": win.std(axis=(1, 2)),
        "wk_min_mean": win.min(axis=2).mean(axis=1),
        "wk_max_mean": win.max(axis=2).mean(axis=1),
        "last_mean": last.mean(axis=1),
        "last_min": last.min(axis=1),
        "last_max": last.max(axis=1),
        "last_spread": last.max(axis=1) - last.min(axis=1),
    }
    wk_mean_h = win.mean(axis=1)  # (n_d, 24)
    pos = np.repeat(np.arange(n_d), n_k * HOURS)
    cols["wk_mean_h"] = wk_mean_h[pos, r_h]
    for c, v in per_day.items():
        cols[c] = v[pos]
    a_last = _avail_days(dm, i_last)
    for c in WEEK_COLUMNS:
        avail[c] = a_last

    if wide:
        for prefix, src_idx in (("pl2", iD - FIRST_LAG), ("pl3", iD - FIRST_LAG - 1)):
            M = P[src_idx][pos]  # (filas, 24)
            for h in range(HOURS):
                cols[f"{prefix}_h{h:02d}"] = M[:, h]
            av = _avail_days(dm, src_idx[pos])
            for h in range(HOURS):
                avail[f"{prefix}_h{h:02d}"] = av
        Mw = P[i_week]
        for h in range(HOURS):
            cols[f"pw_h{h:02d}"] = Mw[:, h]
            avail[f"pw_h{h:02d}"] = avail["p_week"]

    # calendario del día objetivo (conocido de antemano; se fecha en la compuerta)
    tdays = sorted(set(r_target))
    dtype_of = {d: day_type(d) for d in tdays}
    tt = pd.Series(r_target)
    cols["hour_sin"] = np.sin(2 * np.pi * r_h / HOURS)
    cols["hour_cos"] = np.cos(2 * np.pi * r_h / HOURS)
    cols["month"] = tt.map(lambda d: d.month).to_numpy()
    doy = tt.map(lambda d: d.timetuple().tm_yday).to_numpy()
    cols["doy_sin"] = np.sin(2 * np.pi * doy / 365.25)
    cols["doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
    cols["dow"] = tt.map(lambda d: d.weekday()).to_numpy()
    dts = tt.map(dtype_of)
    cols["is_holiday"] = dts.isin(["holiday", "bridge"]).astype(float).to_numpy()
    for t in DAY_TYPES:
        cols[f"dt_{t}"] = (dts == t).astype(float).to_numpy()
    cols["hour_num"] = r_h.astype(float)
    cols["lead_num"] = r_k.astype(float)
    for c in CALENDAR_COLUMNS:
        avail[c] = pd.DatetimeIndex(cutoff)
    X = pd.concat([keys, pd.DataFrame(cols)], axis=1)

    notes: list[str] = []
    for hook in hooks:
        hcols, note = _hook_columns(hook, keys, cutoff)
        notes.append(note)
        log.info(note)
        if hcols is None:
            continue
        X = pd.concat([X, hcols.reset_index(drop=True)], axis=1)
        for c in hcols.columns:
            avail[c] = pd.DatetimeIndex(hcols.attrs["avail"][c])
    if not hooks:
        notes.append("sin ganchos exógenos (demanda de B, solar): solo CMg y calendario")

    # objetivo (no es variable): lo adjunta `feature_matrix_for_training`; aquí queda vacío
    y = np.full(len(X), np.nan)
    i_t = r_iD + r_k
    av_df = pd.DataFrame({c: pd.Series(v) for c, v in avail.items()})
    table = FeatureTable(
        X=X,
        avail=av_df,
        cutoff=cutoff,
        y=pd.Series(y, name="y"),
        y_avail=pd.Series(_avail_days(dm, i_t), name="y_avail"),
        log=notes,
    )
    if strict:
        table.assert_gate()
    return table


def feature_matrix_for_training(
    history: pd.Series,
    until: datetime,
    hooks: Sequence[ExogenousForecast] = (),
    wide: bool = False,
    max_days: int | None = None,
) -> FeatureTable:
    """Tabla de entrenamiento: emisiones cuyo objetivo T ya se conocía en `until`.

    Solo se usa la historia con `disponible_desde` ≤ `until`; las filas sin objetivo
    disponible (T posterior) se descartan. `max_days` limita a los últimos días de emisión.
    """
    last = last_available_price_day(until)
    h = truncate_history(history, last)
    dm = daily_matrix(h)
    first_issue = dm.start + timedelta(days=MIN_HISTORY_DAYS)
    last_issue = last  # lead 0: T = D ≤ last (lead 1 pierde su último día abajo)
    if last_issue < first_issue:
        raise ValueError("historia insuficiente para entrenar")
    days = [first_issue + timedelta(days=i) for i in range((last_issue - first_issue).days + 1)]
    if max_days is not None:
        days = days[-(max_days + 1) :]
    # Se arma con la historia extendida hasta `last` para tener el objetivo y.
    table = _build_with_targets(days, h, hooks, wide)
    keep = table.y.notna().to_numpy() & (table.y_avail <= pd.Timestamp(until)).to_numpy()
    feats_ok = table.X[table.feature_names].notna().all(axis=1).to_numpy()
    keep &= feats_ok
    return _subset(table, keep)


def _build_with_targets(
    days: list[date], history: pd.Series, hooks: Sequence[ExogenousForecast], wide: bool
) -> FeatureTable:
    """Como `build_features`, pero adjunta el precio objetivo (para entrenar)."""
    table = build_features(days, history, hooks=hooks, wide=wide)
    dm = daily_matrix(history)
    tgt = table.X["target_day"].map(dm.index_of).to_numpy()
    ok = (tgt >= 0) & (tgt < dm.n)
    y = np.full(len(tgt), np.nan)
    y[ok] = dm.values[tgt[ok], table.X["hour"].to_numpy()[ok]]
    table.y = pd.Series(y, name="y")
    table.y_avail = pd.Series(
        pd.DatetimeIndex([price_available_at(d) for d in table.X["target_day"]]).tz_convert(
            "UTC"
        ),
        name="y_avail",
    )
    return table


def _subset(t: FeatureTable, mask: np.ndarray) -> FeatureTable:
    idx = np.flatnonzero(mask)
    return FeatureTable(
        X=t.X.iloc[idx].reset_index(drop=True),
        avail=t.avail.iloc[idx].reset_index(drop=True),
        cutoff=t.cutoff.iloc[idx].reset_index(drop=True),
        y=t.y.iloc[idx].reset_index(drop=True),
        y_avail=t.y_avail.iloc[idx].reset_index(drop=True),
        log=list(t.log),
    )


# ---------------------------------------------------------------- salida


def to_hourly(d: date, pred: np.ndarray) -> pd.Series:
    """Pasa un pronóstico (2, 24) por hora de reloj al índice real `day_index(d, 2)`."""
    pred = np.asarray(pred, dtype=float)
    if pred.shape != (2, HOURS):
        raise ValueError(f"se esperaba (2, 24) y llegó {pred.shape}")
    idx = day_index(d, 2)
    k = np.array([(ts.date() - d).days for ts in idx])
    vals = pred[k, idx.hour]
    return pd.Series(vals, index=idx, name="price_forecast")


def check_predict_gate(d: date, fitted_until: datetime | None) -> None:
    """Falla si el modelo se ajustó con información posterior a la compuerta de `d`."""
    if fitted_until is None:
        raise RuntimeError("el modelo no está ajustado: llama a fit antes de predict")
    if pd.Timestamp(fitted_until) > pd.Timestamp(gate(d)):
        raise ValueError(
            f"el ajuste usa información hasta {fitted_until}, posterior a la compuerta de {d}"
        )


def predict_table(
    d: date, history: pd.Series, hooks: Sequence[ExogenousForecast] = (), wide: bool = False
) -> FeatureTable:
    """Tabla de una emisión (D y D+1) con solo la información disponible en `gate(d)`."""
    h = truncate_history(history, d - timedelta(days=FIRST_LAG))
    t = build_features([d], h, hooks=hooks, wide=wide)
    if t.X[t.feature_names].isna().any().any():
        bad = t.X[t.feature_names].columns[t.X[t.feature_names].isna().any()].tolist()
        raise ValueError(f"faltan datos en la compuerta de {d}: {bad}")
    return t
