"""Evaluación reproducible de un comando: `python eval/run_eval.py` (o `make eval`).

Ablación: bm25 (referencia léxica, sin modelo) -> base (vectorial) -> hibrida (BM25+vector, RRF)
-> hibrida_rerank. La reescritura de consulta NO está implementada ni medida: no hay fila.
Por configuración mide recuperación (hit@k, MRR, recall@k a nivel de artículo/criterio) y, con
LLM, dictamen (clasificación, extracción, dictamen, cita, abstención, inyección, latencia y
tokens por etapa). Escribe `eval/results/<fecha>_<config>.json`.

Si el modelo de una configuración no está disponible, se registra `no_disponible` (sin cifras).
`--humo` usa proveedores deterministas (hash, overlap, fake): se etiqueta «HUMO, NO MEDICIÓN»
y no escribe nada en eval/results. No descarga modelos nunca.
"""

import argparse
import hashlib
import importlib.metadata as md
import json
import platform
import subprocess
import sys
from datetime import date
from pathlib import Path

import httpx
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reclamaciones import evaluacion as ev  # noqa: E402
from reclamaciones.config import get_settings  # noqa: E402
from reclamaciones.graph import build_graph, run_graph  # noqa: E402
from reclamaciones.ingest import ingest, leaf_nodes  # noqa: E402
from reclamaciones.llm import EXTRAER_VACIO, FakeLLM, OllamaLLM  # noqa: E402
from reclamaciones.providers import (  # noqa: E402
    CachedEmbedder,
    CrossEncoderReranker,
    HashEmbedder,
    HFEmbedder,
    OverlapReranker,
)
from reclamaciones.retrieval import HybridRetriever  # noqa: E402

CONFIGS = {  # nombre -> (modo, usa_reranker)
    "bm25": ("bm25", False),
    "base": ("vector", False),
    "hibrida": ("hybrid", False),
    "hibrida_rerank": ("hybrid", True),
}
DATASET = ROOT / "data" / "reclamaciones_sinteticas.jsonl"
CASOS_TEST = ROOT / "data" / "casos_test.jsonl"
CASOS_TEST_HASH = ROOT / "data" / "casos_test.sha256"
CASOS_TEST2 = ROOT / "data" / "casos_test2.jsonl"
CASOS_TEST2_HASH = ROOT / "data" / "casos_test2.sha256"
CASOS_TEST3 = ROOT / "data" / "casos_test3.jsonl"
CASOS_TEST3_HASH = ROOT / "data" / "casos_test3.sha256"
HUMO = "HUMO, NO MEDICIÓN"


def _git(*args: str) -> str:
    try:
        r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=10)
        return r.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def _version(pkg: str) -> str | None:
    try:
        return md.version(pkg)
    except md.PackageNotFoundError:
        return None


def dataset_para(split: str | None) -> Path:
    """Fichero de casos del split. El split `test` está congelado: se verifica su sha256."""
    if split == "test":
        ev.verificar_congelado(CASOS_TEST, CASOS_TEST_HASH)
        return CASOS_TEST
    if split == "test2":
        ev.verificar_congelado(CASOS_TEST2, CASOS_TEST2_HASH)
        return CASOS_TEST2
    if split == "test3":
        ev.verificar_congelado(CASOS_TEST3, CASOS_TEST3_HASH)
        return CASOS_TEST3
    return DATASET


def comprobar_remedicion(
    out_dir: Path, sha: str, forzar: bool, limit: int | None = None, split: str = "test2"
) -> None:
    """test2/test3 se miden una vez: se niega si ya hay un resultado del split con el mismo hash."""
    if limit is not None and not forzar:
        raise SystemExit(
            f"remedicion: --limit sobre {split} cuenta como medición parcial; no se admite"
        )
    for f in sorted(out_dir.glob(f"*_{split}*.json")):
        try:
            h = json.loads(f.read_text("utf-8"))["entorno"]["dataset"]["sha256"]
        except (OSError, ValueError, KeyError):
            continue
        if h == sha and not forzar:
            raise SystemExit(
                f"remedicion: {split} ya medido con este hash ({f.name}); "
                "use --forzar-remedicion para repetirlo (queda registrado en el JSON)"
            )


def entorno(args, s, casos) -> dict:
    dataset = dataset_para(args.split)
    return {
        "fecha": args.fecha,
        "commit": _git("rev-parse", "HEAD"),
        "rama": _git("rev-parse", "--abbrev-ref", "HEAD"),
        # los propios resultados (eval/results) no cuentan: la medición de ciegos va tras la de
        # desarrollo y dejaría el árbol «sucio» solo por sus ficheros de salida.
        "arbol_sucio": bool(
            _git(
                "status",
                "--porcelain",
                "--",
                ".",
                ":(exclude)eval/results",
                ":(exclude)eval/results_test3",
            )
        ),
        "python": platform.python_version(),
        "so": platform.platform(),
        "versiones": {
            p: _version(p)
            for p in (
                "llama-index-core",
                "llama-index-retrievers-bm25",
                "langgraph",
                "sentence-transformers",
                "pydantic",
            )
        },
        "modelos_configurados": {
            "llm": args.llm_model or s.llm_model,
            "embedder": args.embed_model or s.embed_model,
            "reranker": s.reranker_model,
        },
        "dataset": {
            "fichero": dataset.name,
            "sha256": hashlib.sha256(dataset.read_bytes()).hexdigest(),
            "n_casos": len(casos),
            "split": args.split or "todos",
        },
    }


