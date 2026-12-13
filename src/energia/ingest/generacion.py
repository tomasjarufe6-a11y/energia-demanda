"""Generación real por central (`generacion-real/v3`) agregada por hora, con baterías separadas.

Convención (medida el 2026-06-10, ver docs/fuentes.md "Generación por central y baterías"):
- Las filas BESS/'Retiro' son la CARGA de las baterías y vienen con signo positivo en
  `gen_real_mw`; la suma de TODAS las filas es `gen_bruta_mwh` de demanda-neta.
- demanda_con_sae = gen_total - carga_bess   (Σ de las filas sin 'Retiro')
- demanda_sin_sae = demanda_con_sae - carga_bess
- descarga_bess = Σ BESS/'Inyección'.
Los textos del API vienen con codificación rota ('Inyecci\\ufffdn'): se normaliza antes de comparar.

Cada día se descarga completo (≈4 páginas), el crudo queda en la caché de `data/raw` y en
`data/interim/coordinador/generacion_agregada/AAAA-MM.parquet` se guarda solo el agregado
horario. La hora usa la misma convención que `load_history.cen_to_utc`. Es reanudable: un día
ya presente en su parquet mensual no se vuelve a procesar.
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import time
import unicodedata
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pandas as pd

from energia.ingest.coordinador import RAW_DIR, _rows, _total_pages, fetch_page, page_cache_path
from energia.ingest.http import FetchError, _meta_path
from energia.ingest.load_history import INTERIM_DIR, PRIORITY_MONTHS, cen_to_utc

log = logging.getLogger("generacion")

RESOURCE, VERSION = "generacion-real", "v3"
CACHE_DIR = RAW_DIR / RESOURCE
AGG_DIR = INTERIM_DIR / "generacion_agregada"
CALL_LOG = RAW_DIR / "_llamadas_generacion.log"
OTHER_CALL_LOG = RAW_DIR / "_llamadas.log"  # el otro proceso (pronóstico); solo se lee
NOTES = AGG_DIR / "_notas.txt"
PAGE_SIZE = 10_000
GAP_S = 4.2  # Tomás: una llamada cada 4 s (+0,2 de margen)
SLOW_GAP_S = 20.0
QC_TOL = 0.005

AGG_COLS = ["ts_utc", "fecha_local", "hora_cen", "dst_ambiguo", "gen_total", "carga_bess",
            "descarga_bess", "gen_solar", "gen_eolica", "gen_hidro", "gen_termica", "n_filas",
            "descargado_el"]


# --------------------------------------------------------------------------- agregación
def norm(s: object) -> str:
    """Minúsculas, sin tildes ni caracteres de reemplazo (codificación rota)."""
    if s is None or (isinstance(s, float) and pd.isna(s)):
        return ""
    t = unicodedata.normalize("NFKD", str(s)).replace("�", "")
    return "".join(c for c in t if not unicodedata.combining(c)).lower().strip()


def classify(tipo: object, subtipo: object) -> str:
    """Categoría de una fila: solar, eolica, hidro, termica, bess_retiro, bess_inyeccion, otros."""
    t, s = norm(tipo), norm(subtipo)
    if t == "bess":
        if s.startswith("retiro"):
            return "bess_retiro"
        if s.startswith("inyecc"):
            return "bess_inyeccion"
        return "otros"
    if t == "solar":
        return "solar"
    if re.fullmatch(r"eo?lica", t):
        return "eolica"
    if t.startswith("hidr"):
        return "hidro"
    if re.fullmatch(r"te?rmica", t):
        return "termica"
    return "otros"


def aggregate_day(rows: pd.DataFrame, descargado_el: pd.Timestamp | None = None) -> pd.DataFrame:
    """Filas por central -> una fila por hora (ts_utc). No deduplica: filas idénticas pueden
    ser unidades distintas de una misma central (ver docs/fuentes.md)."""
    if rows.empty:
        return pd.DataFrame(columns=AGG_COLS)
    df = rows[["fecha_hora", "hora", "gen_real_mw", "tipo_tecnologia", "subtipo_tecnologia"]].copy()
    df["cat"] = [classify(a, b) for a, b in zip(df.tipo_tecnologia, df.subtipo_tecnologia,
                                                strict=True)]
    keys = df[["fecha_hora", "hora"]].drop_duplicates().reset_index(drop=True)
    t = cen_to_utc(keys["fecha_hora"], keys["hora"])
    keys = pd.concat([keys, t], axis=1)
    keys = keys[~keys["hora_fantasma"]]  # hora inexistente del día de 23 h (valor 0 del CEN)
    df = df.merge(keys, on=["fecha_hora", "hora"], how="inner")
    g = df.groupby(["fecha_local", "hora_cen"], sort=True)
    out = g.agg(ts_utc=("ts_utc", "first"), dst_ambiguo=("dst_ambiguo", "first"),
                gen_total=("gen_real_mw", "sum"), n_filas=("gen_real_mw", "size")).reset_index()
    piv = df.pivot_table(index=["fecha_local", "hora_cen"], columns="cat", values="gen_real_mw",
                         aggfunc="sum", fill_value=0.0)
    for c in ("bess_retiro", "bess_inyeccion", "solar", "eolica", "hidro", "termica"):
        if c not in piv:
            piv[c] = 0.0
    piv = piv.reset_index()
    out = out.merge(piv, on=["fecha_local", "hora_cen"], how="left")
    out = out.rename(columns={"bess_retiro": "carga_bess", "bess_inyeccion": "descarga_bess",
                              "solar": "gen_solar", "eolica": "gen_eolica", "hidro": "gen_hidro",
                              "termica": "gen_termica"})
    out["descargado_el"] = descargado_el
    return out[AGG_COLS].sort_values("ts_utc").reset_index(drop=True)


def aggregate_detail(rows: pd.DataFrame, top_neg: int = 200) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Detalle para calibrar: suma horaria por (tipo, subtipo) en formato largo, y las
    `top_neg` filas más negativas del día (valores < 0) con central y coordinado."""
    cols_t = ["ts_utc", "fecha_local", "hora_cen", "tipo", "subtipo", "gen_mw", "n_filas"]
    cols_n = ["ts_utc", "fecha_local", "hora_cen", "central", "coordinado", "tipo", "subtipo",
              "gen_real_mw"]
    if rows.empty:
        return pd.DataFrame(columns=cols_t), pd.DataFrame(columns=cols_n)
    df = rows.copy()
    df["tipo"] = df["tipo_tecnologia"].map(norm)
    df["subtipo"] = df["subtipo_tecnologia"].map(norm)
    keys = df[["fecha_hora", "hora"]].drop_duplicates().reset_index(drop=True)
    keys = pd.concat([keys, cen_to_utc(keys["fecha_hora"], keys["hora"])], axis=1)
    keys = keys[~keys["hora_fantasma"]].drop(columns="hora_fantasma")
    df = df.merge(keys, on=["fecha_hora", "hora"], how="inner")
    tec = (df.groupby(["ts_utc", "fecha_local", "hora_cen", "tipo", "subtipo"], sort=True)
             .agg(gen_mw=("gen_real_mw", "sum"), n_filas=("gen_real_mw", "size")).reset_index())
    neg = df[df["gen_real_mw"] < 0].nsmallest(top_neg, "gen_real_mw")
    for c in ("central", "coordinado"):
        neg[c] = neg[c].map(norm)
    return tec[cols_t], neg[cols_n].reset_index(drop=True)


