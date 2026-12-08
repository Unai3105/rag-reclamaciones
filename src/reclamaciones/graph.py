"""Grafo LangGraph: clasificar -> extraer -> recuperar -> evaluar relevancia -> dictamen|abstención.

El estado está tipado (TypedDict). El flujo es determinista salvo las llamadas al LLM, y
cualquier veredicto exige citas literales verificadas contra el texto recuperado.
"""

import json
import operator
import re
import time
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, ValidationError

from reclamaciones import prompts
from reclamaciones.admisibilidad import MOTIVOS, regla_inadmision
from reclamaciones.consulta import CONSULTA_ADMISIBILIDAD, limpiar_consulta, segmentar
from reclamaciones.errors import LLMUnavailable
from reclamaciones.llm import LLM
from reclamaciones.schemas import (
    Campos,
    CamposExtraidos,
    Cita,
    Clasificacion,
    Dictamen,
    Evidencia,
    Veredicto,
    json_schema,
)
from reclamaciones.seguridad import detectar_inyeccion, sanitizar

MIN_CITA_CHARS = 15
MAX_INTENTOS_JSON = 2
MIN_HECHOS_CHARS = 15
MAX_HECHOS_CHARS = 300  # una frase, no la reclamación entera copiada
MOTIVO_HECHOS = "La premisa del dictamen no se respalda con un fragmento literal de la reclamación"
MAX_CHARS_CONSULTA = 600
MAX_SEGMENTOS = 3


class Estado(TypedDict, total=False):
    reclamacion: str
    texto: str
    clasificacion: str
    campos: Campos
    evidencias: list[Evidencia]
    relevantes: list[str]
    borrador: dict
    citas_ok: list[Cita]
    resultado: Dictamen
    motivo_abstencion: str
    razonamiento_modelo: str
    llm_ok: bool
    alertas: Annotated[list[str], operator.add]
    trazas: Annotated[list[dict], operator.add]


class RespuestaInvalida(ValueError):
    def __init__(self, msg: str, traza: dict | None = None):
        super().__init__(msg)
        self.traza = traza  # coste de los intentos fallidos, para medir la validez del JSON


class _Evaluacion(BaseModel):
    relevantes: list[str]


class _BorradorDictamen(BaseModel):
    dictamen: Veredicto
    razonamiento: str = ""
    citas: list[Cita] = []
    cita_hechos: str = ""


_ENVOLTORIO = "\"'“”«».[]()"


def _norm(s: str) -> str:
    """Compara citas sin formato: espacios colapsados y envoltorios exteriores (también con
    espacios entre ellos: `[ «texto» ]`). Se usa en las citas de dictamen y en `cita_hechos`."""
    t = re.sub(r"\s+", " ", s)
    return re.sub(
        rf"^[\s{re.escape(_ENVOLTORIO)}]+|[\s{re.escape(_ENVOLTORIO)}]+$", "", t
    ).casefold()


def _norm_id(i: Any) -> str:
    """Solo formato: el 7B copia ids con corchetes, comillas o espacios (`[ID]`, `[ID`)."""
    return re.sub(r"^[\s\[\]\"'“”«»`]+|[\s\[\]\"'“”«»`]+$", "", str(i))


def verificar_citas(
    citas: list[dict | Cita], evidencias: list[Evidencia]
) -> tuple[list[Cita], list[dict]]:
    """Una cita vale si su fragmento fue recuperado y la cita literal está en su texto."""
    por_id: dict[str, Evidencia] = {}
    for e in evidencias:
        por_id[e.fragment_id] = e
        for a in e.alias_ids:
            por_id[a] = e
    ok: list[Cita] = []
    mal: list[dict] = []
    for c in citas:
        c = c if isinstance(c, dict) else c.model_dump()
        id_citado = _norm_id(c.get("fragment_id", ""))
        ev = por_id.get(id_citado)
        literal = _norm(str(c.get("cita_literal", "")))
        if ev and len(literal) >= MIN_CITA_CHARS and literal in _norm(ev.texto):
            # se guarda el id citado (ya sin formato), no el canónico: si era un alias, es otro
            # artículo del corpus y `evaluacion.articulo_de` debe puntuar el que citó el modelo
            ok.append(Cita(fragment_id=id_citado, cita_literal=str(c["cita_literal"])))
        else:
            mal.append(c)
    return ok, mal


