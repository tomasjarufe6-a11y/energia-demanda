"""Reporte de calidad de `data/interim/bess/cmg_hourly.parquet` → `reports/bess/data_report.md`.

Dos niveles (revisión estadística, bloqueante B4):
- **Integridad**, para todo el período: filas por día, huecos, duplicados, mínimo ≥ 0, días de
  23/25 h y horas incompletas (menos de 4 cuartos).
- **Estadísticas de precios** (% de horas con CMg ≤ 1 USD/MWh por barra y año, desacople entre
  barras): solo en días permitidos por `energia.bess.split` (hasta `dev_limit()`, o sea
  2024-12-31 mientras no se abra la prueba final). De 2025 en adelante: "solo integridad".

Uso: `uv run python -m energia.bess.data_report [--input ...] [--output ...]`.
"""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

import pandas as pd

from energia.bess import split
from energia.ingest.cmg import BARRAS, HISTORY_PATH, REFERENCIA
from energia.timeutil import TZ_LOCAL, local_day_hours_utc

REPORT_PATH = Path("reports/bess/data_report.md")
ZERO_USD = 1.0  # umbral de "CMg en cero"
DECOUPLE_USD = 5.0  # desacople: máx − mín entre barras en la misma hora


def price_stats_allowed(d: date) -> bool:
    """True si el día admite estadísticas de precios (no mira la prueba final ni el vivo)."""
    check = getattr(split, "check_price_stats_day", None)
    if check is not None:
        try:
            check(d)
            return True
        except split.FinalTestLocked:
            return False
    return d <= split.dev_limit()


def _md_table(df: pd.DataFrame, floatfmt: str = "{:.1f}") -> str:
    if df.empty:
        return "_(sin filas)_\n"
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for row in df.itertuples(index=False):
        cells = []
        for v in row:
            if isinstance(v, float):
                cells.append("—" if pd.isna(v) else floatfmt.format(v))
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def _gaps(ts: pd.Series) -> tuple[int, list[str]]:
    """Horas faltantes entre la primera y la última hora de la serie (en UTC)."""
    ts = pd.DatetimeIndex(ts.sort_values().unique())
    if len(ts) < 2:
        return 0, []
    full = pd.date_range(ts[0], ts[-1], freq="h")
    missing = full.difference(ts)
    if missing.empty:
        return 0, []
    # agrupar en tramos consecutivos
    ns = missing.asi8
    runs, start, prev = [], missing[0], missing[0]
    for k in range(1, len(missing)):
        t = missing[k]
        if ns[k] - ns[k - 1] != 3_600_000_000_000:
            runs.append((start, prev))
            start = t
        prev = t
    runs.append((start, prev))
    txt = [f"{a.tz_convert(TZ_LOCAL):%Y-%m-%d %H:%M} → {b.tz_convert(TZ_LOCAL):%Y-%m-%d %H:%M}"
           f" ({int((b - a).total_seconds() // 3600) + 1} h)" for a, b in runs]
    return len(missing), txt


