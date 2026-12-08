"""Fachada: ingesta + recuperación + LLM + grafo, con degradación definida sin modelos."""

from reclamaciones.config import Settings, get_settings
from reclamaciones.graph import build_graph, run_graph
from reclamaciones.ingest import ingest, leaf_nodes
from reclamaciones.llm import LLM, make_llm
from reclamaciones.providers import make_embedder, make_reranker
from reclamaciones.retrieval import Hit, HybridRetriever
from reclamaciones.schemas import Dictamen


class Servicio:
    def __init__(self, retriever: HybridRetriever, llm: LLM, top_k: int, alertas: list[str]):
        self.retriever, self.llm, self.top_k, self.alertas = retriever, llm, top_k, alertas
        self._graph = build_graph(llm, retriever, top_k=top_k)

    @classmethod
    def desde_settings(cls, s: Settings | None = None) -> "Servicio":
        s = s or get_settings()
        res = ingest(s.data_dir / "boe", s.data_dir / "criterios.yaml", cache_dir=s.cache_dir)
        leaves = leaf_nodes(res.nodes)
        alertas: list[str] = []
        try:
            embedder = make_embedder(s)
            mode = "hybrid"
        except Exception:  # noqa: BLE001 - extra sin instalar, modelo sin descargar o sin red
            embedder, mode = None, "bm25"
            alertas.append("recuperacion_solo_bm25")  # embeddings reales no disponibles
        reranker = None
        try:
            reranker = make_reranker(s)
        except Exception:  # noqa: BLE001
            alertas.append("reranker_no_disponible")
        if embedder is None:  # el modo bm25 no usa el embedder; se pasa uno nulo
            from reclamaciones.providers import HashEmbedder

            embedder = HashEmbedder(8)
        retriever = HybridRetriever(
            leaves, embedder, reranker=reranker, mode=mode, candidate_k=s.candidate_k
        )
        return cls(retriever, make_llm(s), s.top_k, alertas)

    def llm_disponible(self) -> bool:
        ping = getattr(self.llm, "disponible", None)
        return True if ping is None else bool(ping())

    def buscar(self, consulta: str, top_k: int | None = None) -> list[Hit]:
        return self.retriever.retrieve(consulta, top_k=top_k or self.top_k)

    @property
    def grafo(self):
        return self._graph

    def dictaminar(self, reclamacion: str) -> Dictamen:
        return self.anotar(run_graph(self._graph, reclamacion))

    def anotar(self, out: Dictamen) -> Dictamen:
        """Añade las alertas del servicio (modo degradado) al dictamen."""
        if self.alertas:
            out.alertas = list(dict.fromkeys(self.alertas + out.alertas))
            if "recuperacion_solo_bm25" in self.alertas:
                out.servicio_degradado = True
        return out
