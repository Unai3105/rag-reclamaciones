"""Evalúa la recuperación por configuración: bm25, vectorial, híbrida y híbrida + reranker.

Uso: python eval/retrieval.py [--embedder hf|hash] [--reranker none|cross-encoder|overlap]
                              [--k 5] [--save eval/results/retrieval.json]

Imprime hit@1/3/5, MRR y recall@5 a nivel de artículo. Si el modelo real no está
instalado, la fila se marca «no disponible» (no se sustituye en silencio).
"""

import argparse
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reclamaciones.config import get_settings  # noqa: E402
from reclamaciones.errors import ModelUnavailable  # noqa: E402
from reclamaciones.ingest import ingest, leaf_nodes  # noqa: E402
from reclamaciones.metrics import hit_at_k, mrr, recall_at_k  # noqa: E402
from reclamaciones.providers import (  # noqa: E402
    CachedEmbedder,
    CrossEncoderReranker,
    HashEmbedder,
    HFEmbedder,
    OverlapReranker,
)
from reclamaciones.retrieval import HybridRetriever  # noqa: E402


def collapse(hits) -> list[str]:
    seen: list[str] = []
    for h in hits:
        if h.article_id not in seen:
            seen.append(h.article_id)
    return seen


def evaluate(retriever, questions, k_fetch: int = 20) -> dict:
    ranked = [collapse(retriever.retrieve(q["q"], top_k=k_fetch)) for q in questions]
    gold = [set(q["relevantes"]) for q in questions]
    return {
        "hit@1": hit_at_k(ranked, gold, 1),
        "hit@3": hit_at_k(ranked, gold, 3),
        "hit@5": hit_at_k(ranked, gold, 5),
        "mrr": mrr(ranked, gold),
        "recall@5": recall_at_k(ranked, gold, 5),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--embedder", choices=["hf", "hash"], default=None)
    ap.add_argument("--reranker", choices=["none", "cross-encoder", "overlap"], default=None)
    ap.add_argument("--save", type=Path)
    args = ap.parse_args()
    s = get_settings()
    questions = yaml.safe_load((ROOT / "eval/retrieval_gold.yaml").read_text("utf-8"))["preguntas"]
    leaves = leaf_nodes(
        ingest(s.data_dir / "boe", s.data_dir / "criterios.yaml", cache_dir=s.cache_dir).nodes
    )
    print(f"{len(questions)} preguntas, {len(leaves)} hojas indexadas\n")

    emb_kind = args.embedder or s.embedder
    try:
        inner = HashEmbedder() if emb_kind == "hash" else HFEmbedder(s.embed_model)
        embedder = CachedEmbedder(inner, s.cache_dir / f"emb-{inner.name.replace('/', '_')}.json")
    except ModelUnavailable as e:
        print(f"[embeddings reales no disponibles: {e}]\n[usando hash-embedder: SIN semántica]\n")
        embedder = CachedEmbedder(HashEmbedder(), s.cache_dir / "emb-hash-512.json")
    rr_kind = args.reranker or s.reranker
    reranker, rr_note = None, "no activado"
    try:
        if rr_kind == "cross-encoder":
            reranker = CrossEncoderReranker(s.reranker_model)
        elif rr_kind == "overlap":
            reranker = OverlapReranker()
    except ModelUnavailable as e:
        rr_note = f"no disponible ({e})"

    rows: dict[str, dict | str] = {}
    rows["bm25"] = evaluate(HybridRetriever(leaves, embedder, mode="bm25"), questions)
    rows[f"vector [{embedder.name}]"] = evaluate(
        HybridRetriever(leaves, embedder, mode="vector"), questions
    )
    rows[f"hybrid (bm25+vector, RRF) [{embedder.name}]"] = evaluate(
        HybridRetriever(leaves, embedder, mode="hybrid"), questions
    )
    label = f"hybrid + rerank [{reranker.name if reranker else rr_kind}]"
    rows[label] = (
        evaluate(HybridRetriever(leaves, embedder, reranker=reranker, mode="hybrid"), questions)
        if reranker
        else f"no ejecutado: {rr_note}"
    )

    cols = ["hit@1", "hit@3", "hit@5", "mrr", "recall@5"]
    print(f"{'configuración':58s}" + "".join(f"{c:>9s}" for c in cols))
    for name, r in rows.items():
        if isinstance(r, str):
            print(f"{name:58s}{r}")
        else:
            print(f"{name:58s}" + "".join(f"{r[c]:9.3f}" for c in cols))
    if args.save:
        args.save.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "n_preguntas": len(questions),
            "embedder": embedder.name,
            "reranker": reranker.name if reranker else None,
            "filas": rows,
        }
        args.save.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