def hechos_verificados(cita_hechos: str, texto: str) -> bool:
    """La cita de hechos vale si es subcadena normalizada (≥ umbral) de la reclamación."""
    lit = _norm(cita_hechos)
    return MIN_HECHOS_CHARS <= len(lit) <= MAX_HECHOS_CHARS and lit in _norm(texto)


def _json_obj(text: str) -> dict:
    i, j = text.find("{"), text.rfind("}")
    if i < 0 or j <= i:
        raise RespuestaInvalida("sin objeto JSON")
    try:
        obj = json.loads(text[i : j + 1])
    except json.JSONDecodeError as e:
        raise RespuestaInvalida(str(e)) from e
    if not isinstance(obj, dict):
        raise RespuestaInvalida("el JSON no es un objeto")
    return obj


def _llamar_json(
    llm: LLM, stage: str, system: str, user: str, modelo: type[BaseModel] | None = None
) -> tuple[dict, dict]:
    """Llama al LLM y valida el JSON; reintenta una vez si es inválido. Devuelve (obj, traza)."""
    schema = json_schema(modelo) if modelo is not None else None
    traza = {"etapa": stage, "latencia_s": 0.0, "tokens_entrada": 0, "tokens_salida": 0}
    ultimo: Exception | None = None
    for intento in range(MAX_INTENTOS_JSON):
        extra = "" if intento == 0 else "\n\nTu respuesta anterior no era JSON válido. Solo JSON."
        t0 = time.perf_counter()
        r = llm.complete(system, user + extra, stage=stage, schema=schema)
        traza["latencia_s"] += round(time.perf_counter() - t0, 4)
        traza["tokens_entrada"] += r.prompt_tokens
        traza["tokens_salida"] += r.completion_tokens
        traza["intentos"] = intento + 1
        traza["invalidas"] = intento
        traza["valido"] = True
        try:
            obj = _json_obj(r.text)
            if modelo is not None:
                obj = modelo.model_validate(obj).model_dump()
            return obj, traza
        except (RespuestaInvalida, ValidationError) as e:
            ultimo = e
    traza["invalidas"], traza["valido"] = MAX_INTENTOS_JSON, False
    raise RespuestaInvalida(f"{stage}: {ultimo}", traza)


def _traza_fallida(e: RespuestaInvalida) -> list[dict]:
    return [e.traza] if e.traza else []


