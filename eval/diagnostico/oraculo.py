# ruff: noqa: E501
"""Prueba de capacidad del 7B con evidencia dada (diagnóstico; no cambia el sistema).

Casos: solo gold `procede`/`no_procede` cuya evidencia gold existe en el corpus (se excluye
`insuficiente`). Dos modos, una ejecución cada uno, mismo grafo, mismo LLM (temperatura 0,
semilla 0, num_predict de `OllamaLLM`) y misma configuración híbrida+reranker que `run_eval`:
  oraculo  el paso 4 (evaluar + dictamen) recibe solo los fragmentos gold (todas las hojas de los
           artículos/criterios gold, sin distractores); el resto de la ruta no se toca. Se hace
           sustituyendo el buscador por uno que devuelve esas hojas: `graph.py` no cambia.
  top5     ruta normal; luego se conservan solo los casos con hit@5 v2 = True.
Escribe JSON en un directorio propio (por defecto eval/results_oraculo), nunca en eval/results, y
se niega a sobrescribir. No guarda el razonamiento del modelo ni el texto de la reclamación
(política de trazas del proyecto): solo veredicto, motivo fijo, ids y listas estructuradas.

Uso (PowerShell, desde la raíz):
    .\\.venv\\Scripts\\python.exe eval\\diagnostico\\oraculo.py --listar
    .\\.venv\\Scripts\\python.exe eval\\diagnostico\\oraculo.py --ejecutar
    .\\.venv\\Scripts\\python.exe eval\\diagnostico\\oraculo.py --informe

Nunca lee casos_test2 ni resultados de test2.
"""

import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import abstenciones as ab  # noqa: E402
import comun  # noqa: E402

from reclamaciones import evaluacion as ev  # noqa: E402
from reclamaciones.llm import LLMResponse  # noqa: E402

SPLITS = ("desarrollo", "test")
MODOS = ("oraculo", "top5")
SALIDA = RAIZ / "eval" / "results_oraculo"
EXTRACTO = 200


def hojas_gold(caso: dict, hojas: list) -> list:
    """Hojas del corpus cuyo artículo/criterio es gold, en el orden del corpus."""
    gold = ev.relevantes(caso)
    return [n for n in hojas if ev.articulo_de(n.node_id) in gold]


def elegible(caso: dict, hojas: list) -> bool:
    """Gold de fondo (no `insuficiente`) y todos sus ids gold tienen alguna hoja en el corpus."""
    if caso["esperado"]["dictamen"] == "insuficiente":
        return False
    gold = ev.relevantes(caso)
    if not gold:
        return False
    presentes = {ev.articulo_de(n.node_id) for n in hojas_gold(caso, hojas)}
    return gold <= presentes


class RetrieverOraculo:
    """Buscador que devuelve solo las hojas gold del caso en curso (sin distractores)."""

    def __init__(self, hojas: list):
        self.hojas = hojas
        self.caso: dict | None = None

    def retrieve(self, query, top_k=5, filters=None, extra_queries=None):
        from reclamaciones.retrieval import Hit

        assert self.caso is not None, "fija .caso antes de invocar el grafo"
        return [
            Hit(n.node_id, 1.0, n.get_content(), dict(n.metadata), "oraculo")
            for n in hojas_gold(self.caso, self.hojas)
        ]


class LLMRegistrado:
    """Envuelve un LLM y guarda, por etapa, solo la parte estructurada (sin razonamiento)."""

    def __init__(self, llm):
        self.llm, self.name = llm, llm.name
        self.vistas: list[dict] = []

    def complete(self, system, user, *, stage="", schema=None) -> LLMResponse:
        r = self.llm.complete(system, user, stage=stage, schema=schema)
        try:
            o = json.loads(r.text)
        except ValueError:
            o = {}
        if stage == "evaluar":
            self.vistas.append({"etapa": stage, "relevantes": o.get("relevantes")})
        elif stage == "dictamen":
            self.vistas.append(
                {
                    "etapa": stage,
                    "dictamen": o.get("dictamen"),
                    "citas_ids": [
                        c.get("fragment_id") for c in o.get("citas", []) if isinstance(c, dict)
                    ],
                }
            )
        return r

    def tomar(self) -> list[dict]:
        v, self.vistas = self.vistas, []
        return v


