"""Serie horaria de una barra para la corrida confirmatoria, con la regla de horas faltantes.

Regla (C01, adenda 5, fijada antes de abrir): una hora local faltante **aislada** (vecinas con
precio) se rellena con el promedio de la hora anterior y la siguiente; un hueco de 2 o más horas
seguidas hace fallar el recorte. La regla es ciega al resultado y se aplica igual a todas las
estrategias (la serie es una sola). Las horas imputadas se registran.
"""

from __future__ import annotations

from datetime import date

import pandas as pd

from energia.bess.contracts import day_index


class GapError(ValueError):
    """Hueco de 2 o más horas seguidas: no se imputa."""


def fill_isolated_hours(s: pd.Series, start: date, end: date) -> tuple[pd.Series, list[str]]:
    """Reindexa a todas las horas locales de [start, end] y rellena las faltantes aisladas."""
    want = day_index(start, (end - start).days + 1)
    s = s[~s.index.duplicated(keep="last")].astype(float)
    full = s.reindex(want)
    miss = full.isna().to_numpy()
    for i in range(len(full)):
        if miss[i] and ((i > 0 and miss[i - 1]) or (i + 1 < len(full) and miss[i + 1])):
            raise GapError(f"hueco de ≥ 2 horas desde {full.index[i]}")
        if miss[i] and (i == 0 or i + 1 == len(full)):
            raise GapError(f"hora faltante en el borde: {full.index[i]}")
    imputed = [str(t) for t in full.index[miss]]
    for i in range(len(full)):
        if miss[i]:
            full.iloc[i] = 0.5 * (full.iloc[i - 1] + full.iloc[i + 1])
    return full, imputed