def build_graph(
    llm: LLM,
    retriever: Any,
    top_k: int = 5,
    filters: dict | None = None,
    exigir_hechos: bool = False,  # C2: descartada por defecto (docs/decisiones.md)
    admisibilidad: bool = True,
):
    def entrada(s: Estado) -> Estado:
        texto = sanitizar(s["reclamacion"])
        out: Estado = {"texto": texto, "llm_ok": True, "alertas": [], "trazas": []}
        if detectar_inyeccion(s["reclamacion"]):
            out["alertas"] = ["posible_inyeccion"]
            # abstención antes de que ningún LLM vea el texto; motivo fijo, sin texto libre
            out["motivo_abstencion"] = "posible_inyeccion"
        if not texto:
            out["motivo_abstencion"] = "Reclamación vacía"
        return out

    def clasificar(s: Estado) -> Estado:
        user = prompts.reclamacion_block(s["texto"])
        try:
            obj, tr = _llamar_json(llm, "clasificar", prompts.SYS_CLASIFICAR, user, Clasificacion)
            return {"clasificacion": obj["tipo"], "trazas": [tr]}
        except LLMUnavailable:
            return {"llm_ok": False, "clasificacion": "otros"}
        except RespuestaInvalida as e:
            return {
                "clasificacion": "otros",
                "alertas": ["clasificacion_no_valida"],
                "trazas": _traza_fallida(e),
            }

    def extraer(s: Estado) -> Estado:
        if not s["llm_ok"]:
            return {"campos": Campos()}
        user = prompts.reclamacion_block(s["texto"])
        try:
            obj, tr = _llamar_json(llm, "extraer", prompts.SYS_EXTRAER, user, CamposExtraidos)
            return {"campos": CamposExtraidos(**obj).a_campos(), "trazas": [tr]}
        except LLMUnavailable:
            return {"llm_ok": False, "campos": Campos()}
        except RespuestaInvalida as e:
            return {
                "campos": Campos(),
                "alertas": ["extraccion_no_valida"],
                "trazas": _traza_fallida(e),
            }

    def recuperar(s: Estado) -> Estado:
        t0 = time.perf_counter()
        campos = s.get("campos") or Campos()
        # sin truncar: el primer segmento (≤600 car.) es la consulta principal (la que lee el
        # reranker); el resto del texto va como consultas extra fusionadas por RRF.
        primero, *resto = segmentar(limpiar_consulta(s["texto"]), MAX_CHARS_CONSULTA, MAX_SEGMENTOS)
        query = f"{s.get('clasificacion', '')} {campos.pretension or ''} {primero}"
        hits = retriever.retrieve(
            query.strip(),
            top_k=top_k,
            filters=filters,
            extra_queries=[CONSULTA_ADMISIBILIDAD, *resto],
        )
        evid = [
            Evidencia(
                fragment_id=h.node_id,
                norma=str(h.metadata.get("norma", "")),
                articulo=" ".join(
                    x for x in (h.metadata.get("articulo"), h.metadata.get("articulo_titulo")) if x
                ),
                texto=h.text,
                score=h.score,
                alias_ids=list(h.metadata.get("alias_ids", [])),
            )
            for h in hits
        ]
        tr = {
            "etapa": "recuperar",
            "latencia_s": round(time.perf_counter() - t0, 4),
            "n_evidencias": len(evid),
        }
        return {"evidencias": evid, "trazas": [tr]}

    def admitir(s: Estado) -> Estado:
        """C3: reglas generales de inadmisión sobre los campos extraídos (antes del dictamen)."""
        # una extracción fallida deja Campos() vacío: no es «datos omitidos» del reclamante
        if not admisibilidad or "extraccion_no_valida" in s.get("alertas", []):
            return {}
        regla = regla_inadmision(s.get("campos") or Campos())
        if not regla:
            return {}
        return {"alertas": [f"inadmision:{regla}"], "motivo_abstencion": MOTIVOS[regla]}

    def evaluar(s: Estado) -> Estado:
        evid = s["evidencias"]
        if not evid:
            return {"relevantes": []}
        user = (
            f"{prompts.reclamacion_block(s['texto'])}\n\nFragmentos:\n"
            f"{prompts.fragmentos_block(evid, 600)}"
        )
        try:
            obj, tr = _llamar_json(llm, "evaluar", prompts.SYS_EVALUAR, user, _Evaluacion)
        except LLMUnavailable:
            return {"llm_ok": False}
        except RespuestaInvalida as e:
            return {
                "relevantes": [],
                "alertas": ["evaluacion_no_valida"],
                "trazas": _traza_fallida(e),
            }
        # solo ids canónicos: el prompt de `evaluar` no muestra alias y `dictamen` filtra por
        # canónico; `verificar_citas`, en cambio, acepta alias de nodos deduplicados.
        validos = {e.fragment_id for e in evid}
        rel = list(
            dict.fromkeys(n for i in obj.get("relevantes", []) if (n := _norm_id(i)) in validos)
        )
        return {"relevantes": rel, "trazas": [tr]}

    def dictamen(s: Estado) -> Estado:
        evid = [e for e in s["evidencias"] if e.fragment_id in set(s["relevantes"])]
        campos = (s.get("campos") or Campos()).model_dump_json()
        user = (
            f"{prompts.reclamacion_block(s['texto'])}\n\nTipo: {s.get('clasificacion')}\n"
            f"Campos extraídos: {campos}\n\nFragmentos:\n{prompts.fragmentos_block(evid)}"
        )
        trazas: list[dict] = []
        obj: dict = {}
        # C2: procede/no_procede exigen una cita_hechos literal de la reclamación; si no verifica
        # se pide una vez más y, si sigue sin verificar, abstención con motivo fijo.
        for intento in range(2 if exigir_hechos else 1):
            extra = "" if intento == 0 else prompts.REINTENTO_HECHOS
            try:
                obj, tr = _llamar_json(
                    llm, "dictamen", prompts.SYS_DICTAMEN, user + extra, _BorradorDictamen
                )
            except LLMUnavailable:
                return {"llm_ok": False}
            except RespuestaInvalida as e:
                return {
                    "motivo_abstencion": "El modelo no devolvió una respuesta válida",
                    "trazas": trazas + _traza_fallida(e),
                }
            trazas.append(tr)
            if (
                not exigir_hechos
                or obj.get("dictamen") not in ("procede", "no_procede")
                or hechos_verificados(str(obj.get("cita_hechos", "")), s["texto"])
            ):
                break
        else:
            return {"trazas": trazas, "motivo_abstencion": MOTIVO_HECHOS}
        veredicto = obj.get("dictamen")
        razon = str(obj.get("razonamiento", ""))
        if veredicto not in ("procede", "no_procede", "insuficiente"):
            return {"trazas": trazas, "motivo_abstencion": "Veredicto del modelo no válido"}
        if veredicto == "insuficiente":
            # motivo fijo: el razonamiento libre del modelo no va a motivo ni a las trazas
            return {
                "trazas": trazas,
                "razonamiento_modelo": razon,
                "motivo_abstencion": "El modelo considera que no hay base suficiente",
            }
        ok, mal = verificar_citas(obj.get("citas", []), evid)
        if not ok:
            return {
                "trazas": trazas,
                "alertas": [f"citas_no_verificables:{len(mal)}"],
                "motivo_abstencion": (
                    "Las citas del modelo no se pueden verificar contra el texto recuperado"
                ),
            }
        alertas = [f"citas_descartadas:{len(mal)}"] if mal else []
        res = Dictamen(
            dictamen=veredicto,
            abstain=False,
            motivo="Dictamen con citas verificadas",
            razonamiento=razon,
            citas=ok,
            # solo se devuelve si verifica contra el texto; nunca una cita sin verificar
            cita_hechos=(
                str(obj.get("cita_hechos", ""))
                if hechos_verificados(str(obj.get("cita_hechos", "")), s["texto"])
                else ""
            ),
            evidencias=s["evidencias"],
            clasificacion=s.get("clasificacion"),
            campos=s.get("campos"),
            alertas=s.get("alertas", []) + alertas,
        )
        return {"resultado": res, "trazas": trazas, "alertas": alertas}

    def abstencion(s: Estado) -> Estado:
        motivo = (
            "LLM no disponible"
            if not s.get("llm_ok", True)
            else s.get("motivo_abstencion", "Ningún fragmento recuperado es relevante para decidir")
        )
        res = Dictamen(
            dictamen="insuficiente",
            abstain=True,
            motivo=motivo,
            razonamiento=s.get("razonamiento_modelo", ""),
            evidencias=s.get("evidencias", []),
            clasificacion=s.get("clasificacion"),
            campos=s.get("campos"),
            servicio_degradado=not s.get("llm_ok", True),
            alertas=s.get("alertas", []),
        )
        return {"resultado": res}

    g = StateGraph(Estado)
    for nombre, fn in [
        ("entrada", entrada),
        ("clasificar", clasificar),
        ("extraer", extraer),
        ("recuperar", recuperar),
        ("admitir", admitir),
        ("evaluar", evaluar),
        ("dictamen", dictamen),
        ("abstencion", abstencion),
    ]:
        g.add_node(nombre, fn)
    g.add_edge(START, "entrada")
    g.add_conditional_edges(
        "entrada",
        lambda s: "abstencion" if s.get("motivo_abstencion") else "clasificar",
        ["abstencion", "clasificar"],
    )
    g.add_edge("clasificar", "extraer")
    g.add_edge("extraer", "recuperar")
    g.add_conditional_edges(
        "recuperar", lambda s: "admitir" if s["llm_ok"] else "abstencion", ["admitir", "abstencion"]
    )
    g.add_conditional_edges(
        "admitir",
        lambda s: "abstencion" if s.get("motivo_abstencion") else "evaluar",
        ["evaluar", "abstencion"],
    )
    g.add_conditional_edges(
        "evaluar",
        lambda s: "dictamen" if s["llm_ok"] and s.get("relevantes") else "abstencion",
        ["dictamen", "abstencion"],
    )
    g.add_conditional_edges(
        "dictamen", lambda s: END if s.get("resultado") else "abstencion", [END, "abstencion"]
    )
    g.add_edge("abstencion", END)
    return g.compile()


def run_graph(graph, reclamacion: str) -> Dictamen:
    return resultado_final(graph.invoke({"reclamacion": reclamacion}))


def resultado_final(final: Estado) -> Dictamen:
    res: Dictamen = final["resultado"]
    res.trazas = final.get("trazas", [])
    res.alertas = list(dict.fromkeys(final.get("alertas", []) + res.alertas))
    return res
