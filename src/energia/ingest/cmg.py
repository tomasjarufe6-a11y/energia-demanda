"""Costos marginales (CMg) para el Proyecto C: API v4 (en línea y real) y exportaciones web.

Fuentes (docs/investigacion/bess/01-costos-marginales.md y docs/fuentes.md):

- `costo-marginal-online/v4` y `costo-marginal-real/v4`: cada 15 min, ~1.660 barras,
  ~159 mil filas por día. Página desde 0, tamaño con `limit`.
- Exportaciones XLS/XLSX del widget Qlik del CEN "Costo Marginal Preliminar/Real" (horario,
  Real Definitivo, 8 barras): las baja Tomás a mano a `data/raw/coordinador/cmg_web/`.

Medido el 2026-12-15 (34 llamadas en total, incluida la descarga del 2026-12-14 en línea):

- `limit` 10.000, 15.000 y 18.000 responden 200 (18.000 ≈ 5,1 MB por página); 20.000 y 50.000
  responden 502 ("Internal server error"): el tope está entre 18.000 y 20.000, por tamaño de
  respuesta (≈ 5,5–6 MB), no por número de filas. Uso 18.000 → 9 páginas por día, y si una
  página da 5xx persistente, el día se repite con 10.000 (16 páginas).
- Las filas vienen ordenadas por instante (`hra`, `min`); dentro de un cuarto el orden de
  barras no es alfabético, pero es el mismo entre llamadas. Como las 8 barras aparecen en
  todos los cuartos, no hay forma de detenerse antes de la última página.
- El filtro por barra no existe: `id_info` y `barra` se ignoran (mismo `totalPages`).
- 403 y 404 aparecen al azar (~1 de cada 3 llamadas, con otro proceso usando la clave) y se
  resuelven repitiendo; el 404 de páginas altas del informe 01 no se repitió con 18.000.
- Los días de cambio de hora traen igual 96 cuartos por barra (2026-04-04: 154.656 filas =
  1.611 × 96; 2026-09-06: 157.440 = 1.640 × 96). Ver `v4_local_to_utc`.

La clave (`COORDINADOR_KEY`) la maneja `energia.ingest.http`: nunca se escribe ni se registra.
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

import numpy as np
import pandas as pd

from energia.ingest.http import FetchError, fetch
from energia.timeutil import TZ_LOCAL

log = logging.getLogger(__name__)

BASE_URL = "https://sipub.api.coordinador.cl"
RAW_V4_DIR = Path("data/raw/coordinador/cmg_v4")
RAW_WEB_DIR = Path("data/raw/coordinador/cmg_web")
INTERIM_DIR = Path("data/interim/bess")
HISTORY_PATH = INTERIM_DIR / "cmg_hourly.parquet"

RESOURCES = {"online": "costo-marginal-online", "real": "costo-marginal-real"}
FIRST_PAGE = 0
LIMITS = (18_000, 10_000)  # el primero es el preferido; el segundo, respaldo ante 5xx
MIN_INTERVAL_S = 4.0
RETRY_404 = 3  # 404 transitorios: se repite a mano (http.fetch no reintenta 404)
RETRY_404_WAIT_S = 15.0

# Las 8 barras canónicas de 220 kV (PLAN C.2). `id_info` medido en v4 el 2026-11-25 y el
# 2026-12-14 (Atacama 1899 y Pan de Azúcar 510, medidos en la página 0 del 2026-12-14).
BARRAS: dict[str, dict] = {
    "TARAPACA______220": {"id_info": 2373, "nombre": "Tarapacá 220", "clave": ("TARAPACA",)},
    "CRUCERO_______220": {"id_info": 2061, "nombre": "Crucero 220", "clave": ("CRUCERO",)},
    "ATACAMA_______220": {"id_info": 1899, "nombre": "Atacama 220", "clave": ("ATACAMA",)},
    "CARDONES______220": {"id_info": 465, "nombre": "Cardones 220", "clave": ("CARDONES",)},
    "P.AZUCAR______220": {"id_info": 510, "nombre": "P. Azúcar 220", "clave": ("AZUCAR",)},
    "QUILLOTA______220": {"id_info": 519, "nombre": "Quillota 220", "clave": ("QUILLOTA",)},
    "CHARRUA_______220": {"id_info": 475, "nombre": "Charrúa 220", "clave": ("CHARRUA",)},
    "P.MONTT_______220": {"id_info": 515, "nombre": "P. Montt 220", "clave": ("MONTT",)},
}
REFERENCIA = "QUILLOTA______220"

QUARTER_COLS = ["barra", "ts_local_inicio", "ts_utc", "cmg_usd_mwh", "version", "descargado_el"]
HOURLY_COLS = ["barra", "ts_local_inicio", "ts_utc", "cmg_usd_mwh", "n_cuartos", "version",
               "fuente", "descargado_el"]
# Prioridad en los solapes: web (Real Definitivo) > v4 real > CEN Definitivo mensual = v2 >
# v4 en línea > CNE. `cen_def` y v2 son la misma versión ("def"); si difieren, se avisa.
FUENTE_PRIORIDAD = {"web": 0, "v4_real": 1, "cen_def": 2, "v2": 2, "v4_online": 3, "cne": 4}
DEF_V2_TOL = 1e-6  # USD/MWh
V2_DIR = INTERIM_DIR / "cmg_v2"
CNE_PATH = INTERIM_DIR / "cmg_cne_hourly.parquet"


# --------------------------------------------------------------------------------------------
# Tiempo
# --------------------------------------------------------------------------------------------


def v4_local_to_utc(fecha: pd.Series, hra: pd.Series, minuto: pd.Series,
                    occurrence: pd.Series | None = None) -> pd.Series:
    """Instante UTC de inicio del cuarto a partir de `fecha`, `hra` (0–23) y `min` del v4.

    Regla (v4 publica siempre 96 cuartos por barra, también en los días de cambio de hora):
    - hora local ambigua (sábado de abril, 23:00–23:59 se repite): la 1.ª aparición es horario
      de verano (UTC−3) y la 2.ª, si existe, horario de invierno (UTC−4). Si v4 publica solo
      una, la hora de invierno queda como hueco y el reporte de calidad lo muestra.
    - hora local inexistente (domingo de septiembre, 00:00–00:59): es la "hora fantasma" de la
      API; devuelve NaT y quien llama la descarta.
    No verificado con el CEN: inferencia a partir de los conteos de filas (ver módulo).
    """
    naive = (pd.to_datetime(fecha.astype(str)) + pd.to_timedelta(hra.astype(int), unit="h")
             + pd.to_timedelta(minuto.astype(int), unit="m"))
    if occurrence is None:
        occurrence = pd.Series(0, index=naive.index)
    ambiguous = (np.asarray(occurrence) == 0)
    local = pd.DatetimeIndex(naive).tz_localize(TZ_LOCAL, ambiguous=ambiguous,
                                                nonexistent="NaT")
    return pd.Series(local.tz_convert("UTC"), index=naive.index)


def hour_ending_to_utc(fecha: pd.Series, hora: pd.Series) -> pd.Series:
    """Hora 1–24 (o 1–25) "hora que termina" → inicio UTC, contando horas desde la medianoche
    local. Así, en el día de 25 h la hora 25 es la última hora cronológica y en el de 23 h las
    horas 1–23 son las reales. Si un día de 23 h trae hora 24, cae en la hora 1 del día
    siguiente y el reporte la marca como duplicado.
    """
    dias = pd.to_datetime(fecha.astype(str)).dt.normalize()
    # En el día de 23 h la medianoche local no existe: el día parte a la 01:00.
    midnight_utc = (pd.DatetimeIndex(dias)
                    .tz_localize(TZ_LOCAL, nonexistent="shift_forward").tz_convert("UTC"))
    out = midnight_utc + pd.to_timedelta(hora.astype(int).to_numpy() - 1, unit="h")
    return pd.Series(out, index=fecha.index)


# --------------------------------------------------------------------------------------------
# v4: descarga de un día
# --------------------------------------------------------------------------------------------


def page_path(resource: str, day: date, page: int, raw_dir: Path = RAW_V4_DIR) -> Path:
    return Path(raw_dir) / RESOURCES.get(resource, resource) / str(day) / f"p{page}.json"


def _pages(day_dir: Path) -> list[Path]:
    """Páginas `p<N>.json` de un día (sin los `.meta.json`), ordenadas por N."""
    found = [f for f in Path(day_dir).glob("p*.json") if re.fullmatch(r"p\d+\.json", f.name)]
    return sorted(found, key=lambda f: int(f.stem[1:]))


def _cached_limit(path: Path) -> int | None:
    try:
        return int(json.loads(path.read_text(encoding="utf-8")).get("limit"))
    except (OSError, ValueError, TypeError, AttributeError):
        return None


def _fetch_page(resource: str, day: date, page: int, limit: int, raw_dir: Path,
                min_interval_s: float) -> dict:
    name = RESOURCES[resource]
    path = page_path(resource, day, page, raw_dir)
    refresh = path.exists() and _cached_limit(path) != limit
    url = f"{BASE_URL}/{name}/v4/findByDate"
    params = {"startDate": str(day), "endDate": str(day), "page": page, "limit": limit}
    for attempt in range(RETRY_404):
        try:
            return fetch(url, params, path, min_interval_s, refresh=refresh)
        except FetchError as exc:
            if exc.status != 404 or attempt == RETRY_404 - 1:
                raise
            log.warning("404 transitorio en %s %s p%d; repito", name, day, page)
            time.sleep(RETRY_404_WAIT_S)
    raise AssertionError("inalcanzable")


def download_day(resource: str, day: date, *, raw_dir: Path = RAW_V4_DIR,
                 limits: tuple[int, ...] = LIMITS,
                 min_interval_s: float = MIN_INTERVAL_S) -> list[Path]:
    """Baja todas las páginas de un día (con caché) y devuelve las rutas de las páginas.

    Costo: ceil(filas / limit) llamadas; con 18.000 y ~159 mil filas, 9 llamadas por día.
    """
    last: Exception | None = None
    for limit in limits:
        try:
            first = _fetch_page(resource, day, FIRST_PAGE, limit, raw_dir, min_interval_s)
            total = int(first.get("totalPages") or 0)
            paths = [page_path(resource, day, FIRST_PAGE, raw_dir)]
            for p in range(FIRST_PAGE + 1, FIRST_PAGE + total):
                _fetch_page(resource, day, p, limit, raw_dir, min_interval_s)
                paths.append(page_path(resource, day, p, raw_dir))
            # Páginas de un `limit` anterior que sobran: se borran para no mezclar.
            for stale in _pages(page_path(resource, day, 0, raw_dir).parent):
                n = int(stale.stem[1:])
                if n >= FIRST_PAGE + max(total, 1):
                    stale.unlink()
                    stale.with_name(stale.name + ".meta.json").unlink(missing_ok=True)
            return paths
        except FetchError as exc:
            last = exc
            if exc.status is not None and exc.status < 500:
                raise
            log.warning("limit=%d falló (%s); pruebo el siguiente", limit, exc)
    raise FetchError(f"No pude bajar {resource} {day}: {last}")


def _descargado_el(path: Path) -> str:
    meta = path.with_name(path.name + ".meta.json")
    try:
        return json.loads(meta.read_text(encoding="utf-8"))["descargado_el"]
    except (OSError, ValueError, KeyError):
        return datetime.now(UTC).isoformat()


def filter_rows(rows: list[dict]) -> pd.DataFrame:
    """Conserva solo las 8 barras (por `barra_transf`, o por `id_info` si falta el nombre)."""
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    if "barra_transf" in df:
        barra = df["barra_transf"].where(df["barra_transf"].isin(list(BARRAS)))
    else:
        ids = {v["id_info"]: k for k, v in BARRAS.items()}
        barra = pd.to_numeric(df.get("id_info"), errors="coerce").map(ids)
    df = df.assign(barra=barra).dropna(subset=["barra"])
    return df.reset_index(drop=True)


def parse_v4_rows(rows: list[dict], descargado_el: str | None = None) -> pd.DataFrame:
    """Filas crudas v4 → cuartos de las 8 barras con `ts_utc` y hora local."""
    df = filter_rows(rows)
    if df.empty:
        return pd.DataFrame(columns=QUARTER_COLS)
    df = df.drop_duplicates(subset=["barra", "fecha", "hra", "min", "cmg_usd_mwh_", "version"])
    occ = df.groupby(["barra", "fecha", "hra", "min"]).cumcount()
    ts = v4_local_to_utc(df["fecha"], df["hra"], df["min"], occ)
    n_nat = int(ts.isna().sum())
    if n_nat:
        log.warning("descarto %d filas en hora local inexistente (hora fantasma)", n_nat)
    out = pd.DataFrame({
        "barra": df["barra"].astype(str),
        "ts_utc": ts,
        "cmg_usd_mwh": pd.to_numeric(df["cmg_usd_mwh_"], errors="coerce"),
        "version": df["version"].astype(str),
        "descargado_el": descargado_el or datetime.now(UTC).isoformat(),
    }).dropna(subset=["ts_utc"])
    out["ts_local_inicio"] = out["ts_utc"].dt.tz_convert(TZ_LOCAL)
    return out[QUARTER_COLS].sort_values(["barra", "ts_utc"]).reset_index(drop=True)


def to_hourly(q: pd.DataFrame, fuente: str) -> pd.DataFrame:
    """Media de los cuartos de cada hora (UTC). `n_cuartos` < 4 marca una hora incompleta."""
    if q.empty:
        return pd.DataFrame(columns=HOURLY_COLS)
    q = q.assign(h=q["ts_utc"].dt.floor("h"))
    g = q.groupby(["barra", "h"], as_index=False).agg(
        cmg_usd_mwh=("cmg_usd_mwh", "mean"), n_cuartos=("cmg_usd_mwh", "count"),
        version=("version", "first"), descargado_el=("descargado_el", "max"))
    g = g.rename(columns={"h": "ts_utc"})
    g["ts_local_inicio"] = g["ts_utc"].dt.tz_convert(TZ_LOCAL)
    g["fuente"] = fuente
    return g[HOURLY_COLS]


def build_day(resource: str, day: date, *, raw_dir: Path = RAW_V4_DIR,
              interim_dir: Path = INTERIM_DIR, download: bool = True) -> pd.DataFrame:
    """Baja (o lee de caché) un día, guarda el parquet de cuartos y el horario, y devuelve los
    cuartos."""
    if download:
        paths = download_day(resource, day, raw_dir=raw_dir)
    else:
        paths = _pages(page_path(resource, day, 0, raw_dir).parent)
    rows: list[dict] = []
    stamps = []
    for p in paths:
        payload = json.loads(p.read_text(encoding="utf-8"))
        rows.extend(payload.get("data") or [])
        stamps.append(_descargado_el(p))
    q = parse_v4_rows(rows, max(stamps) if stamps else None)
    outdir = Path(interim_dir) / f"cmg_{resource}"
    (outdir / "hourly").mkdir(parents=True, exist_ok=True)
    q.to_parquet(outdir / f"{day}.parquet", index=False)
    to_hourly(q, f"v4_{resource}").to_parquet(outdir / "hourly" / f"{day}.parquet", index=False)
    return q


def check_complete(q: pd.DataFrame, day: date) -> dict[str, int]:
    """Cuartos por barra en el día local `day`; lo esperado es 96 (92/100 en cambio de hora)."""
    local_day = q["ts_local_inicio"].dt.date if not q.empty else pd.Series(dtype=object)
    sub = q[local_day == day]
    return {b: int((sub["barra"] == b).sum()) for b in BARRAS}


# --------------------------------------------------------------------------------------------
# Exportaciones web (widget Qlik)
# --------------------------------------------------------------------------------------------


def _norm(s: object) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Z0-9]+", " ", s.upper()).strip()


def match_barra(name: object) -> str | None:
    """Nombre de barra de la web (p. ej. "Quillota 220", "BA S/E QUILLOTA 220KV BP1-1",
    "QUILLOTA______220") → `barra_transf` canónico, o None si no es una de las 8."""
    raw = str(name).strip().upper()
    if raw in BARRAS:
        return raw
    n = _norm(name)
    toks = set(n.split())
    if toks & {"NUEVA", "NVA", "N", "AUX", "CHARRUAAUX"} or "AUX" in n:
        return None
    volts = re.findall(r"(\d{2,3})(?:\s*KV)?", n)
    if volts and "220" not in volts:
        return None
    for code, info in BARRAS.items():
        if all(k in n for k in info["clave"]):
            return code
    return None


_COL_PATTERNS = {
    "barra": ("BARRA", "NOMBRE BARRA", "SUBESTACION", "NODO"),
    "fecha": ("FECHA", "DIA", "DATE"),
    "hora": ("HORA", "HR", "HRA", "HOUR"),
    "costo": ("USD", "COSTO", "CMG", "VALOR", "PRECIO"),
    "version": ("VERSION", "TIPO"),
}


def _find_col(cols: list[str], kind: str) -> str | None:
    normed = {c: _norm(c) for c in cols}
    pats = _COL_PATTERNS[kind]
    if kind == "costo":
        # Preferir dólares; nunca la columna en pesos.
        usd = [c for c, n in normed.items() if "USD" in n or "DOLAR" in n]
        if usd:
            return usd[0]
        cands = [c for c, n in normed.items()
                 if any(p in n for p in pats) and "CLP" not in n and "PESO" not in n]
        return cands[0] if cands else None
    for p in pats:
        for c, n in normed.items():
            if n == p or n.split()[:1] == [p]:
                return c
    for p in pats:
        for c, n in normed.items():
            if p in n.split():
                return c
    return None


def _read_table(path: Path) -> pd.DataFrame:
    path = Path(path)
    head = path.read_bytes()[:8]
    if head.startswith(b"PK"):  # xlsx (Qlik suele llamar .xls a un xlsx)
        return pd.read_excel(path, engine="openpyxl")
    if head.startswith(b"\xd0\xcf\x11\xe0"):  # xls binario: necesita xlrd (no instalado)
        try:
            return pd.read_excel(path)
        except ImportError as exc:
            raise RuntimeError(
                f"{path.name} es XLS binario; agregar `xlrd` o reexportar como XLSX") from exc
    text = path.read_bytes().decode("utf-8-sig", errors="replace")
    if text.lstrip().startswith("<"):  # "xls" que en realidad es HTML
        return pd.read_html(path)[0]
    sep = "\t" if text.count("\t") > text.count(";") else (";" if ";" in text else ",")
    return pd.read_csv(path, sep=sep, encoding="utf-8-sig")


def _to_number(s: pd.Series) -> pd.Series:
    if s.dtype.kind in "if":
        return s.astype(float)
    t = s.astype(str).str.strip()
    # "1.234,56" → 1234.56 ; "12,5" → 12.5
    t = t.where(~t.str.contains(","), t.str.replace(".", "", regex=False)
                .str.replace(",", ".", regex=False))
    return pd.to_numeric(t, errors="coerce")


def _parse_hour(s: pd.Series) -> pd.Series:
    if s.dtype.kind in "if":
        return s.astype(int)
    return s.astype(str).str.extract(r"(\d{1,2})")[0].astype(int)


def _parse_fecha(s: pd.Series) -> pd.Series:
    """Fechas de la web: datetime de Excel, ISO (AAAA-MM-DD) o DD-MM-AAAA / DD/MM/AAAA."""
    if pd.api.types.is_datetime64_any_dtype(s):
        return s
    t = s.astype(str).str.strip().str.slice(0, 10)
    iso = t.str.match(r"^\d{4}-\d{2}-\d{2}$")
    out = pd.to_datetime(t.where(iso), format="%Y-%m-%d", errors="coerce")
    dmy = pd.to_datetime(t.where(~iso).str.replace("/", "-", regex=False), format="%d-%m-%Y",
                         errors="coerce")
    return out.fillna(dmy)


def hour_start_to_utc(fecha: pd.Series, hora: pd.Series) -> pd.Series:
    """Hora local de inicio 0–23 (formato del widget web) → inicio UTC.

    El widget publica siempre 24 filas por día, también en los días de cambio de hora:
    - día de 23 h (domingo de septiembre): la hora 0 (00:00 local) no existe; el CEN la publica
      con CMg = 0 en todas las barras (verificado en 2024-09-08). Devuelve NaT y quien llama la
      descarta: tomarla como un precio cero sería un error.
    - día de 25 h (sábado de abril): 23:00–23:59 ocurre dos veces y la web trae una sola fila;
      se toma como la 1.ª aparición (horario de verano, UTC−3), igual que en v4, y la 2.ª queda
      como hueco. No verificado (no hay día de 25 h en 2024-07-15 → 2024-12-31).
    Que la web está en hora local con cambio de hora (y no en UTC−4 fijo, como la exportación
    Qlik de demanda) se verificó con el centroide de las horas con CMg ≤ 1 en Crucero, Atacama
    y Tarapacá: pasa de 12,16 a 12,99 al cruzar el 2024-09-08.
    """
    naive = (pd.to_datetime(fecha.astype(str)).dt.normalize()
             + pd.to_timedelta(hora.astype(int), unit="h"))
    local = pd.DatetimeIndex(naive).tz_localize(TZ_LOCAL, ambiguous=np.ones(len(naive), bool),
                                                nonexistent="NaT")
    return pd.Series(local.tz_convert("UTC"), index=fecha.index)


def _wide_bar_cols(cols: list[str]) -> dict[str, str]:
    """Columnas del formato ancho que son una de las 8 barras (`ATACAMA_______220`, …)."""
    out = {}
    for c in cols:
        if _norm(c) in {"BARRA", "FECHA", "HORA", "DIA", "VERSION", "ULTIMO DATO DEFINITIVO"}:
            continue
        b = match_barra(c)
        if b:
            out[c] = b
    return out


def parse_web_export(path: str | Path) -> pd.DataFrame:
    """Exportación del widget Qlik "Costo Marginal Preliminar/Real" → horario de las 8 barras.

    Formato real (bajado el 2026-12-15, `cmg_2024.xlsx` … `cmg_2026.xlsx`): **ancho**, con
    `Fecha` (AAAA-MM-DD), `Versión` ("Real Definitivo"), `Último Dato Definitivo`, `Dia`,
    `Hora` (0–23, hora local de inicio), `Barra` (vacía) y una columna por barra en USD/MWh
    (`ATACAMA_______220`, …). Siempre 24 filas por día: ver `hour_start_to_utc`. Se acepta
    también el formato largo (barra, fecha, hora, costo) y horas 1–24 (hora que termina).

    Devuelve `HOURLY_COLS` con `fuente = "web"`. Solo transforma: no calcula estadísticas.
    """
    df = _read_table(Path(path))
    df.columns = [str(c).strip() for c in df.columns]
    cols = list(df.columns)
    c_fecha, c_hora = _find_col(cols, "fecha"), _find_col(cols, "hora")
    if c_fecha is None or c_hora is None:
        raise ValueError(f"{Path(path).name}: no encuentro fecha/hora en {cols}")
    c_ver = _find_col(cols, "version")
    bar_cols = _wide_bar_cols(cols)
    c_barra = _find_col(cols, "barra")
    if c_barra is not None and df[c_barra].isna().all():
        c_barra = None  # la columna `Barra` del formato ancho viene vacía
    if bar_cols:  # ancho
        ids = [c_fecha, c_hora] + ([c_ver] if c_ver else [])
        long = df.melt(id_vars=ids, value_vars=list(bar_cols), var_name="col",
                       value_name="costo")
        long = pd.DataFrame({"barra": long["col"].map(bar_cols), "fecha": long[c_fecha],
                             "hora": long[c_hora], "costo": long["costo"],
                             "version": long[c_ver].astype(str) if c_ver else "WEB"})
    elif c_barra is not None:  # largo
        c_costo = _find_col([c for c in cols if c not in (c_barra, c_fecha, c_hora, c_ver)],
                            "costo")
        if c_costo is None:
            raise ValueError(f"{Path(path).name}: no encuentro la columna de costo en {cols}")
        long = pd.DataFrame({"barra": df[c_barra].map(match_barra), "fecha": df[c_fecha],
                             "hora": df[c_hora], "costo": df[c_costo],
                             "version": df[c_ver].astype(str) if c_ver else "WEB"})
    else:
        raise ValueError(f"{Path(path).name}: no reconozco barras en {cols}")
    long = long.dropna(subset=["barra", "fecha", "hora"])
    fecha = _parse_fecha(long["fecha"])
    if fecha.isna().any():
        log.warning("%d filas con fecha ilegible se descartan", int(fecha.isna().sum()))
    long = long.assign(fecha=fecha).dropna(subset=["fecha"])
    hora = _parse_hour(long["hora"])
    if hora.min() == 0 and hora.max() <= 23:
        ts = hour_start_to_utc(long["fecha"], hora)
    else:
        ts = hour_ending_to_utc(long["fecha"].dt.date, hora)
    n_ghost = int(ts.isna().sum())
    if n_ghost:
        log.info("%s: descarto %d filas en hora local inexistente (hora fantasma)",
                 Path(path).name, n_ghost)
    out = pd.DataFrame({
        "barra": long["barra"].astype(str),
        "ts_utc": ts,
        "cmg_usd_mwh": _to_number(long["costo"]),
        "n_cuartos": pd.array([pd.NA] * len(long), dtype="Int64"),
        "version": long["version"].astype(str),
        "fuente": "web",
        "descargado_el": datetime.fromtimestamp(Path(path).stat().st_mtime, UTC).isoformat(),
    }).dropna(subset=["ts_utc"])
    out["ts_local_inicio"] = out["ts_utc"].dt.tz_convert(TZ_LOCAL)
    return out[HOURLY_COLS].sort_values(["barra", "ts_utc"]).reset_index(drop=True)


# --------------------------------------------------------------------------------------------
# Historia horaria
# --------------------------------------------------------------------------------------------


def compare_equal_priority(hist: pd.DataFrame, a: str = "cen_def", b: str = "v2",
                           tol: float = DEF_V2_TOL) -> pd.DataFrame:
    """Horas (barra, ts_utc) donde `a` y `b` (misma prioridad) difieren en más de `tol`."""
    x = hist.loc[hist["fuente"] == a, ["barra", "ts_utc", "cmg_usd_mwh"]]
    y = hist.loc[hist["fuente"] == b, ["barra", "ts_utc", "cmg_usd_mwh"]]
    m = x.merge(y, on=["barra", "ts_utc"], suffixes=(f"_{a}", f"_{b}"))
    m["dif"] = (m[f"cmg_usd_mwh_{a}"] - m[f"cmg_usd_mwh_{b}"]).abs()
    return m[m["dif"] > tol]


def build_history(web_dir: Path = RAW_WEB_DIR, interim_dir: Path = INTERIM_DIR,
                  out_path: Path | None = None, v2_dir: Path | None = None,
                  cne_path: Path | None = None, def_dir: Path | None = None) -> pd.DataFrame:
    """Une exportaciones web, v4 (real y en línea), CEN Definitivo mensual, v2 y CNE en
    `cmg_hourly.parquet`.

    Prioridad por (barra, ts_utc): `FUENTE_PRIORIDAD` (web > v4 real > CEN Definitivo = v2 >
    v4 en línea > CNE). Entre `cen_def` y v2 gana `cen_def` y, si difieren, se avisa. Solo une
    y ordena: no calcula estadísticas de precios.
    """
    out_path = Path(out_path or Path(interim_dir) / "cmg_hourly.parquet")
    parts: list[pd.DataFrame] = []
    web_dir = Path(web_dir)
    if web_dir.exists():
        for f in sorted(web_dir.iterdir()):
            if f.suffix.lower() in {".xls", ".xlsx", ".tsv", ".csv", ".txt"}:
                try:
                    parts.append(parse_web_export(f))
                    log.info("web: %s", f.name)
                except (ValueError, RuntimeError) as exc:
                    log.error("no pude leer %s: %s", f.name, exc)
    for res in RESOURCES:
        for f in sorted((Path(interim_dir) / f"cmg_{res}" / "hourly").glob("*.parquet")):
            parts.append(pd.read_parquet(f))
    from energia.ingest import cmg_v2  # import local: cmg_v2 importa este módulo

    v2 = cmg_v2.load_hourly(Path(v2_dir) if v2_dir else Path(interim_dir) / "cmg_v2")
    if not v2.empty:
        log.info("v2: %d filas horarias", len(v2))
        parts.append(v2)
    from energia.ingest import cmg_def

    cdef = cmg_def.load_hourly(Path(def_dir) if def_dir else Path(interim_dir) / "cmg_def")
    if not cdef.empty:
        log.info("CEN Definitivo: %d filas horarias", len(cdef))
        parts.append(cdef)
    cne = Path(cne_path) if cne_path else Path(interim_dir) / CNE_PATH.name
    if cne.exists():
        parts.append(pd.read_parquet(cne))
    parts = [p for p in parts if not p.empty]
    if not parts:
        hist = pd.DataFrame(columns=HOURLY_COLS)
    else:
        hist = pd.concat(parts, ignore_index=True)
        hist["ts_utc"] = pd.to_datetime(hist["ts_utc"], utc=True)
        difs = compare_equal_priority(hist)
        if not difs.empty:
            log.warning("CEN Definitivo y v2 difieren en %d horas (máx %.4f USD/MWh; ej. %s %s)",
                        len(difs), difs["dif"].max(), difs.iloc[0]["barra"],
                        difs.iloc[0]["ts_utc"])
        hist["_p"] = hist["fuente"].map(FUENTE_PRIORIDAD).fillna(9)
        # Empate cen_def/v2 (misma prioridad): desempata `_q` a favor de cen_def.
        hist["_q"] = (hist["fuente"] != "cen_def").astype(int)
        hist = (hist.sort_values(["barra", "ts_utc", "_p", "_q"], kind="stable")
                .drop_duplicates(["barra", "ts_utc"], keep="first").drop(columns=["_p", "_q"]))
        hist["ts_local_inicio"] = hist["ts_utc"].dt.tz_convert(TZ_LOCAL)
        hist["n_cuartos"] = hist["n_cuartos"].astype("Int64")
        hist = hist[HOURLY_COLS].reset_index(drop=True)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    hist.to_parquet(out_path, index=False)
    return hist


# --------------------------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--resource", choices=sorted(RESOURCES), default="online")
    ap.add_argument("--date", help="AAAA-MM-DD (por defecto: ayer)")
    ap.add_argument("--no-download", action="store_true", help="solo reprocesa la caché")
    ap.add_argument("--build-history", action="store_true",
                    help="une exportaciones web + v4 en data/interim/bess/cmg_hourly.parquet")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if args.build_history:
        hist = build_history()
        log.info("historia: %d filas, %d barras → %s", len(hist), hist["barra"].nunique(),
                 HISTORY_PATH)
        return 0
    day = date.fromisoformat(args.date) if args.date else date.today() - timedelta(days=1)
    q = build_day(args.resource, day, download=not args.no_download)
    cnt = check_complete(q, day)
    log.info("%s %s: %d cuartos; por barra: %s", args.resource, day, len(q), cnt)
    return 0 if all(v >= 92 for v in cnt.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
