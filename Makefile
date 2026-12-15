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
	uv run pytest -q tests/bess
