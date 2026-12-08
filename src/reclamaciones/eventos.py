"""Eventos por etapa de una ejecución del grafo, para la interfaz en vivo.

Solo observa: ejecuta el mismo grafo compilado con `stream` y traduce lo que va pasando. Los
eventos van al navegador que envió la reclamación; la traza en disco no cambia.
"""

import logging
import re
import time
from collections.abc import Iterator
from typing import Any

from reclamaciones.graph import resultado_final
from reclamaciones.schemas import Dictamen
from reclamaciones.seguridad import tramos_inyeccion

log = logging.getLogger(__name__)

_ENVOLTORIO = " \t\r\n\"'“”«».[]()"
LLM_STAGES = ("clasificar", "extraer", "evaluar", "dictamen")


def resaltar(texto: str, cita: str) -> list[str] | None:
    """[antes, cita, después] tal como figura en el texto; None si no se localiza."""
    palabras = cita.strip(_ENVOLTORIO).split()
    if not palabras:
        return None
    m = re.search(r"\s+".join(map(re.escape, palabras)), texto, re.IGNORECASE)
    return [texto[: m.start()], m.group(0), texto[m.end() :]] if m else None


def _resaltados(d: Dictamen) -> list[dict[str, Any]]:
    por_id = {i: e for e in d.evidencias for i in (e.fragment_id, *e.alias_ids)}
    salida = []
    for c in d.citas:
        e = por_id.get(c.fragment_id)
        if e:
            partes = resaltar(e.texto, c.cita_literal)
            salida.append({"evidencia_id": e.fragment_id, "partes": partes})
    return salida


def _datos(etapa: str, out: dict, reclamacion: str) -> dict[str, Any]:
    if out.get("llm_ok") is False:
        return {"llm_ok": False}
    alertas = out.get("alertas", [])
    if etapa == "entrada":
        return {"alertas": alertas, "tramos": tramos_inyeccion(reclamacion)}
    if etapa == "clasificar":
        return {"clasificacion": out.get("clasificacion"), "alertas": alertas}
    if etapa == "extraer":
        campos = out.get("campos")
        return {"campos": campos.model_dump() if campos else None, "alertas": alertas}
    if etapa == "recuperar":
        return {"evidencias": [e.model_dump() for e in out.get("evidencias", [])]}
    if etapa == "admitir":
        return {"admitida": not out.get("motivo_abstencion"), "alertas": alertas}
    if etapa == "evaluar":
        return {"relevantes": out.get("relevantes", []), "alertas": alertas}
    return {"alertas": alertas}


def _verificacion(out: dict) -> dict[str, int] | None:
    """Recuento de `verificar_citas`; None si el nodo `dictamen` no llegó a ejecutarla."""
    cuentas = dict(a.split(":", 1) for a in out.get("alertas", []) if ":" in a)
    res = out.get("resultado")
    if res is None and "citas_no_verificables" not in cuentas:
        return None
    ok = len(res.citas) if res else 0
    mal = int(cuentas.get("citas_descartadas", cuentas.get("citas_no_verificables", 0)))
    return {"total": ok + mal, "verificadas": ok, "descartadas": mal}


def emitir(servicio: Any, reclamacion: str, id_peticion: str) -> Iterator[dict[str, Any]]:
    """Eventos `run_start`, `node_start`, `node_end`, `verificacion` y `result` o `error`."""
    yield {
        "tipo": "run_start",
        "id_peticion": id_peticion,
        "llm": servicio.llm.name,
        "recuperacion": servicio.retriever.mode,
        "reranker": servicio.retriever.reranker_activo,
    }
    t_total = time.perf_counter()
    etapa, anterior, inicio, final = "entrada", "entrada", t_total, {}
    try:
        flujo = servicio.grafo.stream(
            {"reclamacion": reclamacion}, stream_mode=["tasks", "values"]
        )
        for modo, dato in flujo:
            if modo == "values":
                final = dato
                continue
            if "result" not in dato:  # empieza la etapa
                etapa, inicio = dato["name"], time.perf_counter()
                yield {"tipo": "node_start", "etapa": etapa}
                continue
            if dato.get("error"):
                continue  # la excepción sale por el iterador
            out = dict(dato["result"] or {})
            medida = time.perf_counter() - inicio
            trazas = [t for t in out.get("trazas", []) if t["etapa"] == etapa]
            verificacion = _verificacion(out) if etapa == "dictamen" else None
            if etapa == "abstencion":
                datos = {"origen": anterior}
            else:
                datos = _datos(etapa, out, reclamacion)
            evento = {
                "tipo": "node_end",
                "etapa": etapa,
                "latencia_s": round(
                    sum(t["latencia_s"] for t in trazas) if trazas else medida, 4
                ),
                "datos": datos,
            }
            if trazas and etapa in LLM_STAGES:
                evento["tokens"] = sum(
                    t["tokens_entrada"] + t["tokens_salida"] for t in trazas
                )
            yield evento
            anterior = etapa
            if verificacion:
                yield {"tipo": "verificacion", **verificacion}
                if not verificacion["verificadas"]:
                    anterior = "verificar"
        d = servicio.anotar(resultado_final(final))
    except Exception as e:  # noqa: BLE001 - el mensaje puede contener texto del cliente
        log.error("fallo en la etapa %s: %s", etapa, type(e).__name__)
        yield {"tipo": "error", "etapa": etapa, "codigo": "error_interno"}
        return
    yield {
        "tipo": "result",
        "dictamen": d.model_dump(),
        "resaltados": _resaltados(d),
        "latencia_total_s": round(time.perf_counter() - t_total, 4),
    }