def integrity(df: pd.DataFrame) -> tuple[str, list[str]]:
    alerts: list[str] = []
    out = ["## 1. Integridad (todo el período)\n"]
    dup = int(df.duplicated(["barra", "ts_utc"]).sum())
    if dup:
        alerts.append(f"{dup} filas duplicadas (barra, ts_utc)")
    neg = df[df["cmg_usd_mwh"] < 0]
    if len(neg):
        alerts.append(f"{len(neg)} horas con CMg < 0")
    nan = int(df["cmg_usd_mwh"].isna().sum())
    if nan:
        alerts.append(f"{nan} horas sin valor de CMg")
    rows = []
    gap_detail: list[str] = []
    for b in BARRAS:
        s = df[df["barra"] == b]
        if s.empty:
            rows.append([b, 0, "—", "—", 0, "—", 0])
            continue
        n_gap, txt = _gaps(s["ts_utc"])
        incompletas = int((s["n_cuartos"].fillna(4) < 4).sum()) if "n_cuartos" in s else 0
        rows.append([b, len(s), f"{s['ts_local_inicio'].min():%Y-%m-%d %H:%M}",
                     f"{s['ts_local_inicio'].max():%Y-%m-%d %H:%M}", n_gap,
                     "sí" if s["cmg_usd_mwh"].min() >= 0 else "NO", incompletas])
        if n_gap:
            alerts.append(f"{b}: {n_gap} horas faltantes")
            gap_detail += [f"- {b}: {t}" for t in txt[:10]]
            if len(txt) > 10:
                gap_detail.append(f"- {b}: … y {len(txt) - 10} tramos más")
        if incompletas:
            alerts.append(f"{b}: {incompletas} horas con menos de 4 cuartos")
    missing_bars = [b for b in BARRAS if not (df["barra"] == b).any()]
    if missing_bars:
        alerts.append(f"barras sin datos: {', '.join(missing_bars)}")
    t = pd.DataFrame(rows, columns=["barra", "horas", "primera (local)", "última (local)",
                                    "huecos [h]", "mínimo ≥ 0", "horas < 4 cuartos"])
    out.append(_md_table(t, "{:.3f}"))
    # Solo el chequeo ≥ 0, sin el valor: el mínimo de 2025+ sería una estadística de precios.
    out.append(f"\nDuplicados (barra, ts_utc): **{dup}**. Mínimo global ≥ 0: "
               f"**{'sí' if len(neg) == 0 else 'NO, hay negativos'}**.\n")
    if gap_detail:
        out.append("\nHuecos (hora local de inicio → fin):\n\n" + "\n".join(gap_detail) + "\n")

    # Filas por día local: los días de cambio de hora deben tener 23 o 25.
    d = df.assign(dia=df["ts_local_inicio"].dt.date)
    per_day = d.groupby(["barra", "dia"]).size().rename("horas").reset_index()
    per_day["esperadas"] = per_day["dia"].map(lambda x: len(local_day_hours_utc(x)))
    raros = per_day[per_day["horas"] != per_day["esperadas"]]
    dst = per_day[per_day["esperadas"] != 24].drop_duplicates("dia")
    out.append("\n### Días de cambio de hora y días incompletos\n")
    if dst.empty:
        out.append("\nNo hay días de 23/25 h en el período cubierto.\n")
    else:
        dd = per_day[per_day["esperadas"] != 24].groupby("dia").agg(
            esperadas=("esperadas", "first"), min_barra=("horas", "min"),
            max_barra=("horas", "max")).reset_index()
        out.append("\n" + _md_table(dd))
    # los días de borde (primero y último de la serie) pueden estar incompletos por recorte
    edges = {d["dia"].min(), d["dia"].max()}
    raros_int = raros[~raros["dia"].isin(edges) | (raros["horas"] > raros["esperadas"])]
    if len(raros_int):
        alerts.append(f"{len(raros_int)} (barra, día) con horas ≠ esperadas")
        out.append("\n(barra, día) con horas distintas de las esperadas (primeros 20):\n\n"
                   + _md_table(raros_int.head(20)))
    else:
        out.append("\nTodos los (barra, día) interiores tienen las horas esperadas "
                   "(23, 24 o 25).\n")
    return "\n".join(out), alerts