def add_demanda(h: pd.DataFrame) -> pd.DataFrame:
    h = h.copy()
    h["demanda_con_sae"] = h["gen_total"] - h["carga_bess"]
    h["demanda_sin_sae"] = h["demanda_con_sae"] - h["carga_bess"]
    return h


# --------------------------------------------------------------------------- descarga
class Pacer:
    """Una llamada real cada `gap` s entre procesos (lee los registros de llamadas de ambos)."""

    def __init__(self, gap: float = GAP_S):
        self.gap = gap
        self.n = 0

    @staticmethod
    def _last(path: Path) -> float:
        try:
            ts = path.read_text().split()
            return float(ts[-1]) if ts else 0.0
        except OSError:
            return 0.0

    def wait(self) -> None:
        last = max(self._last(CALL_LOG), self._last(OTHER_CALL_LOG))
        need = last + self.gap - time.time()
        if need > 0:
            time.sleep(need)
        CALL_LOG.parent.mkdir(parents=True, exist_ok=True)
        with CALL_LOG.open("a") as f:
            f.write(f"{time.time():.1f}\n")
        self.n += 1


def _page(pacer: Pacer, d: date, page: int):
    path = page_cache_path(RESOURCE, VERSION, d, d, page, PAGE_SIZE, CACHE_DIR, "pageSize")
    if not path.exists():
        pacer.wait()
    return fetch_page(RESOURCE, VERSION, d, d, page, PAGE_SIZE, CACHE_DIR, pacer.gap, "pageSize")


