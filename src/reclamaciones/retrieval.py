"""Recuperación con LlamaIndex: BM25 + vectorial, fusión RRF y reranker opcional."""

from dataclasses import dataclass
from typing import Any, Literal

import Stemmer
from llama_index.core import QueryBundle, VectorStoreIndex
from llama_index.core.llms import MockLLM
from llama_index.core.postprocessor.types import BaseNodePostprocessor
from llama_index.core.retrievers import QueryFusionRetriever
from llama_index.core.schema import BaseNode, NodeWithScore
from llama_index.core.vector_stores import FilterOperator, MetadataFilter, MetadataFilters
from llama_index.retrievers.bm25 import BM25Retriever

from reclamaciones.providers import Embedder, LlamaEmbedderAdapter, Reranker

Mode = Literal["bm25", "vector", "hybrid"]


@dataclass
class Hit:
    node_id: str
    score: float
    text: str
    metadata: dict[str, Any]
    source: str  # bm25 | vector | hybrid, con sufijo +rerank si se aplicó el reranker

    @property
    def article_id(self) -> str:
        return f"{self.metadata['boe_id']}#{self.metadata['bloque']}"


class RerankPostprocessor(BaseNodePostprocessor):
    reranker: Any

    def _postprocess_nodes(
        self, nodes: list[NodeWithScore], query_bundle: QueryBundle | None = None
    ) -> list[NodeWithScore]:
        if not nodes or query_bundle is None:
            return nodes
        scores = self.reranker.rerank(query_bundle.query_str, [n.node.get_content() for n in nodes])
        ranked = [NodeWithScore(node=n.node, score=s) for n, s in zip(nodes, scores, strict=True)]
        return sorted(ranked, key=lambda n: n.score or 0.0, reverse=True)


def _filters(filters: dict[str, Any] | None) -> MetadataFilters | None:
    if not filters:
        return None
    return MetadataFilters(
        filters=[
            MetadataFilter(key=k, value=v, operator=FilterOperator.EQ) for k, v in filters.items()
        ]
    )


class HybridRetriever:
    def __init__(
        self,
        nodes: list[BaseNode],
        embedder: Embedder,
        reranker: Reranker | None = None,
        mode: Mode = "hybrid",
        candidate_k: int = 20,
    ):
        self.mode, self.candidate_k = mode, candidate_k
        self._nodes = nodes
        self._stemmer = Stemmer.Stemmer("spanish")
        self._postproc = RerankPostprocessor(reranker=reranker) if reranker else None
        self._bm25_cache: dict[tuple, BM25Retriever] = {}
        self._vindex = (
            VectorStoreIndex(nodes=nodes, embed_model=LlamaEmbedderAdapter(inner=embedder))
            if mode in ("vector", "hybrid")
            else None
        )

    def _bm25(self, k: int, filters: dict[str, Any] | None) -> BM25Retriever | None:
        key = tuple(sorted((k, repr(v)) for k, v in (filters or {}).items()))
        if key not in self._bm25_cache:  # el índice se construye una vez por combinación de filtros
            # Se indexan solo los nodos que cumplen el filtro: la máscara de pesos de BM25
            # devolvería nodos filtrados con puntuación 0 al rellenar el top-k.
            subset = [n for n in self._nodes if all(repr(n.metadata.get(a)) == v for a, v in key)]
            if not subset:
                return None
            self._bm25_cache[key] = BM25Retriever(
                nodes=subset, stemmer=self._stemmer, language="spanish", similarity_top_k=1
            )
        r = self._bm25_cache[key]
        r.similarity_top_k = min(k, int(r.bm25.scores["num_docs"]))
        return r

    def _vector(self, k: int, filters: MetadataFilters | None):
        return self._vindex.as_retriever(similarity_top_k=k, filters=filters)

    def retrieve(
        self, query: str, top_k: int = 5, filters: dict[str, Any] | None = None
    ) -> list[Hit]:
        mf = _filters(filters)
        bm25 = (
            None
            if self.mode == "vector"
            else self._bm25(max(self.candidate_k if self._postproc else top_k, top_k), filters)
        )
        if self.mode != "vector" and bm25 is None:  # ningún nodo cumple el filtro
            return []
        k = self.candidate_k if self._postproc else top_k
        k = max(k, top_k)
        if self.mode == "bm25":
            found = bm25.retrieve(query)
        elif self.mode == "vector":
            found = self._vector(k, mf).retrieve(query)
        else:
            fusion = QueryFusionRetriever(
                [bm25, self._vector(k, mf)],
                similarity_top_k=k,
                num_queries=1,
                mode="reciprocal_rerank",
                use_async=False,
                llm=MockLLM(),
            )
            found = fusion.retrieve(query)
        source = self.mode
        if self._postproc:
            found = self._postproc.postprocess_nodes(found, QueryBundle(query))
            source += "+rerank"
        return [
            Hit(
                n.node.node_id,
                float(n.score or 0.0),
                n.node.get_content(),
                dict(n.node.metadata),
                source,
            )
            for n in found[:top_k]
        ]
