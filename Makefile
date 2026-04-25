# Makefile — developer ergonomics + macOS .app packaging
# Works on macOS with bash or zsh.

.PHONY: help venv install run run-virtual test lint typecheck app dist clean

PYTHON := python3
VENV   := .venv
PIP    := $(VENV)/bin/pip

help: ## List all targets
	@echo "Available targets:"
	@grep -E '^[a-zA-Z_-]+:.*##' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

venv: ## Create .venv if missing
	@test -d $(VENV) || ($(PYTHON) -m venv $(VENV) && echo "Created $(VENV)")

install: ## pip install -e '.[dev]' (assumes activated venv)
	pip install -e '.[dev]'

run: ## Run streamdeck_app with auto-discovered device
	python -m streamdeck_app

run-virtual: ## Run streamdeck_app with the on-screen virtual device
	python -m streamdeck_app --virtual

test: ## Run pytest
	pytest

lint: ## Run ruff check
	ruff check streamdeck_app tests

typecheck: ## Run mypy
	mypy streamdeck_app

app: ## Build alias .app with py2app (fast iteration)
	python setup_py2app.py py2app -A

dist: ## Build standalone .app under dist/
	python setup_py2app.py py2app

clean: ## Remove build artefacts
	rm -rf build dist *.egg-info .pytest_cache
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