def fetch_day(pacer: Pacer, d: date) -> tuple[pd.DataFrame, pd.Timestamp | None]:
    rows: list[dict] = []
    page, last_meta = 1, None
    while True:
        payload = _page(pacer, d, page)
        rows.extend(_rows(payload))
        meta = _meta_path(page_cache_path(RESOURCE, VERSION, d, d, page, PAGE_SIZE, CACHE_DIR,
                                          "pageSize"))
        if meta.exists():
            last_meta = max(filter(None, [last_meta, pd.Timestamp(
                json.loads(meta.read_text(encoding="utf-8"))["descargado_el"])]))
        if page >= (_total_pages(payload) or 0):
            break
        page += 1
    return pd.DataFrame(rows), last_meta


def month_path(d: date) -> Path:
    return AGG_DIR / f"{d:%Y-%m}.parquet"


def _days_in(p: Path) -> set[date]:
    if not p.exists():
        return set()
    return {x.date() for x in pd.read_parquet(p, columns=["fecha_local"])["fecha_local"].unique()}


def done_days(d: date) -> set[date]:
    """Días con agregado principal y detalle (el detalle `_tecnologia` es posterior)."""
    return _days_in(month_path(d)) & _days_in(detail_path(d, "tecnologia"))


def detail_path(d: date, kind: str) -> Path:
    return AGG_DIR / f"{d:%Y-%m}_{kind}.parquet"


def _upsert(p: Path, d: date, new: pd.DataFrame) -> None:
    if p.exists():
        old = pd.read_parquet(p)
        old = old[old["fecha_local"].dt.date != d]
        new = pd.concat([old, new], ignore_index=True) if len(old) else new
    new.sort_values(["ts_utc"]).to_parquet(p, index=False)


def save_day(d: date, agg: pd.DataFrame, tec: pd.DataFrame | None = None,
             neg: pd.DataFrame | None = None) -> None:
    AGG_DIR.mkdir(parents=True, exist_ok=True)
    if tec is not None:
        _upsert(detail_path(d, "tecnologia"), d, tec)
    if neg is not None:
        _upsert(detail_path(d, "negativos"), d, neg)
    _upsert(month_path(d), d, agg)


