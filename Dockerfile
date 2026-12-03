# Imagen de la API. Sin Ollama dentro: el LLM se alcanza por RECL_OLLAMA_URL.
#   docker build -t reclamaciones .
#   docker run -p 8000:8000 -e RECL_OLLAMA_URL=http://host.docker.internal:11434 reclamaciones
# Por defecto NO incluye torch ni los modelos HF (la API degrada a BM25 y lo avisa en /salud).
# Con embeddings reales: docker build --build-arg MODELOS=1 -t reclamaciones:modelos .
FROM python:3.12-slim
ARG MODELOS=0
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 RECL_CACHE_DIR=/app/.cache
WORKDIR /app
COPY requirements.lock pyproject.toml ./
RUN pip install -r requirements.lock
COPY src ./src
COPY data ./data
RUN pip install --no-deps -e . \
    && if [ "$MODELOS" = "1" ]; then pip install ".[modelos]"; fi
RUN useradd -m app && mkdir -p /app/.cache && chown -R app /app/.cache
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/salud')"
CMD ["uvicorn", "reclamaciones.api:app", "--host", "0.0.0.0", "--port", "8000"]
