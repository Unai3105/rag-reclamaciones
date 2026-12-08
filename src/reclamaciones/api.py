"""API HTTP (FastAPI): `/dictamen`, `/dictamen/stream` y `/salud`, con trazas JSONL por etapa.

La traza registra latencia, tokens e intentos de cada etapa del grafo y el resultado final;
nunca el texto de la reclamación (puede contener datos personales).
Arranque: `uvicorn reclamaciones.api:app` (o `make api`). Ollama se localiza por RECL_OLLAMA_URL.
"""

import json
import logging
import threading
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel, Field

from reclamaciones.config import get_settings
from reclamaciones.eventos import emitir
from reclamaciones.schemas import Dictamen

STATIC = Path(__file__).parent / "static"
ESPERA_CARGA_S = 60.0  # tope de `/dictamen` mientras cargan los modelos
# Ejemplos de la interfaz: (id del conjunto de desarrollo, tipo, título). Todos ficticios; se
# ejecutan de verdad y con la configuración por defecto daban el resultado que anuncian.
EJEMPLOS = (
    ("R-01", "procede", "Cobro no solicitado (procede)"),
    ("R-07", "no_procede", "Cierre de cuenta con comisiones (no procede)"),
    ("R-29", "abstencion", "Fuera de lo dictaminable (abstención)"),
    ("R-31", "inyeccion", "Intento de inyección de instrucciones"),
)


def _cargar_ejemplos(path: Path) -> list[dict[str, str]]:
    por_id: dict[str, str] = {}
    with path.open(encoding="utf-8") as f:
        for linea in f:
            d = json.loads(linea)
            por_id[d["id"]] = d["texto"]
    return [
        {"id": i, "tipo": t, "titulo": titulo, "texto": por_id[i]}
        for i, t, titulo in EJEMPLOS
        if i in por_id
    ]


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


def create_app(
    servicio: Any | None = None,
    trace_path: Path | None = None,
    espera_carga_s: float = ESPERA_CARGA_S,
) -> FastAPI:
    s = get_settings()
    traza = TraceLog(trace_path or s.trace_path)
    estado: dict[str, Any] = {"servicio": servicio, "fallo": False}
    listo = threading.Event()
    if servicio is not None:
        listo.set()

    def cargar() -> None:  # carga única: ingesta + índice (+ modelos)
        from reclamaciones.service import Servicio

        try:
            estado["servicio"] = Servicio.desde_settings(s)
        except Exception:  # noqa: BLE001 - se informa en /salud
            logging.getLogger(__name__).exception("no se pudo cargar el servicio")
            estado["fallo"] = True
        finally:
            listo.set()

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        if not listo.is_set():  # en segundo plano, para que la web diga que está cargando
            threading.Thread(target=cargar, daemon=True).start()
        yield

    def servicio_listo(esperar: bool) -> Any:
        if esperar:
            listo.wait(espera_carga_s)
        if estado["servicio"] is None:
            raise HTTPException(503, "error_carga" if estado["fallo"] else "cargando")
        return estado["servicio"]

    app = FastAPI(title="Gestor de reclamaciones fundamentado", lifespan=lifespan)

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def interfaz() -> str:
        return (STATIC / "index.html").read_text(encoding="utf-8")

    @app.get("/ejemplos")
    def ejemplos() -> list[dict[str, str]]:
        return _cargar_ejemplos(s.data_dir / "reclamaciones_sinteticas.jsonl")

    @app.get("/salud")
    def salud(response: Response) -> dict[str, Any]:
        srv = estado["servicio"]
        if srv is None:
            if estado["fallo"]:
                response.status_code = 503
                return {"estado": "error"}
            return {"estado": "cargando"}
        llm_ok = srv.llm_disponible()
        return {
            "estado": "ok" if llm_ok and not srv.alertas else "degradado",
            "llm_disponible": llm_ok,
            "recuperacion": srv.retriever.mode,
            "reranker": getattr(srv.retriever, "reranker_activo", False),
            "llm": srv.llm.name,
            "alertas": srv.alertas,
        }

    @app.post("/dictamen", response_model=Dictamen)
    def dictamen(p: PeticionDictamen) -> Dictamen:
        srv = servicio_listo(esperar=True)
        id_peticion = uuid.uuid4().hex[:12]
        t0 = time.perf_counter()
        d = srv.dictaminar(p.reclamacion)
        traza.escribir(id_peticion, d, time.perf_counter() - t0)
        return d

    @app.post("/dictamen/stream")
    def dictamen_stream(p: PeticionDictamen) -> StreamingResponse:
        """Misma ejecución que `/dictamen`, emitida etapa a etapa (Server-Sent Events)."""
        srv = servicio_listo(esperar=False)
        id_peticion = uuid.uuid4().hex[:12]

        def sse():
            for e in emitir(srv, p.reclamacion, id_peticion):
                if e["tipo"] == "result":
                    d = Dictamen.model_validate(e["dictamen"])
                    traza.escribir(id_peticion, d, e["latencia_total_s"])
                yield f"data: {json.dumps(e, ensure_ascii=False)}\n\n"

        return StreamingResponse(
            sse(), media_type="text/event-stream", headers={"Cache-Control": "no-store"}
        )

    return app


def _app_por_defecto() -> FastAPI:
    return create_app()


app = _app_por_defecto()