def price_stats(df: pd.DataFrame) -> str:
    out = ["## 2. Estadísticas de precios (solo días de desarrollo)\n"]
    dia = df["ts_local_inicio"].dt.date
    allowed = dia.map(price_stats_allowed)
    dev = df[allowed.to_numpy()]
    n_locked = int((~allowed).sum())
    if n_locked:
        out.append(f"\nDe {split.TEST_START} en adelante este reporte es **solo integridad**: "
                   f"{n_locked} horas quedan fuera de las estadísticas de precios hasta que se "
                   "abra la prueba final (bloqueante B4).\n")
    if dev.empty:
        out.append("\n_No hay datos de desarrollo (≤ "
                   f"{split.dev_limit()}) todavía: faltan las exportaciones web._\n")
        return "\n".join(out)
    dev = dev.assign(anio=dev["ts_local_inicio"].dt.year)
    z = (dev.assign(cero=dev["cmg_usd_mwh"] <= ZERO_USD)
         .pivot_table(index="barra", columns="anio", values="cero", aggfunc="mean") * 100)
    z = z.reindex([b for b in BARRAS if b in z.index]).reset_index()
    z.columns = [str(c) for c in z.columns]
    out.append(f"\n### % de horas con CMg ≤ {ZERO_USD:g} USD/MWh, por barra y año\n\n"
               + _md_table(z))
    wide = dev.pivot_table(index="ts_utc", columns="barra", values="cmg_usd_mwh")
    if wide.shape[1] >= 2:
        spread = wide.max(axis=1) - wide.min(axis=1)
        anio = wide.index.tz_convert(TZ_LOCAL).year
        dec = pd.DataFrame({"anio": anio, "spread": spread.to_numpy()})
        t = dec.groupby("anio").agg(
            horas=("spread", "size"),
            pct_desacople=("spread", lambda s: float((s > DECOUPLE_USD).mean() * 100)),
            spread_medio=("spread", "mean")).reset_index()
        out.append(f"\n### Desacople: % de horas con máx − mín entre barras > {DECOUPLE_USD:g} "
                   "USD/MWh\n\n" + _md_table(t))
        if REFERENCIA in wide:
            diff = wide.sub(wide[REFERENCIA], axis=0).abs()
            r = diff.groupby(anio).mean().T.drop(index=REFERENCIA, errors="ignore")
            r.columns = [str(c) for c in r.columns]
            out.append("\n### |CMg barra − CMg Quillota| medio [USD/MWh], por año\n\n"
                       + _md_table(r.reset_index()))
    return "\n".join(out)


def build_report(df: pd.DataFrame) -> str:
    head = ["# Reporte de calidad del CMg horario (Proyecto C)\n",
            "Generado por `energia.bess.data_report` sobre `data/interim/bess/cmg_hourly.parquet`."
            " Fuente: Coordinador Eléctrico Nacional.\n"]
    if df.empty:
        return "\n".join(head + ["\n**Sin datos.** Corre `make bess-data` primero.\n"])
    df = df.copy()
    df["ts_utc"] = pd.to_datetime(df["ts_utc"], utc=True)
    df["ts_local_inicio"] = df["ts_utc"].dt.tz_convert(TZ_LOCAL)
    fuentes = df.groupby("fuente").size().to_dict() if "fuente" in df else {}
    head.append(f"\nFilas: **{len(df)}**; barras: **{df['barra'].nunique()}** de {len(BARRAS)}; "
                f"desde {df['ts_local_inicio'].min():%Y-%m-%d %H:%M} hasta "
                f"{df['ts_local_inicio'].max():%Y-%m-%d %H:%M} (hora local); por fuente: "
                f"{fuentes}.\n")
    if "fuente" in df:
        cov = df.groupby("fuente").agg(
            horas=("ts_utc", "size"), barras=("barra", "nunique"),
            primera=("ts_local_inicio", "min"), ultima=("ts_local_inicio", "max")).reset_index()
        cov["primera"] = cov["primera"].dt.strftime("%Y-%m-%d %H:%M")
        cov["ultima"] = cov["ultima"].dt.strftime("%Y-%m-%d %H:%M")
        head.append("\nCobertura por fuente (después de la prioridad web > v4 real > v2 > "
                    "v4 en línea > CNE; hora local):\n\n" + _md_table(cov))
    integ, alerts = integrity(df)
    stats = price_stats(df)
    al = ["## Alertas abiertas\n"]
    al.append("\n" + ("\n".join(f"- {a}" for a in alerts) if alerts else "Ninguna.") + "\n")
    return "\n".join(head + al + [integ, stats])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Reporte de calidad del CMg horario")
    ap.add_argument("--input", type=Path, default=HISTORY_PATH)
    ap.add_argument("--output", type=Path, default=REPORT_PATH)
    args = ap.parse_args(argv)
    df = pd.read_parquet(args.input) if args.input.exists() else pd.DataFrame()
    md = build_report(df)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(md, encoding="utf-8")
    print(f"escrito {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
