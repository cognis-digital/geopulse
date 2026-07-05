# geopulse — cross-platform developer Makefile.
# Works on Linux, macOS, and Windows (GNU make via Git Bash / choco / scoop).

PY ?= python3
VENV := .venv
ifeq ($(OS),Windows_NT)
  VENV_PY := $(VENV)/Scripts/python.exe
  PY := python
else
  VENV_PY := $(VENV)/bin/python
endif

.DEFAULT_GOAL := help

.PHONY: help venv install test demo lint clean docker

help: ## Show this help
	@echo "geopulse — make targets:"
	@echo "  make install   Create .venv and install geopulse (editable) + dev extras"
	@echo "  make test      Run the pytest suite"
	@echo "  make demo      Run every demo offline (bundled samples)"
	@echo "  make lint      Byte-compile every module (syntax lint, stdlib only)"
	@echo "  make clean     Remove venv, build, and cache artifacts"
	@echo "  make docker    Build the geopulse Docker image"

venv: ## Create the virtual environment
	$(PY) -m venv $(VENV)

install: venv ## Install geopulse in editable mode with dev extras + verify
	$(VENV_PY) -m pip install --upgrade pip
	$(VENV_PY) -m pip install -e ".[dev]"
	$(VENV_PY) -m geopulse list-sources
	@echo "Installed. Try: geopulse --offline export -c all -f kmz -o sa.kmz"

test: ## Run the test suite
	$(VENV_PY) -m pytest -q

demo: ## Run every demo offline (bundled samples)
	$(VENV_PY) demos/run_all.py

lint: ## Byte-compile all modules as a syntax check
	$(VENV_PY) -m compileall -q geopulse

clean: ## Remove venv and build/cache artifacts
	$(PY) -c "import shutil,glob; [shutil.rmtree(p,ignore_errors=True) for p in ['$(VENV)','build','dist','.pytest_cache']+glob.glob('*.egg-info')+glob.glob('**/__pycache__',recursive=True)]"

docker: ## Build the Docker image
	docker build -t geopulse:local .