def fila_caso(caso, d, por_criterio, vistas, fragmentos) -> dict:
    det = ev.detalle_casos([caso], [d])[0]
    gold = caso["esperado"]["dictamen"]
    emitido = d.dictamen != "insuficiente"
    v1, v2 = ab.hits(caso, det, por_criterio)
    return {
        **det,
        "motivo_abstencion": ab.clasificar_motivo(det),
        "gold_articulos": sorted(ev.relevantes(caso)),
        "acierta": d.dictamen == gold,
        "abstiene": d.abstain,
        "cita_v1": (
            bool(d.citas)
            and all(
                ev.articulo_de(c.fragment_id) in ev.permitidos(caso, por_criterio) for c in d.citas
            )
            if emitido
            else None
        ),
        "cita_v2": ev.cita_v2_ok(caso, d, por_criterio) if emitido else None,
        "hit5_v1": v1,
        "hit5_v2": v2,
        "n_fragmentos": len(d.evidencias),
        "fragmentos": fragmentos,
        "salida_estructurada": vistas,
    }


def resumen(filas: list[dict]) -> dict:
    """Métricas del modo sobre las filas dadas (todas gold procede/no_procede)."""
    n = len(filas)
    emitidos = [f for f in filas if f["obtenido"] != "insuficiente"]
    mot = Counter(f["motivo_abstencion"] for f in filas if f["motivo_abstencion"])
    return {
        "n": n,
        "acierta": sum(f["acierta"] for f in filas),
        "abstiene": sum(f["abstiene"] for f in filas),
        "n_emitidos": len(emitidos),
        "cita_v1": sum(bool(f["cita_v1"]) for f in emitidos),
        "cita_v2": sum(bool(f["cita_v2"]) for f in emitidos),
        "acierta_y_cita_v2": sum(f["acierta"] and bool(f["cita_v2"]) for f in filas),
        "motivos": dict(mot),
    }


def pareado(a: list[dict], b: list[dict]) -> dict:
    """Sobre los ids comunes: cuántos pasan de acierto a fallo y de fallo a acierto (a -> b)."""
    pa, pb = {f["id"]: f for f in a}, {f["id"]: f for f in b}
    comunes = sorted(set(pa) & set(pb))

    def cuenta(ok):
        x = {i: (bool(ok(pa[i])), bool(ok(pb[i]))) for i in comunes}
        return {
            "acierta_a_falla": sum(u and not v for u, v in x.values()),
            "falla_a_acierta": sum(not u and v for u, v in x.values()),
            "ambos_aciertan": sum(u and v for u, v in x.values()),
            "ambos_fallan": sum(not u and not v for u, v in x.values()),
        }

    return {
        "n": len(comunes),
        "ids": comunes,
        "veredicto": cuenta(lambda f: f["acierta"]),
        "veredicto_y_cita_v2": cuenta(lambda f: f["acierta"] and f["cita_v2"]),
    }


def _sin_corchetes(x) -> str:
    return str(x).strip().strip("[]").strip()


def formato_ids(f: dict) -> bool | None:
    """Para abstenciones por `evaluar` con 0 relevantes o por citas no verificables: True si el
    modelo señaló al menos un id válido salvo por corchetes/espacios sobrantes (fallo de formato,
    no de criterio); False si no (ids inventados, vacíos o truncados); None si es otro motivo."""
    ids = {x["id"] for x in f["fragmentos"]}
    vistas = {v["etapa"]: v for v in f["salida_estructurada"]}
    if f["motivo_abstencion"] == "evaluar_0_relevantes":
        dados = (vistas.get("evaluar") or {}).get("relevantes") or []
    elif f["motivo_abstencion"] == "citas_no_verificables":
        dados = (vistas.get("dictamen") or {}).get("citas_ids") or []
    else:
        return None
    return any(d not in ids and _sin_corchetes(d) in ids for d in dados)


def ruta(out: Path, fecha: str, modo: str, split: str) -> Path:
    return out / f"{fecha}_oraculo_{modo}_{split}.json"


