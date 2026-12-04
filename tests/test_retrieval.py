import math
from pathlib import Path

import pytest

from conftest import make_leaf
from reclamaciones.ingest import ingest, leaf_nodes
from reclamaciones.metrics import hit_at_k, mrr, recall_at_k
from reclamaciones.providers import HashEmbedder
from reclamaciones.retrieval import HybridRetriever

DATA = Path(__file__).resolve().parents[1] / "data"


class VecStub:
    """Embedder con vectores a mano: separa lo léxico de lo semántico."""

    name = "stub"
    VECS = {"coche": [1.0, 0.0], "vehículo": [0.9, 0.1], "plazo": [0.0, 1.0]}

    def _v(self, t):
        for k, v in self.VECS.items():
            if k in t:
                return v
        return [0.5, 0.5]

    def embed_texts(self, texts):
        return [self._v(t) for t in texts]

    def embed_query(self, text):
        return self._v(text)


NODES = [
    make_leaf("B#a1.1", "El plazo de contestación es de un mes", "Orden A"),
    make_leaf("B#a2.1", "El vehículo debe devolverse al concesionario", "Orden B"),
    make_leaf("B#a3.1", "La comisión debe estar pactada expresamente", "Orden B"),
]


def test_hash_embedder_determinista_y_normalizado():
    e = HashEmbedder(dim=64)
    v1, v2 = e.embed_texts(["plazo de un mes", "plazo de un mes"])
    assert v1 == v2 and len(v1) == 64
    assert math.isclose(sum(x * x for x in v1), 1.0, rel_tol=1e-6)
    near, far = e.embed_query("plazo un mes"), e.embed_query("comisión pactada expresamente")
    assert sum(a * b for a, b in zip(v1, near, strict=True)) > sum(
        a * b for a, b in zip(v1, far, strict=True)
    )


def test_bm25_encuentra_el_apartado_por_palabras():
    r = HybridRetriever(NODES, VecStub(), mode="bm25")
    hits = r.retrieve("plazo de contestación", top_k=2)
    assert hits[0].node_id == "B#a1.1"
    assert hits[0].source == "bm25"


def test_vectorial_encuentra_lo_que_bm25_no_ve():
    r = HybridRetriever(NODES, VecStub(), mode="vector")
    assert r.retrieve("coche", top_k=1)[0].node_id == "B#a2.1"


def test_hibrido_fusiona_rrf_ambas_listas():
    r = HybridRetriever(NODES, VecStub(), mode="hybrid")
    ids = [h.node_id for h in r.retrieve("coche plazo", top_k=3)]
    assert {"B#a1.1", "B#a2.1"} <= set(ids)


def test_filtro_por_norma():
    r = HybridRetriever(NODES, VecStub(), mode="hybrid")
    hits = r.retrieve("plazo coche comisión", top_k=5, filters={"norma": "Orden B"})
    assert hits and all(h.metadata["norma"] == "Orden B" for h in hits)


class PromoteLast:
    """Reranker simulado: puntúa más alto lo que el retriever dejó peor."""

    name = "promote-last"

    def rerank(self, query, texts):
        return [float(i) for i in range(len(texts))]


def test_reranker_opcional_cambia_el_orden_solo_si_se_activa():
    base = HybridRetriever(NODES, VecStub(), mode="hybrid")
    with_rr = HybridRetriever(NODES, VecStub(), mode="hybrid", reranker=PromoteLast())
    q = "coche plazo comisión"
    a = [h.node_id for h in base.retrieve(q, top_k=3)]
    b = [h.node_id for h in with_rr.retrieve(q, top_k=3)]
    assert b == a[::-1]
    assert with_rr.retrieve(q, top_k=1)[0].source.endswith("+rerank")


def test_metricas():
    ranked = [["x", "y", "z"], ["a", "b", "c"]]
    gold = [{"y"}, {"c", "q"}]
    assert hit_at_k(ranked, gold, 1) == 0.0
    assert hit_at_k(ranked, gold, 3) == 1.0
    assert math.isclose(mrr(ranked, gold), (1 / 2 + 1 / 3) / 2)
    assert math.isclose(recall_at_k(ranked, gold, 3), (1 + 0.5) / 2)


