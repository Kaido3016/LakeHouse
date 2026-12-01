PYTHON ?= python3.12
VENV ?= .venv
PY := $(VENV)/bin/python
PIP := $(VENV)/bin/pip

.PHONY: help setup test lint format validate-bundle validate-infra verify clean

help:
	@echo "setup            Create a local Python environment"
	@echo "test             Run unit tests with coverage"
	@echo "lint             Run Ruff checks"
	@echo "format           Format Python source"
	@echo "validate-bundle  Validate the Databricks bundle"
	@echo "validate-infra   Compile Bicep infrastructure"
	@echo "verify           Run lint, tests, bundle validation, and Bicep validation"

setup:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -e '.[azure,eda,dev]'

test:
	$(PY) -m pytest

lint:
	$(PY) -m ruff check databricks_bundle/src tests scripts
	$(PY) -m ruff format --check databricks_bundle/src tests scripts

format:
	$(PY) -m ruff check --fix databricks_bundle/src tests scripts
	$(PY) -m ruff format databricks_bundle/src tests scripts

validate-bundle:
	cd databricks_bundle && databricks bundle validate -t dev

validate-infra:
	az bicep build --file infra/main.bicep

verify: lint test validate-infra

clean:
	$(PY) -c "from pathlib import Path; [p.unlink() for p in Path('.').rglob('*.pyc')]"