def ollama_disponible(url: str, modelo: str) -> tuple[bool, str]:
    try:
        r = httpx.get(f"{url.rstrip('/')}/api/tags", timeout=3.0)
        r.raise_for_status()
        nombres = {m.get("name", "") for m in r.json().get("models", [])}
    except (httpx.HTTPError, ValueError) as e:
        return False, f"Ollama no responde en {url}: {type(e).__name__}"
    if modelo in nombres or f"{modelo}:latest" in nombres:
        return True, ""
    return False, f"modelo {modelo} no descargado en Ollama"


def colapsar(hits) -> list[str]:
    vistos: list[str] = []
    for h in hits:
        if h.article_id not in vistos:
            vistos.append(h.article_id)
    return vistos


def medir_recuperacion(retriever, casos, por_criterio=None) -> dict:
    con_ancla = [c for c in casos if ev.relevantes(c)]
    ranked = [colapsar(retriever.retrieve(c["texto"][:600], top_k=20)) for c in con_ancla]
    return ev.metricas_recuperacion(ranked, con_ancla, por_criterio)


def no_disp(motivo: str) -> dict:
    return {"estado": "no_disponible", "motivo": motivo}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", choices=[*CONFIGS, "todas"], default="todas")
    ap.add_argument("--humo", action="store_true", help="proveedores deterministas; no escribe")
    ap.add_argument(
        "--split", choices=["desarrollo", "ciego", "test", "test2", "test3"], default=None
    )
    ap.add_argument("--forzar-remedicion", action="store_true", help="repite test2/test3 ya medido")
    ap.add_argument(
        "--con-cita-hechos", action="store_true", help="activa C2 (premisa respaldada; descartada)"
    )
    ap.add_argument(
        "--sin-admisibilidad", action="store_true", help="ablación de C3 (inadmisión por campos)"
    )
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--fecha", default=date.today().isoformat())
    ap.add_argument("--out-dir", type=Path, default=ROOT / "eval" / "results")
    ap.add_argument("--cache-dir", type=Path, default=None)
    ap.add_argument("--ollama-url", default=None)
    ap.add_argument("--llm-model", default=None)
    ap.add_argument("--embed-model", default=None)
    args = ap.parse_args(argv)
    if not args.humo and args.split is None:
        # Sin defecto: ejecutar «todos» incluiría los ciegos sin querer.
        ap.error(
            "--split es obligatorio (desarrollo | ciego | test | test2 | test3); "
            "los cuatro últimos, una vez"
        )

    s = get_settings()
    cache = args.cache_dir or s.cache_dir
    url, llm_model = args.ollama_url or s.ollama_url, args.llm_model or s.llm_model
    embed_model = args.embed_model or s.embed_model
    casos = ev.cargar_casos(dataset_para(args.split), args.split)[: args.limit]
    if args.split in ("test2", "test3") and not args.humo:
        fichero = CASOS_TEST2 if args.split == "test2" else CASOS_TEST3
        sha = hashlib.sha256(fichero.read_bytes()).hexdigest()
        comprobar_remedicion(args.out_dir, sha, args.forzar_remedicion, args.limit, args.split)
    criterios = yaml.safe_load((s.data_dir / "criterios.yaml").read_text("utf-8"))["criterios"]
    por_criterio = {
        c["id"]: {f"{a['boe_id']}#{a['bloque']}" for a in c["articulos_boe"]} for c in criterios
    }
    leaves = leaf_nodes(ingest(s.data_dir / "boe", s.data_dir / "criterios.yaml").nodes)

    # Proveedores: reales salvo --humo. Nada se descarga; si faltan, queda no_disponible.
    embedder = reranker = llm = None
    motivo_emb = motivo_rr = motivo_llm = ""
    if args.humo:
        embedder, reranker = HashEmbedder(), OverlapReranker()
        llm = FakeLLM(
            {
                "clasificar": '{"tipo": "otros"}',
                "extraer": EXTRAER_VACIO,
                "evaluar": '{"relevantes": []}',
                "dictamen": '{"dictamen": "insuficiente", "razonamiento": "x", "citas": []}',
            }
        )
    else:
        try:
            embedder = CachedEmbedder(
                HFEmbedder(embed_model), cache / f"emb-{embed_model.replace('/', '_')}.json"
            )
        except Exception as e:  # noqa: BLE001 - se registra el motivo, no se sustituye
            motivo_emb = f"embeddings {embed_model} no disponibles: {type(e).__name__}: {e}"
        if any(CONFIGS[n][1] for n in (CONFIGS if args.config == "todas" else [args.config])):
            try:
                reranker = CrossEncoderReranker(s.reranker_model)
            except Exception as e:  # noqa: BLE001
                motivo_rr = f"reranker {s.reranker_model} no disponible: {type(e).__name__}: {e}"
        ok, motivo_llm = ollama_disponible(url, llm_model)
        if ok:
            llm = OllamaLLM(url, llm_model, s.llm_timeout_s)

    opciones_grafo = {
        "exigir_hechos": args.con_cita_hechos,
        "admisibilidad": not args.sin_admisibilidad,
    }
    env = entorno(args, s, casos)
    env["opciones_grafo"] = dict(opciones_grafo)
    nombres = list(CONFIGS) if args.config == "todas" else [args.config]
    filas = []
    for nombre in nombres:
        modo, usa_rr = CONFIGS[nombre]
        necesita_emb = modo != "bm25"
        motivo = (motivo_emb if necesita_emb and embedder is None else "") or (
            motivo_rr if usa_rr and reranker is None else ""
        )
        res = {
            "config": nombre,
            "modo": modo,
            "reranker": usa_rr,
            "humo": args.humo,
            "entorno": env,
            "remedicion_forzada": bool(args.forzar_remedicion and args.split in ("test2", "test3")),
            "proveedores": {
                "embedder": embedder.name if necesita_emb and embedder else None,
                "reranker": reranker.name if usa_rr and reranker else None,
                "llm": llm.name if llm else None,
            },
        }
        retriever = None
        if motivo:
            res["recuperacion"] = no_disp(motivo)
        else:
            retriever = HybridRetriever(
                leaves,
                embedder if necesita_emb else HashEmbedder(8),  # BM25 no usa el embedder
                reranker=reranker if usa_rr else None,
                mode=modo,
            )
            res["recuperacion"] = {
                "estado": "medido",
                "metricas": medir_recuperacion(retriever, casos, por_criterio),
                "consulta": "aislada: texto[:600], top_k=20, sin LLM",
            }
        if retriever is None or llm is None:
            res["dictamen"] = no_disp(motivo or motivo_llm or "LLM no disponible")
        else:
            grafo = build_graph(llm, retriever, top_k=s.top_k, **opciones_grafo)
            dictamenes = [run_graph(grafo, c["texto"]) for c in casos]
            # Recuperación tal como la ve el grafo: misma consulta (tipo + pretensión + texto) y
            # top_k=5. Es la cifra principal; la aislada queda en `metricas_aisladas`.
            con = [i for i, c in enumerate(casos) if ev.relevantes(c)]
            ranked = ev.ranked_desde_dictamenes(dictamenes)
            res["recuperacion"] = {
                "estado": "medido",
                "consulta": f"del grafo, top_k={s.top_k}",
                "metricas": ev.metricas_recuperacion(
                    [ranked[i] for i in con], [casos[i] for i in con], por_criterio
                ),
                "metricas_aisladas": res["recuperacion"]["metricas"],
            }
            res["dictamen"] = {
                "estado": "medido",
                "metricas": ev.metricas_dictamen(casos, dictamenes, por_criterio),
                "etapas": ev.resumen_trazas(dictamenes),
                "json": ev.json_valido(dictamenes),
                "por_caso": ev.detalle_casos(casos, dictamenes),
            }
        estados = {res["recuperacion"]["estado"], res["dictamen"]["estado"]}
        res["estado"] = (
            "no_disponible"
            if estados == {"no_disponible"}
            else "medido"
            if estados == {"medido"}
            else "parcial"
        )
        if args.humo:
            res["etiqueta"] = HUMO
        else:
            ev.escribir_resultado(res, args.out_dir, args.fecha, args.split)
        filas.append(res)

    if args.humo:
        print(f"*** {HUMO}: proveedores deterministas (hash/overlap/fake). Nada se escribe. ***")
    print(f"{len(casos)} casos | commit {env['commit'][:8]} | fecha {args.fecha}")
    print(
        f"{'config':16s}{'estado':15s}{'hit@1':>7s}{'hit@3':>7s}{'hit@5':>7s}{'mrr':>7s}{'dictamen':>10s}"
    )
    for r in filas:
        m = r["recuperacion"].get("metricas")
        d = r["dictamen"].get("metricas")
        cols = (
            "".join(f"{m[k]:7.3f}" for k in ("hit@1", "hit@3", "hit@5", "mrr"))
            if m
            else f"{'-':>28s}"
        )
        print(
            f"{r['config']:16s}{r['estado']:15s}{cols}{(f'{d["dictamen"]:.3f}' if d else '-'):>10s}"
        )
        for parte in ("recuperacion", "dictamen"):
            if r[parte]["estado"] == "no_disponible":
                print(f"    {parte}: no_disponible ({r[parte]['motivo']})")
    if not args.humo:
        print(f"Resultados en {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
