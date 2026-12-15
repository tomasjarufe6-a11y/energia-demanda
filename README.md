# energia-demanda

[![ci](https://github.com/tomasjarufe6-a11y/energia-demanda/actions/workflows/ci.yml/badge.svg)](https://github.com/tomasjarufe6-a11y/energia-demanda/actions/workflows/ci.yml)
![python](https://img.shields.io/badge/python-3.12-blue)

**From forecast to decision, measured honestly.**

This repo holds two linked products for Chile's national power grid (SEN). **(B)** A day-ahead hourly
demand forecast, benchmarked against the official forecast of the system operator (Coordinador
Eléctrico Nacional), using only the information that was public at an information gate of 08:00 on
D−1. **(C)** A battery arbitrage optimizer (linear program, Pyomo + HiGHS) on real nodal marginal
costs (CMg), which compares perfect foresight, forecast-driven decisions and a simple rule, plus a
decision-focused learning variant (SPO+) tested against an MSE-trained twin. The question for C:
how much of the arbitrage value can be captured by deciding the day before, and how much is lost
by deciding badly.

## Status (2026-12-15)

Both projects are in progress. **No result has been audited yet**, and the protected final test
has not been opened. Numbers from the synthetic demo are test fixtures, not results.

| Component | State |
|---|---|
| B: ingestion (Coordinador API v2/v4, generation, ECMWF Single Runs via Open-Meteo) | Built and tested |
| B: target series with availability timestamps, calendar features, information gate | Built and tested |
| B: baselines (seasonal naive, Tao vanilla, minimal LightGBM) + walk-forward backtest | Built and tested |
| B: evaluation (paired block bootstrap, Diebold-Mariano with HAC, Holm, power) | Built and tested |
| B: reproduce the official MAPE (which series the operator scores against) | Open: pending data request to the operator |
| B: own models, pre-registered experiments | Not started |
| B: headline skill vs. official forecast | Pending pre-registered final test |
| C: LP optimizer + strategy tests (known-solution cases, SoC bounds, no simultaneous charge/discharge) | Built and tested |
| C: strategies S0–S3, price forecasters (LEAR, LightGBM), DFL twins (S4g/S5, SPO+) | Built and tested on synthetic data |
| C: CMg history 2018–2026 (manual export from the operator's website) | Pending data |
| C: validation run on real prices, threshold freeze | Pending data |
| C: live sealed plans (`bess-plan`, `bess-settle` workflows) | Built, switched off until data repo access is configured |
| C: web page (simulator, "a day in the life", cumulative margin) | Built on synthetic fixtures; not deployed |
| C: % of perfect-foresight margin captured, USD/MW-year | Pending pre-registered final test |
| Independent audit of any published number | Pending |

## How I keep myself honest

- **Pre-registration.** Splits, success criteria, the confirmatory configuration and the wording of
  negative outcomes are committed before the data they judge is looked at.
- **Sealed live record.** Each daily plan is committed and pushed before the outcome exists; the
  commit timestamp is the proof.
- **Walk-forward.** Day by day, refitting only on what was available; battery state of charge is
  chained from what was actually executed.
- **Leakage tests in CI.** An information-gate test plus a leakage mutant: altering any data
  published after the gate must not change a single bit of the forecast, and a power control
  checks that altering data before the gate does change it (so the test cannot pass vacuously).
- **Independent audit.** No number reaches the website without a separate review, including of
  the published HTML.
- **Protected final test, opened once.** B: 2025-12 to 2026-11. C: 2025, plus a 2026 replication
  opened in the same act with the same frozen candidate.
- **Postmortem.** Whatever the outcome, including "it did not beat the baseline".

## Architecture

```mermaid
flowchart LR
  A[Coordinador API + CMg exports<br/>+ ECMWF Single Runs] --> B[Features with<br/>disponible_desde]
  B --> C[Forecasters<br/>demand / prices]
  C --> D[LP: Pyomo + HiGHS]
  D --> E[Settlement<br/>vs. real CMg]
  E --> F[JSON export]
  F --> G[Static site<br/>Astro + ECharts]
```

Every feature carries `disponible_desde` (available-from timestamp); the backtest only sees rows
available at 08:00 on D−1.

```
src/energia/
  ingest/       API clients (Coordinador, Open-Meteo), CMg ingestion; key never logged
  data/         target series, weather, synthetic worlds for tests
  features/     calendar and feature tables with availability timestamps
  models/       demand baselines (B)
  evaluation/   metrics, official reference, bootstrap / DM / Holm / power
  backtest.py   walk-forward engine for B;  split.py  frozen partitions for B
  bess/         Project C: battery, optimizer, strategies, forecast/ (LEAR, LightGBM, DFL),
                backtest, evaluation, live (sealed plans), export (JSON for the site)
tests/          B tests at top level, C tests in tests/bess/ (incl. leakage mutants)
web/            static site (Astro, TypeScript, Tailwind, ECharts, YALPS LP in a Web Worker)
docs/           research reports, logbook, experiment template, live-operation notes
.github/workflows/  ci.yml, bess-plan.yml, bess-settle.yml
```

**Stack.** Python 3.12, uv, pandas, DuckDB, Pyomo + HiGHS (solver-agnostic via Pyomo), LightGBM,
scikit-learn, statsmodels, pytest, ruff, GitHub Actions. Site: Astro, TypeScript, ECharts, YALPS,
Vitest, Playwright.

## Quickstart

Requires [uv](https://docs.astral.sh/uv/) and `make`.

```bash
make setup                                          # uv sync --locked
make bess-test                                      # Project C test suite
uv run python -m energia.bess.backtest --synthetic  # walk-forward demo on one synthetic year
make help                                           # all targets
```

The synthetic run prints margin (USD/MW-year) and capture rate with 95 % block-bootstrap intervals
for each strategy on a generated year. It exercises the full pipeline; its numbers say nothing
about Chile.

**Real data.** Raw third-party data is never committed (`data/raw/`, `data/interim/` are
git-ignored; the live workflows push it to a separate private repo).

- Coordinador API: request a key from the operator and set it in the env var `COORDINADOR_KEY`.
  Ingestion modules live in `src/energia/ingest/` (e.g. `uv run python -m energia.ingest.cmg --help`).
- CMg history: hourly "Real Definitivo" exports from the operator's website, one file per year, in
  `data/raw/coordinador/cmg_web/`; then `make bess-data` and `make bess-data-report`.
- Site: `cd web && npm ci && npm run fixtures && npm run dev` (synthetic fixtures, labelled as such).

## Limitations and assumptions

- **Small price taker.** Reference battery 9 MW / 36 MWh (4 h). Under DS 32/2025 only systems of
  up to 9 MW may self-dispatch; larger batteries are dispatched centrally by the operator. This is
  a study of arbitrage value and decision quality, not the operation of a large plant.
- **Energy arbitrage only.** No capacity payments, no ancillary services, no network constraints,
  single node, linear degradation cost (10 USD/MWh discharged), 85 % round-trip efficiency.
- **Optimistic margins.** Historical prices already include existing batteries; a real asset
  would move prices and face constraints this model ignores.
- **Information gate.** 08:00 on D−1 (operator's scheduling rule): CMg known through D−2 only.
- **Demand target (B).** The exact series and forecast issue the operator scores against is not
  yet reproduced; until it is, comparisons against the official MAPE are provisional.
- **Data access.** The operator's terms restrict bulk automated extraction; a permission request
  is drafted in `docs/solicitud_cen.md`.

## Links

- Website: https://tomasjarufe6-a11y.github.io/energia-demanda/ (coming soon, not deployed yet)
- Football prediction project, a closed and honest negative result (pre-registered, run live,
  did not beat the market): https://github.com/tomasjarufe6-a11y/futbol-prediccion
- Plan and pre-registered criteria: [`PLAN.md`](PLAN.md) (Spanish)
- Logbook: [`docs/BITACORA.md`](docs/BITACORA.md) (Spanish)
- Research reports: [`docs/investigacion/`](docs/investigacion/) (Spanish)

---

Made by Tomás Jarufe · tjarufe@usm.cl