def contexto(args):
    """Misma construcción de proveedores que eval/run_eval.py (config hibrida_rerank)."""
    from reclamaciones.config import get_settings
    from reclamaciones.ingest import ingest, leaf_nodes
    from reclamaciones.llm import OllamaLLM
    from reclamaciones.providers import CachedEmbedder, CrossEncoderReranker, HFEmbedder
    from reclamaciones.retrieval import HybridRetriever

    s = get_settings()
    hojas = leaf_nodes(ingest(s.data_dir / "boe", s.data_dir / "criterios.yaml").nodes)
    crit = yaml.safe_load((s.data_dir / "criterios.yaml").read_text("utf-8"))["criterios"]
    por_criterio = {
        c["id"]: {f"{a['boe_id']}#{a['bloque']}" for a in c["articulos_boe"]} for c in crit
    }
    ctx = {"s": s, "hojas": hojas, "por_criterio": por_criterio}
    if args.listar:
        return ctx
    emb = CachedEmbedder(
        HFEmbedder(s.embed_model), s.cache_dir / f"emb-{s.embed_model.replace('/', '_')}.json"
    )
    rr = CrossEncoderReranker(s.reranker_model)
    ctx["retriever"] = HybridRetriever(hojas, emb, reranker=rr, mode="hybrid")
    ctx["llm"] = LLMRegistrado(
        OllamaLLM(args.ollama_url or s.ollama_url, args.llm_model or s.llm_model, s.llm_timeout_s)
    )
    return ctx


def ejecutar_modo(modo, casos, ctx) -> list[dict]:
    from reclamaciones.graph import build_graph, run_graph

    s, hojas, llm = ctx["s"], ctx["hojas"], ctx["llm"]
    buscador = RetrieverOraculo(hojas) if modo == "oraculo" else ctx["retriever"]
    grafo = build_graph(llm, buscador, top_k=s.top_k)  # opciones por defecto, como run_eval
    filas = []
    for i, caso in enumerate(casos, 1):
        if modo == "oraculo":
            buscador.caso = caso
        llm.tomar()
        d = run_graph(grafo, caso["texto"])
        frag = (
            [
                {"id": e.fragment_id, "extracto": " ".join(e.texto.split())[:EXTRACTO]}
                for e in d.evidencias
            ]
            if modo == "oraculo"
            else [{"id": e.fragment_id} for e in d.evidencias]
        )
        filas.append(fila_caso(caso, d, ctx["por_criterio"], llm.tomar(), frag))
        print(
            f"  [{modo}] {i}/{len(casos)} {caso['id']} -> {d.dictamen} (gold {caso['esperado']['dictamen']})",
            flush=True,
        )
    return filas


def ejecutar(args) -> int:
    ctx = contexto(args)
    ctx_casos = {sp: ev.cargar_casos(ab.CASOS[sp], sp) for sp in SPLITS}
    args.out.mkdir(parents=True, exist_ok=True)
    for modo in MODOS:
        for sp in SPLITS:
            destino = ruta(args.out, args.fecha, modo, sp)
            if destino.exists():
                raise SystemExit(
                    f"{destino} ya existe: una ejecución por modo y conjunto; no se sobrescribe"
                )
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=RAIZ, capture_output=True, text=True
    ).stdout.strip()
    for modo in MODOS:
        for sp in SPLITS:
            casos = [c for c in ctx_casos[sp] if elegible(c, ctx["hojas"])][: args.limit]
            print(
                f"== {modo} / {sp}: {len(casos)} casos elegibles de {len(ctx_casos[sp])}",
                flush=True,
            )
            filas = ejecutar_modo(modo, casos, ctx)
            if modo == "top5":
                filas = [f for f in filas if f["hit5_v2"] is True]
            payload = {
                "modo": modo,
                "split": sp,
                "fecha": args.fecha,
                "commit": commit,
                "llm": ctx["llm"].name,
                "config": "hibrida_rerank",
                "n_elegibles": len(casos),
                "n_modo": len(filas),
                "por_caso": filas,
                "resumen": resumen(filas),
            }
            ruta(args.out, args.fecha, modo, sp).write_text(
                json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8"
            )
    return 0


def listar(args) -> int:
    ctx = contexto(args)
    for sp in SPLITS:
        todos = ev.cargar_casos(ab.CASOS[sp], sp)
        el = [c for c in todos if elegible(c, ctx["hojas"])]
        fondo = [c for c in todos if c["esperado"]["dictamen"] != "insuficiente"]
        print(f"{sp}: {len(todos)} casos, {len(fondo)} de fondo, {len(el)} elegibles")
        print("  fuera por gold ausente del corpus:", [c["id"] for c in fondo if c not in el])
        print(
            "  hojas gold por caso (min/max):",
            min(len(hojas_gold(c, ctx["hojas"])) for c in el),
            max(len(hojas_gold(c, ctx["hojas"])) for c in el),
        )
    return 0