@pytest.mark.skipif(not (DATA / "boe").exists(), reason="sin corpus")
def test_bm25_real_sobre_el_boe():
    leaves = leaf_nodes(ingest(DATA / "boe").nodes)
    r = HybridRetriever(leaves, HashEmbedder(), mode="bm25")
    hits = r.retrieve("plazo máximo del expediente de reclamación ante el Banco de España", top_k=5)
    assert any(h.metadata["boe_id"] == "BOE-A-2012-14363" for h in hits)
    assert all(h.metadata["derogado"] is False for h in hits)


def test_embedder_con_cache_en_disco(tmp_path):
    from reclamaciones.providers import CachedEmbedder

    class Counting(HashEmbedder):
        calls = 0

        def embed_texts(self, texts):
            Counting.calls += len(texts)
            return super().embed_texts(texts)

    f = tmp_path / "emb.json"
    CachedEmbedder(Counting(32), f).embed_texts(["uno", "dos"])
    CachedEmbedder(Counting(32), f).embed_texts(["uno", "dos", "tres"])
    assert Counting.calls == 3


def test_embedder_real_sin_modelos_falla_con_mensaje_claro():
    from reclamaciones.config import Settings
    from reclamaciones.errors import ModelUnavailable
    from reclamaciones.providers import make_embedder

    try:
        import llama_index.embeddings.huggingface  # noqa: F401

        pytest.skip("el extra [modelos] está instalado")
    except ImportError:
        pass
    with pytest.raises(ModelUnavailable, match="setup-modelos"):
        make_embedder(Settings(_env_file=None, embedder="hf"))


def test_modelos_hf_usan_fp16_solo_con_gpu(monkeypatch):
    torch = pytest.importorskip("torch")
    from reclamaciones.providers import kwargs_dispositivo

    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    assert kwargs_dispositivo() == {}
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    assert kwargs_dispositivo() == {"dtype": torch.float16}


def test_filtro_sin_nodos_devuelve_vacio_en_vez_de_fallar():
    for modo in ("bm25", "hybrid"):
        r = HybridRetriever(NODES, VecStub(), mode=modo)
        assert r.retrieve("plazo coche", top_k=3, filters={"norma": "No existe"}) == []


def test_filtro_con_valor_no_hashable_no_rompe():
    r = HybridRetriever(NODES, VecStub(), mode="bm25")
    hits = r.retrieve("plazo coche", top_k=3, filters={"norma": ["Orden B"]})
    assert hits == []  # una lista no es un valor de metadato válido: nada coincide


def test_consultas_extra_se_fusionan_con_rrf_y_traen_lo_que_la_principal_no_ve():
    r = HybridRetriever(NODES, HashEmbedder(), mode="bm25")
    solo = [h.node_id for h in r.retrieve("vehículo concesionario", top_k=1)]
    fus = [
        h.node_id
        for h in r.retrieve("vehículo concesionario", top_k=2, extra_queries=["plazo contestación"])
    ]
    assert solo == ["B#a2.1"]
    assert fus[0] == "B#a2.1" and "B#a1.1" in fus  # la principal manda; la extra aporta


def test_sin_consultas_extra_el_resultado_no_cambia():
    r = HybridRetriever(NODES, HashEmbedder(), mode="bm25")
    a = [h.node_id for h in r.retrieve("comisión pactada", top_k=3)]
    b = [h.node_id for h in r.retrieve("comisión pactada", top_k=3, extra_queries=[])]
    assert a == b


def test_wilson_coincide_con_valores_de_referencia():
    from reclamaciones.metrics import wilson

    lo, hi = wilson(5, 8)  # abstención 5/8 de la auditoría: [0,31-0,86]
    assert (round(lo, 2), round(hi, 2)) == (0.31, 0.86)
    lo, hi = wilson(19, 26)  # dictamen 0,73: [0,54-0,86]
    assert (round(lo, 2), round(hi, 2)) == (0.54, 0.86)
    assert wilson(0, 0) is None
    assert wilson(10, 10)[1] == 1.0 or wilson(10, 10)[1] > 0.99