def day_order(today: date | None = None) -> list[date]:
    today = today or datetime.now().date()
    yesterday = today - timedelta(days=1)

    def span(a: date, b: date) -> list[date]:
        return [a + timedelta(days=i) for i in range((b - a).days + 1) if a + timedelta(days=i)
                <= yesterday]

    order: list[date] = span(date(2026, 7, 1), date(2026, 9, 30))  # calibración vs oficial
    for m in PRIORITY_MONTHS:
        y, mo = map(int, m.split("-"))
        a = date(y, mo, 1)
        b = (a.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
        order += span(a, b)
    order += span(date(2026, 9, 24), date(2026, 9, 30))
    order += span(date(2023, 1, 1), yesterday)
    order += span(date(2018, 1, 1), date(2022, 12, 31))
    return list(dict.fromkeys(order))


def _note(msg: str) -> None:
    AGG_DIR.mkdir(parents=True, exist_ok=True)
    with NOTES.open("a", encoding="utf-8") as f:
        f.write(f"{datetime.now(UTC).isoformat(timespec='seconds')} {msg}\n")
    log.warning(msg)


def run(days: list[date], max_hours: float | None = None) -> dict:
    pacer = Pacer()
    deadline = time.time() + max_hours * 3600 if max_hours else None
    fails: dict[date, str] = {}
    consecutive = 0
    cache: dict[str, set[date]] = {}
    for d in days:
        if deadline and time.time() > deadline:
            log.warning("presupuesto de tiempo agotado; reanudable")
            break
        key = f"{d:%Y-%m}"
        if key not in cache:
            cache[key] = done_days(d)
        if d in cache[key]:
            continue
        try:
            rows, meta = fetch_day(pacer, d)
        except FetchError as exc:
            fails[d] = f"{exc} (status {exc.status})"
            consecutive += 1
            _note(f"fallo {d}: {exc}")
            if exc.status in (403, 429) and pacer.gap < SLOW_GAP_S and consecutive >= 2:
                pacer.gap = SLOW_GAP_S
                _note(f"403/429 repetidos: subo el ritmo a una llamada cada {SLOW_GAP_S:.0f} s")
            if consecutive >= 8:
                _note("8 fallos seguidos: detengo la corrida (reanudable)")
                break
            if consecutive >= 4:
                time.sleep(600)
            continue
        consecutive = 0
        if rows.empty:
            fails[d] = "sin datos"
            continue
        agg = aggregate_day(rows, meta)
        tec, neg = aggregate_detail(rows)
        save_day(d, agg, tec, neg)
        cache[key].add(d)
        if pacer.n and pacer.n % 100 < 4:
            log.info("día %s listo (%d llamadas en esta corrida, gap %.1f s)", d, pacer.n,
                     pacer.gap)
    log.info("llamadas reales en esta corrida: %d; días con fallo/vacíos: %d", pacer.n, len(fails))
    return {"llamadas": pacer.n, "fallos": fails}


# --------------------------------------------------------------------------- consolidar y QC
def load_aggregates() -> pd.DataFrame:
    files = sorted(AGG_DIR.glob("[0-9][0-9][0-9][0-9]-[0-9][0-9].parquet"))
    if not files:
        return pd.DataFrame(columns=AGG_COLS)
    return pd.concat([pd.read_parquet(f) for f in files], ignore_index=True).sort_values("ts_utc")


def consolidate() -> Path | None:
    h = load_aggregates()
    if h.empty:
        return None
    h = add_demanda(h.drop_duplicates(["fecha_local", "hora_cen"], keep="last"))
    p = INTERIM_DIR / "generacion_horaria.parquet"
    h.reset_index(drop=True).to_parquet(p, index=False)
    log.info("escrito %s (%d filas)", p, len(h))
    return p


def qc_vs_demanda_neta(h: pd.DataFrame, dn: pd.DataFrame, tol: float = QC_TOL) -> pd.DataFrame:
    """Por día: Σ gen_total vs Σ gen_bruta_mwh de demanda-neta; `ok` si |dif| <= tol."""
    a = h.groupby("fecha_local").agg(gen_total=("gen_total", "sum"), horas=("gen_total", "size"))
    b = dn.groupby("fecha_local").agg(gen_bruta=("gen_bruta_mwh", "sum"),
                                      horas_dn=("gen_bruta_mwh", "size"))
    q = a.join(b, how="left")
    q["dif_rel"] = (q["gen_total"] - q["gen_bruta"]) / q["gen_bruta"]
    q["ok"] = q["dif_rel"].abs() <= tol
    return q.reset_index()


def run_qc() -> pd.DataFrame | None:
    h = load_aggregates()
    dn_path = INTERIM_DIR / "demanda_neta.parquet"
    if h.empty or not dn_path.exists():
        return None
    q = qc_vs_demanda_neta(h.drop_duplicates(["fecha_local", "hora_cen"], keep="last"),
                           pd.read_parquet(dn_path))
    q.to_csv(AGG_DIR / "_qc_vs_demanda_neta.csv", index=False)
    bad = q[~q["ok"].fillna(False)]
    log.info("QC: %d días, %d fuera de ±%.1f%%", len(q), len(bad), QC_TOL * 100)
    return q


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["descargar", "consolidar", "qc"])
    ap.add_argument("--max-hours", type=float, default=None)
    ap.add_argument("--desde", type=date.fromisoformat, default=None)
    ap.add_argument("--hasta", type=date.fromisoformat, default=None)
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    if a.cmd == "descargar":
        days = day_order()
        if a.desde or a.hasta:
            lo, hi = a.desde or date.min, a.hasta or date.max
            days = [d for d in days if lo <= d <= hi]
        try:
            run(days, a.max_hours)
        finally:
            consolidate()
            run_qc()
    elif a.cmd == "consolidar":
        consolidate()
    else:
        run_qc()


if __name__ == "__main__":
    main()
