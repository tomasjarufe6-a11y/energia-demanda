"""Constancia de C01 antes de abrir: tests de tests/bess en verde y techo HiGHS = YALPS.

1. Corre `pytest -q tests/bess -m "not slow"`.
2. Elige 30 días al azar (semilla 20261215) del período de desarrollo de Crucero 220
   (`crucero_dev.parquet`, ≤ 2024-12-31), resuelve el techo diario (s = 0, terminal libre) con
   Pyomo + HiGHS y con YALPS (`web/scripts/yalps-days.mjs`) y compara los márgenes.
3. Exige que `src/` no tenga cambios sin commit y escribe `reports/bess/C01_constancia.json` con
   el SHA de HEAD. La apertura (`confirm run`) exige que ese SHA sea el de HEAD.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from energia.bess.backtest import code_fingerprint
from energia.bess.battery import REFERENCE
from energia.bess.confirm import CONSTANCIA, HIGHS_YALPS_TOL
from energia.bess.optimizer import solve_horizon

ROOT = Path(__file__).resolve().parents[1]
PRICES = ROOT / "data" / "interim" / "bess" / "crucero_dev.parquet"
N_DAYS, SEED = 30, 20261215


def main() -> int:
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "src"], cwd=ROOT,
                           capture_output=True, text=True).stdout.strip()
    if dirty:
        print("src/ tiene cambios sin commit:\n" + dirty)
        return 1
    t = subprocess.run([sys.executable, "-m", "pytest", "-q", "tests/bess", "-m", "not slow"],
                       cwd=ROOT, capture_output=True, text=True)
    tests_green = t.returncode == 0
    print(t.stdout.strip().splitlines()[-1] if t.stdout.strip() else t.stderr[-500:])

    s = pd.read_parquet(PRICES)["cmg"]
    days = pd.Series(s.index.date).value_counts()
    full = sorted(d for d, n in days.items() if n == 24)
    rng = np.random.default_rng(SEED)
    pick = sorted(rng.choice(len(full), N_DAYS, replace=False))
    chosen = [full[i] for i in pick]
    series = [s[s.index.date == d].to_numpy(dtype=float) for d in chosen]
    highs = [solve_horizon(p, REFERENCE, soc0=0.0).margin for p in series]
    params = {"power_mw": REFERENCE.power_mw, "duration_h": REFERENCE.duration_h,
              "rte": REFERENCE.rte, "wear_usd_mwh": REFERENCE.wear_usd_per_mwh}
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump({"params": params, "days": [p.tolist() for p in series]}, f)
    r = subprocess.run(["node", "web/scripts/yalps-days.mjs", f.name], cwd=ROOT,
                       capture_output=True, text=True)
    Path(f.name).unlink(missing_ok=True)
    if r.returncode != 0:
        print(r.stderr[-1000:])
        return 1
    y = json.loads(r.stdout)
    h, ya = np.array(highs), np.array(y["margins"])
    per_day = np.abs(h - ya) / np.maximum(np.abs(h), 1.0)
    total = abs(h.sum() - ya.sum()) / max(abs(h.sum()), 1.0)
    max_rel = float(max(per_day.max(), total))
    ok = all(st == "optimal" for st in y["status"]) and max_rel < HIGHS_YALPS_TOL
    out = {
        "tests_green": tests_green,
        "highs_yalps_ok": bool(ok),
        "highs_yalps_max_rel_diff": max_rel,
        "highs_yalps_days": [str(d) for d in chosen],
        "highs_yalps_seed": SEED,
        "highs_yalps_period": "desarrollo (≤ 2024-12-31), Crucero 220",
        **code_fingerprint(),
    }
    CONSTANCIA.parent.mkdir(parents=True, exist_ok=True)
    CONSTANCIA.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"tests {'verdes' if tests_green else 'ROJOS'}; HiGHS/YALPS máx. dif. rel. "
          f"{max_rel:.2e} ({'ok' if ok else 'NO'}) -> {CONSTANCIA}")
    return 0 if (tests_green and ok) else 1


if __name__ == "__main__":
    raise SystemExit(main())
