"""API HTTP (FastAPI): `/dictamen` y `/salud`, con trazas JSONL por etapa.

La traza registra latencia, tokens e intentos de cada etapa del grafo y el resultado final;
nunca el texto de la reclamación (puede contener datos personales).
Arranque: `uvicorn reclamaciones.api:app` (o `make api`). Ollama se localiza por RECL_OLLAMA_URL.
"""

import json
import threading
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel, Field

from reclamaciones.config import get_settings
from reclamaciones.schemas import Dictamen


class PeticionDictamen(BaseModel):
    reclamacion: str = Field(min_length=1, max_length=8000)


class TraceLog:
    """JSONL append-only; un hilo a la vez para que las líneas no se mezclen."""

    def __init__(self, path: Path):
        self.path, self._lock = path, threading.Lock()

    def escribir(self, id_peticion: str, d: Dictamen, latencia_total_s: float) -> None:
        ts = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        filas: list[dict[str, Any]] = [
            {"ts": ts, "id_peticion": id_peticion, **t} for t in d.trazas
        ]
        filas.append(
            {
                "ts": ts,
                "id_peticion": id_peticion,
                "etapa": "resultado",
                "dictamen": d.dictamen,
                "abstain": d.abstain,
                "motivo": d.motivo,
                "alertas": d.alertas,
                "servicio_degradado": d.servicio_degradado,
                "latencia_total_s": round(latencia_total_s, 4),
            }
        )
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as f:
                for fila in filas:
                    f.write(json.dumps(fila, ensure_ascii=False) + "\n")


def create_app(servicio: Any | None = None, trace_path: Path | None = None) -> FastAPI:
    s = get_settings()
    traza = TraceLog(trace_path or s.trace_path)
    estado: dict[str, Any] = {"servicio": servicio}

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        if estado["servicio"] is None:  # carga única: ingesta + índice (+ modelos)
            from reclamaciones.service import Servicio

            estado["servicio"] = Servicio.desde_settings(s)
        yield

    app = FastAPI(title="Gestor de reclamaciones fundamentado", lifespan=lifespan)

    @app.get("/salud")
    def salud() -> dict[str, Any]:
        srv = estado["servicio"]
        llm_ok = srv.llm_disponible()
        return {
            "estado": "ok" if llm_ok and not srv.alertas else "degradado",
            "llm_disponible": llm_ok,
            "recuperacion": srv.retriever.mode,
            "llm": srv.llm.name,
            "alertas": srv.alertas,
        }

    @app.post("/dictamen", response_model=Dictamen)
    def dictamen(p: PeticionDictamen) -> Dictamen:
        id_peticion = uuid.uuid4().hex[:12]
        t0 = time.perf_counter()
        d = estado["servicio"].dictaminar(p.reclamacion)
        traza.escribir(id_peticion, d, time.perf_counter() - t0)
        return d

    return app


def _app_por_defecto() -> FastAPI:
    return create_app()


app = _app_por_defecto()
