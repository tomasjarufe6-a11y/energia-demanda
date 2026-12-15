"""Exportador de `/baterias/`: escribe los JSON de `web/public/data/bess/` (PLAN.md, C.8).

Contrato: `web/src/lib/bess-contracts.ts`. Reglas de publicación y la decisión sobre los precios
derivados: `README.md` de esta carpeta.

CLI: `uv run python -m energia.bess.export --synthetic [--audit-report RUTA]`.
"""

from energia.bess.export.core import (
    PublicationError,
    check_days,
    day_matrix,
    make_meta,
    publishable,
)
from energia.bess.export.files import (
    MAX_SHOWN_DAYS,
    battery_params,
    check_bundle,
    export_cumulative,
    export_days,
    export_grid,
    export_index,
    export_prices,
    export_questions,
    export_registry,
    mini_chart,
    pick_jumps,
    write_bundle,
)
from energia.bess.export.grid import AXES, compute_grid, compute_grids, per_year, run_period

__all__ = [
    "AXES",
    "MAX_SHOWN_DAYS",
    "PublicationError",
    "battery_params",
    "check_bundle",
    "check_days",
    "compute_grid",
    "compute_grids",
    "day_matrix",
    "export_cumulative",
    "export_days",
    "export_grid",
    "export_index",
    "export_prices",
    "export_questions",
    "export_registry",
    "make_meta",
    "mini_chart",
    "per_year",
    "pick_jumps",
    "publishable",
    "run_period",
    "write_bundle",
]
