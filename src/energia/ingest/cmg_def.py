"""CMg real horario 2018-01 → 2024-07 desde los archivos mensuales "Costo Marginal Definitivo"
del CEN (Transferencias Económicas → Costos Marginales de Energía), solo 8 barras.

Ver `docs/investigacion/bess/09-cmg-historico-rapido.md`. Resumen:

- Un ZIP público por mes (170–280 MB) cuyo enlace hay que sacar de la página de cada año (y su
  `?page=2`): los nombres no son regulares (`old-docs/2018/04/cmg1801_def-2.zip`,
  `uploads/2020/09/cmg_2008_def.zip`, …).
- El servidor acepta `Range`: se lee el directorio del ZIP y se extrae **solo** el
  `cmg*.xlsm` (24–54 MB comprimido). En 2020 el xlsm viene dentro de otro ZIP guardado sin
  comprimir: se calcula su offset y se repite.
- Hoja `CMG Barras`: bloques de 7 columnas (`Mes`, `Día`, `Hora` 1–24, `Barra`,
  `CMg [mills/kWh]`, `USD`, `CMg[$/KWh]`) repetidos cada 9 columnas. Hay que apilarlos todos.
- Coincide con la API v2 (diferencia 0,0): v2 publica la versión "def".

Salida por mes: `data/interim/bess/cmg_def/AAAA-MM.parquet` con las columnas de un día de
`cmg_v2` (barra, id_barra, fecha, hora, cmg_usd_mwh, cmg_clp_kwh) más `tc_clp_usd` y `fuente`
("cen_def"). El xlsm se borra al terminar; queda su `.meta.json` (URL, tamaño, sha256,
`descargado_el`) para poder re-bajarlo y verificarlo.

Uso (reanudable; salta los meses listos):
    uv run python -m energia.ingest.cmg_def --start 2018-01 --end 2024-07 --workers 4
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import logging
import re
import struct
import time
import unicodedata
import zipfile
import zlib
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import UTC, date, datetime
from pathlib import Path

import pandas as pd
import requests

from energia.ingest.cmg import BARRAS, HOURLY_COLS

log = logging.getLogger(__name__)

INDEX_URL = ("https://www.coordinador.cl/mercados/documentos/transferencias-economicas/"
             "costos-marginales-de-energia/{year}-costos-marginales-de-energia/")
RAW_DIR = Path("data/raw/coordinador/cmg_def")
OUT_DIR = Path("data/interim/bess/cmg_def")
LOG_PATH = Path("data/raw/coordinador/_run_cmg_def.log")
LINKS_FILE = "_enlaces.json"
FUENTE = "cen_def"
VERSION = "DEF (CEN mensual)"
FIRST, LAST = "2018-01", "2024-07"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0 Safari/537.36")
TIMEOUT_S = 60
MAX_ATTEMPTS = 5
SHEET = "CMG Barras"
BLOCK_COLS = ["mes", "dia", "hora", "barra", "cmg_usd_mwh", "tc_clp_usd", "cmg_clp_kwh"]
MONTH_COLS = ["barra", "id_barra", "fecha", "hora", "cmg_usd_mwh", "cmg_clp_kwh", "tc_clp_usd",
              "fuente"]
MESES = {m: i for i, m in enumerate(
    ["ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO", "JULIO", "AGOSTO", "SEPTIEMBRE",
     "OCTUBRE", "NOVIEMBRE", "DICIEMBRE"], start=1)}
MESES["SETIEMBRE"] = 9


# --------------------------------------------------------------------------------------------
# HTTP
# --------------------------------------------------------------------------------------------


def _session() -> requests.Session:
    s = requests.Session()
    s.headers["User-Agent"] = UA
    return s


def _get(session: requests.Session, url: str, *, headers: dict | None = None,
         stream: bool = False) -> requests.Response:
    last = ""
    for attempt in range(MAX_ATTEMPTS):
        try:
            r = session.get(url, headers=headers, timeout=TIMEOUT_S, stream=stream)
            if r.status_code in (200, 206):
                return r
            last = f"HTTP {r.status_code}"
            if r.status_code not in (403, 408, 429, 500, 502, 503, 504):
                break
        except requests.RequestException as exc:
            last = f"{type(exc).__name__}: {exc}"
        wait = min(5.0 * 2 ** attempt, 60.0)
        log.warning("reintento %d de %s (%s); espero %.0f s", attempt + 1, url, last, wait)
        time.sleep(wait)
    raise RuntimeError(f"falló {url}: {last}")


class RangeFile(io.RawIOBase):
    """Archivo de solo lectura sobre HTTP `Range`, desde `base` y de largo `length`. Guarda en
    memoria los bloques leídos: sirve para que `zipfile` lea el directorio (pocos KB)."""

    BLOCK = 1 << 16

    def __init__(self, session: requests.Session, url: str, base: int = 0,
                 length: int | None = None):
        self.session, self.url, self.base = session, url, base
        if length is None:
            r = _get(session, url, headers={"Range": "bytes=0-0"})
            m = re.search(r"/(\d+)$", r.headers.get("Content-Range", ""))
            if not m:
                raise RuntimeError(f"{url}: el servidor no acepta Range")
            length = int(m.group(1)) - base
        self.length = length
        self.pos = 0
        self.cache: dict[int, bytes] = {}

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.pos

    def seek(self, offset: int, whence: int = 0) -> int:
        self.pos = {0: offset, 1: self.pos + offset, 2: self.length + offset}[whence]
        return self.pos

    def _block(self, k: int) -> bytes:
        if k not in self.cache:
            a = self.base + k * self.BLOCK
            b = min(self.base + (k + 1) * self.BLOCK, self.base + self.length) - 1
            self.cache[k] = _get(self.session, self.url,
                                 headers={"Range": f"bytes={a}-{b}"}).content
        return self.cache[k]

    def read(self, n: int = -1) -> bytes:
        if n is None or n < 0:
            n = self.length - self.pos
        n = max(0, min(n, self.length - self.pos))
        out = bytearray()
        while len(out) < n:
            k, off = divmod(self.pos, self.BLOCK)
            chunk = self._block(k)[off:off + n - len(out)]
            if not chunk:
                break
            out += chunk
            self.pos += len(chunk)
        return bytes(out)

    def readinto(self, b) -> int:
        data = self.read(len(b))
        b[:len(data)] = data
        return len(data)


def _data_start(f: RangeFile, info: zipfile.ZipInfo) -> int:
    """Offset (relativo a `f`) donde empiezan los datos del miembro, leyendo la cabecera
    local (su campo extra puede diferir del del directorio central)."""
    f.seek(info.header_offset)
    head = f.read(30)
    if head[:4] != b"PK\x03\x04":
        raise RuntimeError("cabecera local inválida")
    n, e = struct.unpack("<HH", head[26:30])
    return info.header_offset + 30 + n + e


def pick_member(names: list[str]) -> str | None:
    """El `cmg*.xlsm` útil (prefiere `_def`); si no hay, un `.zip` interno (caso 2020)."""
    xl = [n for n in names if n.lower().endswith(".xlsm")
          and Path(n).name.lower().startswith("cmg")]
    if xl:
        return sorted(xl, key=lambda n: ("def" not in n.lower(), len(n)))[0]
    zz = [n for n in names if n.lower().endswith(".zip") and "cmg" in Path(n).name.lower()]
    return sorted(zz, key=lambda n: ("def" not in n.lower(), len(n)))[0] if zz else None


def extract_member(session: requests.Session, url: str, dest: Path) -> dict:
    """Extrae por `Range` solo el xlsm del ZIP remoto en `dest`. Devuelve metadatos."""
    f = RangeFile(session, url)
    zip_size = f.length
    path_in_zip: list[str] = []
    for _ in range(3):  # ZIP dentro de ZIP (2020): a lo más un nivel en la práctica
        zf = zipfile.ZipFile(f)
        name = pick_member(zf.namelist())
        if name is None:
            raise RuntimeError(f"{url}: no hay cmg*.xlsm en {zf.namelist()}")
        info = zf.getinfo(name)
        path_in_zip.append(name)
        start = _data_start(f, info)
        if name.lower().endswith(".zip"):
            if info.compress_type != zipfile.ZIP_STORED:
                raise RuntimeError(f"{url}: ZIP interno comprimido ({info.compress_type})")
            f = RangeFile(session, url, base=f.base + start, length=info.compress_size)
            continue
        a = f.base + start
        b = a + info.compress_size - 1
        tmp = dest.with_name(dest.name + ".part")
        dest.parent.mkdir(parents=True, exist_ok=True)
        for attempt in range(MAX_ATTEMPTS):
            try:
                _stream(session, url, a, b, info, tmp)
                break
            except (requests.RequestException, RuntimeError, zlib.error) as exc:
                if attempt == MAX_ATTEMPTS - 1:
                    raise
                log.warning("reintento %d de %s (%s)", attempt + 1, name, exc)
                time.sleep(min(5.0 * 2 ** attempt, 60.0))
        tmp.replace(dest)
        return {"url": url, "zip_bytes": zip_size, "miembro": "/".join(path_in_zip),
                "comprimido_bytes": info.compress_size, "tamano_bytes": info.file_size}
    raise RuntimeError(f"{url}: demasiados niveles de ZIP")


def _stream(session: requests.Session, url: str, a: int, b: int, info: zipfile.ZipInfo,
            tmp: Path) -> None:
    r = _get(session, url, headers={"Range": f"bytes={a}-{b}"}, stream=True)
    if r.status_code != 206:
        raise RuntimeError(f"esperaba 206 y llegó {r.status_code}")
    dec = zlib.decompressobj(-15) if info.compress_type == zipfile.ZIP_DEFLATED else None
    if info.compress_type not in (zipfile.ZIP_DEFLATED, zipfile.ZIP_STORED):
        raise RuntimeError(f"compresión no soportada: {info.compress_type}")
    crc, size = 0, 0
    with tmp.open("wb") as out:
        for chunk in r.iter_content(1 << 20):
            data = dec.decompress(chunk) if dec else chunk
            crc, size = zlib.crc32(data, crc), size + len(data)
            out.write(data)
        if dec:
            data = dec.flush()
            crc, size = zlib.crc32(data, crc), size + len(data)
            out.write(data)
    if size != info.file_size or crc != info.CRC:
        raise RuntimeError(f"tamaño/CRC no calzan ({size} vs {info.file_size})")


# --------------------------------------------------------------------------------------------
# Enlaces
# --------------------------------------------------------------------------------------------


def _norm(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().upper()


_TITLE_RE = re.compile(r'informes-estudio-Titulo"\s+title="([^"]+)"')
_HREF_RE = re.compile(r'href="([^"]+\.zip)"', re.I)
_FILE_RE = re.compile(r"cmg_?(\d{2})(\d{2})_def", re.I)


def parse_index(html: str) -> dict[str, str]:
    """Página de un año → {"AAAA-MM": url del ZIP "Costo Marginal Definitivo"}.

    Cada documento es un título (`informes-estudio-Titulo`) seguido de su enlace. Se aceptan
    títulos "Costo Marginal Definitivo <Mes> <Año>"; si el título no trae el mes (hay casos),
    se usa el nombre del archivo (`cmgAAMM_def`, `cmg_AAMM_def`)."""
    out: dict[str, str] = {}
    titles = list(_TITLE_RE.finditer(html))
    for i, m in enumerate(titles):
        end = titles[i + 1].start() if i + 1 < len(titles) else len(html)
        href = _HREF_RE.search(html, m.end(), end)
        title = _norm(m.group(1))
        if not href or "DEFINITIVO" not in title or "RELIQ" in title:
            continue
        url = href.group(1)
        key = None
        tm = re.search(r"(" + "|".join(MESES) + r")\D*(\d{4})", title)
        if tm:
            key = f"{tm.group(2)}-{MESES[tm.group(1)]:02d}"
        else:
            fm = _FILE_RE.search(url.rsplit("/", 1)[-1])
            if fm:
                key = f"20{fm.group(1)}-{fm.group(2)}"
        if key and "_def" in url.lower() and key not in out:
            out[key] = url
    return out


def discover_links(years: list[int], raw_dir: Path = RAW_DIR, refresh: bool = False,
                   session: requests.Session | None = None) -> dict[str, str]:
    """Enlaces de todos los años pedidos (página 1 y `?page=2`), con caché en `_enlaces.json`."""
    cache = Path(raw_dir) / LINKS_FILE
    links: dict[str, str] = {}
    if cache.exists() and not refresh:
        links = json.loads(cache.read_text(encoding="utf-8"))["enlaces"]
        if all(any(k.startswith(f"{y}-") for k in links) for y in years):
            return links
    session = session or _session()
    for y in years:
        for suffix in ("", "?page=2", "?page=3"):
            try:
                html = _get(session, INDEX_URL.format(year=y) + suffix).text
            except RuntimeError as exc:
                log.warning("página %d%s: %s", y, suffix, exc)
                continue
            for k, v in parse_index(html).items():
                links.setdefault(k, v)
            time.sleep(2.0)
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({"descargado_el": datetime.now(UTC).isoformat(),
                                 "enlaces": dict(sorted(links.items()))}, indent=1),
                     encoding="utf-8")
    return links


# --------------------------------------------------------------------------------------------
# Parser de `CMG Barras`
# --------------------------------------------------------------------------------------------


def _is_mes(v: object) -> bool:
    return isinstance(v, str) and _norm(v).strip() == "MES"


def find_blocks(header: tuple) -> list[int]:
    """Columnas donde empieza un bloque de 7 (encabezado `Mes`)."""
    return [i for i, v in enumerate(header) if _is_mes(v)]


def parse_rows(rows, barras: set[str] | None = None) -> pd.DataFrame:
    """Filas de la hoja (tuplas de valores) → tabla larga de las barras pedidas.

    Busca la fila de encabezado (la primera con `Mes`) y apila todos los bloques de 7
    columnas. Filtra por nombre de barra mientras recorre (la hoja tiene ~1 M filas)."""
    barras = set(BARRAS) if barras is None else barras
    starts: list[int] | None = None
    recs: list[tuple] = []
    for row in rows:
        if starts is None:
            if row and any(_is_mes(v) for v in row):
                starts = find_blocks(row)
            continue
        n = len(row)
        for c in starts:
            if c + 6 < n:
                b = row[c + 3]
                if b in barras:
                    recs.append(row[c:c + 7])
    if starts is None:
        raise ValueError(f"hoja sin encabezado `Mes` ({SHEET})")
    df = pd.DataFrame(recs, columns=BLOCK_COLS)
    return _tidy(df)


def _tidy(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=MONTH_COLS)
    mes = pd.to_numeric(df["mes"], errors="coerce").astype("Int64").astype(str)
    dia = pd.to_numeric(df["dia"], errors="coerce").astype(int)
    fecha = pd.to_datetime(mes + dia.map("{:02d}".format), format="%Y%m%d").dt.strftime(
        "%Y-%m-%d")
    ids = {k: v["id_info"] for k, v in BARRAS.items()}
    out = pd.DataFrame({
        "barra": df["barra"].astype(str),
        "id_barra": df["barra"].map(ids).astype(int),
        "fecha": fecha,
        "hora": pd.to_numeric(df["hora"], errors="coerce").astype(int),
        "cmg_usd_mwh": pd.to_numeric(df["cmg_usd_mwh"], errors="coerce"),
        "cmg_clp_kwh": pd.to_numeric(df["cmg_clp_kwh"], errors="coerce"),
        "tc_clp_usd": pd.to_numeric(df["tc_clp_usd"], errors="coerce"),
        "fuente": FUENTE,
    })
    out = out.drop_duplicates(["barra", "fecha", "hora"])
    return out.sort_values(["barra", "fecha", "hora"]).reset_index(drop=True)[MONTH_COLS]


_CELL_RE = re.compile(rb'<c r="([A-Z]+)\d+"([^>]*?)(?:/>|>(.*?)</c>)', re.S)
_V_RE = re.compile(rb"<v>(.*?)</v>", re.S)
_T_RE = re.compile(rb'\bt="(\w+)"')
_IS_RE = re.compile(rb"<t[^>]*>(.*?)</t>", re.S)
CHUNK = 32 << 20


def _col_index(letters: bytes) -> int:
    n = 0
    for ch in letters:
        n = n * 26 + ch - 64
    return n - 1


def _xml_text(b: bytes) -> str:
    from html import unescape

    return unescape(b.decode("utf-8"))


def _shared_strings(z: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in z.namelist():
        return []
    raw = z.read("xl/sharedStrings.xml")
    out = []
    for si in re.finditer(rb"<si>(.*?)</si>", raw, re.S):
        out.append("".join(_xml_text(t) for t in _IS_RE.findall(si.group(1))))
    return out


def _sheet_path(z: zipfile.ZipFile, sheet: str) -> str:
    wb = z.read("xl/workbook.xml")
    rels = z.read("xl/_rels/workbook.xml.rels")
    for m in re.finditer(rb'<sheet [^>]*?name="([^"]+)"[^>]*?r:id="([^"]+)"', wb):
        if _norm(_xml_text(m.group(1))).strip() == _norm(sheet):
            rid = m.group(2)
            rel = re.search(rb'<Relationship [^>]*?Id="' + re.escape(rid) + rb'"[^>]*?/>', rels)
            target = re.search(rb'Target="([^"]+)"', rel.group(0)).group(1).decode()
            target = target.lstrip("/")
            return target if target.startswith("xl/") else "xl/" + target
    raise ValueError(f"no hay hoja {sheet}")


def _row_values(row: bytes, sst: list[str]) -> dict[int, object]:
    vals: dict[int, object] = {}
    for m in _CELL_RE.finditer(row):
        inner = m.group(3)
        if not inner:
            continue
        t = _T_RE.search(m.group(2))
        typ = t.group(1) if t else b"n"
        if typ == b"inlineStr":
            vals[_col_index(m.group(1))] = "".join(_xml_text(x) for x in _IS_RE.findall(inner))
            continue
        v = _V_RE.search(inner)
        if not v:
            continue
        raw = v.group(1)
        if typ == b"s":
            vals[_col_index(m.group(1))] = sst[int(raw)]
        elif typ in (b"str", b"e"):
            vals[_col_index(m.group(1))] = _xml_text(raw)
        else:
            try:
                vals[_col_index(m.group(1))] = float(raw)
            except ValueError:
                vals[_col_index(m.group(1))] = _xml_text(raw)
    return vals


def _as_tuple(vals: dict[int, object]) -> tuple:
    if not vals:
        return ()
    out = [None] * (max(vals) + 1)
    for k, v in vals.items():
        out[k] = v
    return tuple(out)


def iter_target_rows(path: Path, sheet: str = SHEET, barras: set[str] | None = None):
    """Lector rápido del XML de la hoja (≈ 10× openpyxl): entrega la fila de encabezado y
    solo las filas que contienen alguna de las barras pedidas, como tuplas de valores.

    Busca el índice de cada barra en `sharedStrings` y recorre el XML por trozos cortados en
    `</row>`, mirando solo las filas donde aparece `<v>índice</v>` en una celda de texto."""
    barras = set(BARRAS) if barras is None else barras
    with zipfile.ZipFile(path) as z:
        sst = _shared_strings(z)
        idx = [str(i).encode() for i, s in enumerate(sst) if s in barras]
        alts = [rb't="s"><v>(?:' + b"|".join(idx) + rb")</v>"] if idx else []
        # Texto en línea (`inlineStr`, como lo escribe openpyxl): se busca el nombre.
        alts.append(rb"<t>(?:" + b"|".join(re.escape(b.encode()) for b in sorted(barras))
                    + rb")</t>")
        hit = re.compile(b"|".join(alts))
        header_done = False
        with z.open(_sheet_path(z, sheet)) as f:
            buf = b""
            while True:
                data = f.read(CHUNK)
                buf += data
                cut = buf.rfind(b"</row>") + 6 if data else len(buf)
                if cut <= 5:
                    if not data:
                        break
                    continue
                part, buf = buf[:cut], buf[cut:]
                if not header_done:
                    for rm in re.finditer(rb"<row[ >].*?</row>", part, re.S):
                        row = _as_tuple(_row_values(rm.group(0), sst))
                        if any(_is_mes(v) for v in row):
                            header_done = True
                            yield row
                            break
                last = -1
                for m in hit.finditer(part):
                    a = part.rfind(b"<row", 0, m.start())
                    if a <= last:
                        continue
                    b = part.find(b"</row>", m.end()) + 6
                    last = a
                    yield _as_tuple(_row_values(part[a:b], sst))
                if not data:
                    break


def parse_xlsm(path: Path, engine: str = "fast") -> pd.DataFrame:
    """Hoja `CMG Barras` → tabla larga de las 8 barras. `engine="openpyxl"` es la referencia
    lenta (se usa en los tests para contrastar)."""
    if engine == "fast":
        return parse_rows(iter_target_rows(path))
    import openpyxl

    wb = openpyxl.load_workbook(path, read_only=True, data_only=True, keep_vba=False)
    try:
        name = next((s for s in wb.sheetnames if _norm(s).strip() == _norm(SHEET)), None)
        if name is None:
            raise ValueError(f"{path.name}: no hay hoja {SHEET} ({wb.sheetnames})")
        return parse_rows(wb[name].iter_rows(values_only=True))
    finally:
        wb.close()


# --------------------------------------------------------------------------------------------
# Un mes y corrida
# --------------------------------------------------------------------------------------------


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def month_done(month: str, out_dir: Path = OUT_DIR) -> bool:
    return (Path(out_dir) / f"{month}.parquet").exists()


def process_month(month: str, url: str, raw_dir: Path = RAW_DIR, out_dir: Path = OUT_DIR,
                  keep_xlsm: bool = False, session: requests.Session | None = None,
                  extractor=None, parser=None) -> dict:
    """Baja (o reutiliza) el xlsm de `month`, escribe el parquet y borra el xlsm."""
    raw_dir, out_dir = Path(raw_dir), Path(out_dir)
    xlsm = raw_dir / f"{month}.xlsm"
    meta_p = raw_dir / f"{month}.xlsm.meta.json"
    t0 = time.monotonic()
    if not xlsm.exists():
        meta = (extractor or extract_member)(session or _session(), url, xlsm)
        meta.update({"sha256": _sha256(xlsm), "descargado_el": datetime.now(UTC).isoformat()})
        meta_p.write_text(json.dumps(meta, indent=1), encoding="utf-8")
    t1 = time.monotonic()
    df = (parser or parse_xlsm)(xlsm)
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp = out_dir / f"{month}.parquet.part"
    df.to_parquet(tmp, index=False)
    tmp.replace(out_dir / f"{month}.parquet")
    t2 = time.monotonic()
    if not keep_xlsm:
        xlsm.unlink()
    horas = df.groupby("barra").size().to_dict() if not df.empty else {}
    return {"mes": month, "filas": len(df), "barras": len(horas),
            "horas_min": min(horas.values()) if horas else 0,
            "descarga_s": round(t1 - t0, 1), "lectura_s": round(t2 - t1, 1)}


def months_between(start: str, end: str) -> list[str]:
    return [str(p) for p in pd.period_range(start, end, freq="M")]


def _worker_init(log_path: str | None) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        filename=log_path, encoding="utf-8")


def _worker(month: str, url: str, raw_dir: str, out_dir: str) -> dict:
    try:
        return process_month(month, url, Path(raw_dir), Path(out_dir))
    except Exception as exc:  # noqa: BLE001 — se informa y se sigue con el resto
        return {"mes": month, "error": f"{type(exc).__name__}: {exc}"}


def run(start: str = FIRST, end: str = LAST, *, workers: int = 4, raw_dir: Path = RAW_DIR,
        out_dir: Path = OUT_DIR, log_path: Path | None = None) -> dict:
    """Procesa los meses pendientes de [start, end] con `workers` procesos. Reanudable."""
    months = months_between(start, end)
    todo = [m for m in months if not month_done(m, out_dir)]
    log.info("%d meses pedidos, %d pendientes", len(months), len(todo))
    if not todo:
        return {"hechos": 0, "errores": []}
    links = discover_links(sorted({int(m[:4]) for m in todo}), raw_dir)
    missing = [m for m in todo if m not in links]
    if missing:
        log.error("sin enlace Definitivo: %s", missing)
    jobs = [m for m in todo if m in links]
    done, errors = 0, []
    t0 = time.monotonic()
    with ProcessPoolExecutor(max_workers=max(1, min(workers, 4)), initializer=_worker_init,
                             initargs=(str(log_path) if log_path else None,)) as ex:
        futs = {ex.submit(_worker, m, links[m], str(raw_dir), str(out_dir)): m for m in jobs}
        for fut in as_completed(futs):
            res = fut.result()
            if "error" in res:
                errors.append(res)
                log.error("%s: %s", res["mes"], res["error"])
            else:
                done += 1
                log.info("listo %s (%d/%d, %.0f s): %s", res["mes"], done, len(jobs),
                         time.monotonic() - t0, res)
    return {"hechos": done, "errores": errors + [{"mes": m, "error": "sin enlace"}
                                                 for m in missing],
            "segundos": round(time.monotonic() - t0)}


# --------------------------------------------------------------------------------------------
# Horario normalizado y verificación
# --------------------------------------------------------------------------------------------


def load_hourly(out_dir: Path = OUT_DIR) -> pd.DataFrame:
    """Meses ya procesados → `HOURLY_COLS` (fuente "cen_def"), con la misma regla de horas
    que `cmg_v2.to_hourly` (hora que termina; en el día de 23 h con 24 horas, la hora 1 es la
    hora fantasma)."""
    from energia.ingest import cmg_v2

    files = sorted(Path(out_dir).glob("????-??.parquet"))
    if not files:
        return pd.DataFrame(columns=HOURLY_COLS)
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    stamp = datetime.fromtimestamp(max(f.stat().st_mtime for f in files), UTC).isoformat()
    out = cmg_v2.to_hourly(df, stamp)
    out["version"] = VERSION
    out["fuente"] = FUENTE
    return out


def compare_v2(out_dir: Path = OUT_DIR, v2_dir: Path | None = None) -> pd.DataFrame:
    """Diferencia por (barra, fecha, hora) contra los días de v2 ya bajados."""
    v2_dir = Path(v2_dir) if v2_dir else Path(out_dir).parent / "cmg_v2"
    v2_files = sorted(Path(v2_dir).glob("????-??-??.parquet"))
    if not v2_files:
        return pd.DataFrame()
    v2 = pd.concat([pd.read_parquet(f) for f in v2_files], ignore_index=True)
    months = sorted({str(f)[:7] for f in v2["fecha"].astype(str)})
    defs = [pd.read_parquet(p) for m in months
            if (p := Path(out_dir) / f"{m}.parquet").exists()]
    if not defs:
        return pd.DataFrame()
    d = pd.concat(defs, ignore_index=True)
    v2 = v2.assign(fecha=v2["fecha"].astype(str).str[:10])
    m = v2.merge(d, on=["barra", "fecha", "hora"], how="outer", suffixes=("_v2", "_def"),
                 indicator=True)
    m = m[m["fecha"].isin(set(v2["fecha"]))]
    m["dif_usd"] = (m["cmg_usd_mwh_def"] - m["cmg_usd_mwh_v2"]).abs()
    m["dif_clp"] = (m["cmg_clp_kwh_def"] - m["cmg_clp_kwh_v2"]).abs()
    return m


def check_integrity(df: pd.DataFrame) -> dict:
    """Horas 1–24/25 por (barra, día) y días faltantes en un mes procesado."""
    from energia.timeutil import local_day_hours_utc

    issues = []
    for (b, f), g in df.groupby(["barra", "fecha"]):
        n = len(local_day_hours_utc(date.fromisoformat(f)))
        hs = sorted(g["hora"].astype(int))
        if hs != list(range(1, len(hs) + 1)) or len(hs) not in (n, 24):
            issues.append((b, f, n, len(hs), hs[0], hs[-1]))
    return {"problemas": issues, "nan": int(df["cmg_usd_mwh"].isna().sum())}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="CMg Definitivo mensual del CEN (8 barras)")
    ap.add_argument("--start", default=FIRST)
    ap.add_argument("--end", default=LAST)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--log", default=str(LOG_PATH))
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.FileHandler(args.log, encoding="utf-8"),
                                  logging.StreamHandler()])
    res = run(args.start, args.end, workers=args.workers, log_path=Path(args.log))
    log.info("fin: %s", res)
    return 1 if res["errores"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