def _ic(k, n):
    return comun.fila_ic(k, n) if n else "-"


def informe(args) -> int:
    datos = {
        (m, sp): json.loads(ruta(args.out, args.fecha, m, sp).read_text("utf-8"))
        for m in MODOS
        for sp in SPLITS
    }
    out = []
    for sp in SPLITS:
        out.append(f"### {sp}\n")
        out.append(
            "| Modo | n | Dictamen correcto | Abstención indebida | Cita v1 (sobre emitidos) | Cita v2 (sobre emitidos) | Correcto + cita v2 |\n|---|---:|---|---|---|---|---|"
        )
        for m in MODOS:
            r = datos[(m, sp)]["resumen"]
            out.append(
                f"| {m} | {r['n']} | {_ic(r['acierta'], r['n'])} | {_ic(r['abstiene'], r['n'])} | {_ic(r['cita_v1'], r['n_emitidos'])} | {_ic(r['cita_v2'], r['n_emitidos'])} | {_ic(r['acierta_y_cita_v2'], r['n'])} |"
            )
        out.append("")
        out.append("Motivo de abstención:\n")
        out.append("| Motivo | " + " | ".join(MODOS) + " |\n|---|" + "---:|" * len(MODOS))
        claves = [
            k for k in ab.ORDEN if any(k in datos[(m, sp)]["resumen"]["motivos"] for m in MODOS)
        ]
        claves += sorted(
            {k for m in MODOS for k in datos[(m, sp)]["resumen"]["motivos"]} - set(claves)
        )
        for k in claves:
            out.append(
                f"| {ab.DESCRIPCION.get(k, k)} | "
                + " | ".join(str(datos[(m, sp)]["resumen"]["motivos"].get(k, 0)) for m in MODOS)
                + " |"
            )
        out.append("")
        p = pareado(datos[("top5", sp)]["por_caso"], datos[("oraculo", sp)]["por_caso"])
        out.append(f"Pareado top5 -> oráculo (n = {p['n']} casos en ambos modos):\n")
        out.append(
            "| Criterio | acierta -> falla | falla -> acierta | ambos aciertan | ambos fallan |\n|---|---:|---:|---:|---:|"
        )
        for nom, clave in (
            ("Veredicto correcto", "veredicto"),
            ("Correcto + cita v2", "veredicto_y_cita_v2"),
        ):
            c = p[clave]
            out.append(
                f"| {nom} | {c['acierta_a_falla']} | {c['falla_a_acierta']} | {c['ambos_aciertan']} | {c['ambos_fallan']} |"
            )
        out.append("")
    out.append("### Fallos de formato de id dentro de las abstenciones del modo oráculo\n")
    out.append(
        "| Conjunto | evaluar 0 relevantes | de ellos, id válido salvo corchetes "
        "| citas no verificables | de ellas, id válido salvo corchetes |\n|---|---:|---:|---:|---:|"
    )
    for sp in SPLITS:
        fs = datos[("oraculo", sp)]["por_caso"]
        e0 = [f for f in fs if f["motivo_abstencion"] == "evaluar_0_relevantes"]
        cn = [f for f in fs if f["motivo_abstencion"] == "citas_no_verificables"]
        out.append(
            f"| {sp} | {len(e0)} | {sum(formato_ids(f) is True for f in e0)} "
            f"| {len(cn)} | {sum(formato_ids(f) is True for f in cn)} |"
        )
    texto = "\n".join(out)
    sys.stdout.reconfigure(encoding="utf-8")
    print(texto)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--listar", action="store_true", help="casos elegibles; sin LLM")
    g.add_argument("--ejecutar", action="store_true", help="una ejecución por modo y conjunto")
    g.add_argument("--informe", action="store_true", help="tablas en markdown desde los JSON")
    ap.add_argument("--out", type=Path, default=SALIDA)
    ap.add_argument("--fecha", default="2026-12-13")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--ollama-url", default=None)
    ap.add_argument("--llm-model", default=None)
    args = ap.parse_args(argv)
    return listar(args) if args.listar else ejecutar(args) if args.ejecutar else informe(args)


if __name__ == "__main__":
    raise SystemExit(main())
