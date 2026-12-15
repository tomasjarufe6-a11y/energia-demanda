"""Cliente HTTP con caché en disco, ritmo mínimo global, reintentos y clave enmascarada.

La clave del Coordinador (`COORDINADOR_KEY`) solo viaja en la query string de la
solicitud. Nunca se escribe en caché, `.meta.json`, logs ni excepciones.
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import requests

log = logging.getLogger(__name__)

KEY_ENV = "COORDINADOR_KEY"
KEY_PARAM = "user_key"
RETRY_STATUS = {403, 429, 502, 503, 504}
MAX_ATTEMPTS = 5
TIMEOUT_S = (10, 120)
_MASK = "***"

_last_call = 0.0


class FetchError(RuntimeError):
    """Error de descarga. El mensaje nunca contiene la clave."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


def get_key() -> str:
    """Lee la clave de os.environ o, en Windows, del registro HKCU\\Environment."""
    key = os.environ.get(KEY_ENV)
    if not key and os.name == "nt":
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                key = winreg.QueryValueEx(k, KEY_ENV)[0]
        except OSError:
            key = None
    if not key:
        raise FetchError(f"Falta la variable de entorno {KEY_ENV}")
    return key.strip()


def mask(text: object, key: str | None = None) -> str:
    """Quita la clave (valor exacto y cualquier `user_key=...`) de un texto."""
    s = str(text)
    if key:
        s = s.replace(key, _MASK)
    return re.sub(rf"({KEY_PARAM}=)[^&\s'\"]+", rf"\1{_MASK}", s)


def _wait(min_interval_s: float) -> None:
    global _last_call
    delta = time.monotonic() - _last_call
    if delta < min_interval_s:
        time.sleep(min_interval_s - delta)
    _last_call = time.monotonic()


def _meta_path(cache_path: Path) -> Path:
    return cache_path.with_name(cache_path.name + ".meta.json")


def fetch(
    url: str,
    params: dict[str, Any] | None,
    cache_path: str | Path,
    min_interval_s: float = 3.5,
    *,
    key: str | None = None,
    refresh: bool = False,
) -> Any:
    """GET con caché. Devuelve el JSON parseado; lanza FetchError si no es 200.

    Solo se cachean respuestas 200. `params` no debe incluir la clave: se agrega aquí.
    """
    cache_path = Path(cache_path)
    if cache_path.exists() and not refresh:
        return json.loads(cache_path.read_text(encoding="utf-8"))

    key = key or get_key()
    clean = {k: v for k, v in (params or {}).items() if k != KEY_PARAM}
    full = {**clean, KEY_PARAM: key}
    status: int | None = None
    last_err = ""
    for attempt in range(MAX_ATTEMPTS):
        _wait(min_interval_s)
        try:
            resp = requests.get(url, params=full, timeout=TIMEOUT_S)
            status = resp.status_code
        except requests.RequestException as exc:
            status = None
            last_err = f"{type(exc).__name__}: {mask(exc, key)}"
        else:
            if status == 200:
                try:
                    data = resp.json()
                except ValueError:
                    raise FetchError(f"Respuesta no JSON en {url}", status) from None
                cache_path.parent.mkdir(parents=True, exist_ok=True)
                # La API v2 repite la query (con la clave) en `next`/`previous`: se enmascara antes de guardar.
                cache_path.write_text(mask(json.dumps(data), key), encoding="utf-8")
                meta = {
                    "descargado_el": datetime.now(UTC).isoformat(),
                    "url": url,
                    "params": clean,
                    "status": status,
                }
                _meta_path(cache_path).write_text(
                    mask(json.dumps(meta, ensure_ascii=False), key), encoding="utf-8"
                )
                return data
            last_err = f"HTTP {status}"
            if status not in RETRY_STATUS:
                raise FetchError(f"{last_err} en {url}", status)
        if attempt < MAX_ATTEMPTS - 1:
            backoff = min(2.0 * 2**attempt, 60.0)
            if status == 429:
                backoff = max(backoff, 10.0)
            log.warning("reintento %d en %s (%s)", attempt + 1, url, last_err)
            time.sleep(backoff)
    raise FetchError(f"Falló tras {MAX_ATTEMPTS} intentos en {url}: {last_err}", status)
