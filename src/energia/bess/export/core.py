"""Piezas comunes del exportador: cabecera `meta`, guardas de publicación y matrices diarias."""

from __future__ import annotations

import json
import math
from collections.abc import Iterable
from datetime import date, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from energia.bess import split
from energia.bess.contracts import TZ
from energia.bess.strategies import daily_profiles

SCHEMA_VERSION = 1

# Precisión de cada cifra (la web formatea; aquí solo se evita ruido numérico).
PRICE_DEC = 2  # USD/MWh
POWER_DEC = 3  # MW
SOC_DEC = 4  # fracción 0–1
USD_DEC = 2  # USD del día
PER_MW_DEC = 1  # USD/MW y USD/MW-año (grilla, acumulados)


class PublicationError(ValueError):
    """Se intentó publicar algo que las reglas del exportador no permiten."""


def make_meta(
    *,
    synthetic: bool,
    audit_report: str | Path | None = None,
    source_commit: str | None = None,
    generated_at: datetime | None = None,
) -> dict[str, Any]:
    """Cabecera `Meta` del contrato.

    `audited` es `True` solo si `audit_report` apunta a un archivo existente; si se pasa una
    ruta que no existe, falla (nunca se marca auditado "por si acaso").
    """
    audited = False
    if audit_report is not None:
        p = Path(audit_report)
        if not p.is_file():
            raise PublicationError(f"el informe de auditoría {p} no existe")
        audited = True
    ts = generated_at or datetime.now(TZ)
    if ts.tzinfo is None:
        raise ValueError("generated_at debe tener zona horaria")
    return {
        "schema_version": SCHEMA_VERSION,
        "synthetic": bool(synthetic),
        "audited": audited,
        "generated_at": ts.isoformat(timespec="seconds"),
        "source_commit": source_commit,
    }


def publishable(meta: dict[str, Any]) -> bool:
    """Cifras con frase (titular, respuestas): solo auditadas y no sintéticas."""
    return bool(meta["audited"]) and not bool(meta["synthetic"])


def as_date(d: date | datetime | str) -> date:
    if isinstance(d, datetime):
        return d.date()
    if isinstance(d, date):
        return d
    return date.fromisoformat(str(d)[:10])


def check_days(days: Iterable[date]) -> list[date]:
    """Llama a `split.check_price_stats_day` por cada día; falla con el primero protegido."""
    out = [as_date(d) for d in days]
    for d in out:
        split.check_price_stats_day(d)
    return out


def day_matrix(series: pd.Series, first: date, last: date) -> tuple[list[date], np.ndarray]:
    """Matriz (días × 24) por hora local, como la consume la web (bloques de 24 valores).

    Misma regla que `strategies.daily_profiles`: la hora repetida del día de 25 h se promedia y
    la faltante del de 23 h se rellena con la vecina. Exige todos los días de `first` a `last`.
    """
    expected = list(pd.date_range(first, last, freq="D").date)
    check_days(expected)
    days, mat = daily_profiles(series.astype(float).sort_index(), first, last)
    if days != expected:
        missing = sorted(set(expected) - set(days))
        raise ValueError(f"faltan días en la serie: {missing[:5]}…")
    if not np.all(np.isfinite(mat)):
        raise ValueError("la serie tiene valores no finitos")
    return days, mat


def rnd(x: float, dec: int) -> float:
    v = round(float(x), dec)
    if not math.isfinite(v):
        raise ValueError("cifra no finita")
    return v + 0.0  # −0.0 → 0.0


def rnd_list(xs: Iterable[float], dec: int) -> list[float]:
    return [rnd(x, dec) for x in xs]


def write_json(out_dir: Path, rel: str, obj: dict[str, Any]) -> Path:
    p = Path(out_dir) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return p
