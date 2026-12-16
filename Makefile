PY := uv run python
.DEFAULT_GOAL := help

help: ## Lista los comandos
	@grep -E '^[a-zA-Z0-9_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-22s %s\n", $$1, $$2}'

setup: ## Instala dependencias
	uv sync --locked

test: ## Todos los tests
	uv run pytest -q

test-fast: ## Tests sin los lentos
	uv run pytest -q -m "not slow"

lint: ## Ruff
	uv run ruff check src tests

check: lint test-fast ## Lint + tests rápidos

bess-test: ## Tests del Proyecto C
	uv run pytest -q -m "not slow" tests/bess

bess-data: ## CMg: une exportaciones web + v4 en data/interim/bess/cmg_hourly.parquet
	$(PY) -m energia.ingest.cmg --build-history

bess-data-report: ## CMg: reporte de calidad en reports/bess/data_report.md
	$(PY) -m energia.bess.data_report

bess-prepare: ## C01: selección en la validación que decide (precios de Crucero recortados a 2024)
	$(PY) scripts/bess_prices_dev.py
	$(PY) -m energia.bess.confirm prepare --prices data/interim/bess/crucero_dev.parquet --column cmg

bess-online: ## C01: CMg en línea de Crucero (exportaciones web) para los rezagos de la prueba
	$(PY) scripts/bess_prices_online.py

bess-constancia: ## C01: tests de bess en verde + techo HiGHS = YALPS (30 días de desarrollo)
	$(PY) scripts/bess_constancia.py

bess-eval: ## Backtest walk-forward de C3 (por ahora sobre un año sintético)
	$(PY) -m energia.bess.backtest --synthetic

PS := powershell -NoProfile -ExecutionPolicy Bypass -File scripts/descargas.ps1

descargas-estado: ## Estado de las descargas largas del Coordinador
	$(PS) estado

descargas-parar: ## Detiene las descargas (no se pierde nada)
	$(PS) parar

descargas-seguir: ## Retoma las descargas donde quedaron (CMg 2023–24, CMg 2018–22, demanda v2)
	$(PS) seguir
