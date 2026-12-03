ifeq ($(OS),Windows_NT)
PY ?= .venv/Scripts/python
else
PY ?= .venv/bin/python
endif

.PHONY: setup test lint corpus ingest retrieval
setup:
	python -m venv .venv
	$(PY) -m pip install -r requirements.lock
	$(PY) -m pip install -e . --no-deps
test:
	$(PY) -m pytest
lint:
	$(PY) -m ruff check .
corpus:
	$(PY) scripts/descargar_corpus.py
ingest:
	$(PY) -m reclamaciones.cli ingest
retrieval:
	$(PY) eval/retrieval.py

.PHONY: search dictamen
search:
	$(PY) -m reclamaciones.cli search "$(Q)"
dictamen:
	$(PY) -m reclamaciones.cli dictamen "$(T)"
