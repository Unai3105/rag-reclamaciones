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

.PHONY: eval tabla search dictamen
search:
	$(PY) -m reclamaciones.cli search "$(Q)"
dictamen:
	$(PY) -m reclamaciones.cli dictamen "$(T)"
eval:
	$(PY) eval/run_eval.py $(ARGS)
tabla:
	$(PY) eval/tabla.py

.PHONY: api ui
api:
	$(PY) -m uvicorn reclamaciones.api:app --host 127.0.0.1 --port 8000

# API + interfaz web en un comando: http://127.0.0.1:8000
ui:
	@echo Interfaz en http://127.0.0.1:8000
	$(PY) -m uvicorn reclamaciones.api:app --host 127.0.0.1 --port 8000
