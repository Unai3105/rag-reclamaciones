import json
from pathlib import Path

import pytest
from llama_index.core.schema import NodeRelationship

from reclamaciones.ingest import (
    BOEReader,
    ingest,
    leaf_nodes,
)

DATA = Path(__file__).resolve().parents[1] / "data"

META = {
    "boe_id": "BOE-A-0000-1",
    "norma": "Norma X",
    "titulo": "Norma de prueba",
    "url_fuente": "https://www.boe.es/x",
    "fecha_descarga": "2026-12-03T00:00:00Z",
    "atribucion": "Fuente de los datos: Agencia Estatal Boletín Oficial del Estado",
    "aviso": "Texto consolidado informativo, no oficial",
    "licencia_url": "https://www.boe.es/informacion/aviso_legal/",
}


def P(cls, text):
    return {"cls": cls, "text": text}


def mini_norm(tmp_path):
    blocks = [
        {
            "id": "t1",
            "tipo": "encabezado",
            "titulo": "",
            "vigencia": "20040101",
            "paragraphs": [P("titulo_num", "TÍTULO I"), P("titulo_tit", "Disposiciones")],
        },
        {
            "id": "a1",
            "tipo": "precepto",
            "titulo": "Artículo 1",
            "vigencia": "20040101",
            "paragraphs": [
                P("articulo", "Artículo 1. Objeto."),
                P("parrafo", "1. Primer apartado con texto suficiente."),
                P("parrafo", "a) Una letra del primero."),
                P("parrafo", "2. Segundo apartado con otro texto."),
            ],
        },
        {
            "id": "a2",
            "tipo": "precepto",
            "titulo": "Artículo 2",
            "vigencia": "20040101",
            "paragraphs": [
                P("articulo", "Artículo 2. Sin apartados."),
                P("parrafo", "Texto único del artículo segundo."),
            ],
        },
        {
            "id": "a3",
            "tipo": "precepto",
            "titulo": "Artículo 3",
            "vigencia": "20040101",
            "paragraphs": [P("articulo", "Artículo 3. Antiguo."), P("parrafo", "(Derogado)")],
        },
        {
            "id": "a4",
            "tipo": "precepto",
            "titulo": "Artículo 4",
            "vigencia": "20040101",
            "paragraphs": [
                P("articulo", "Artículo 4. Repetido."),
                P("parrafo", "Texto único del artículo segundo."),
            ],
        },
    ]
    d = tmp_path / "boe"
    d.mkdir()
    (d / "BOE-A-0000-1.json").write_text(
        json.dumps({"meta": META, "blocks": blocks}, ensure_ascii=False), encoding="utf-8"
    )
    return d


def test_reader_un_documento_por_articulo_con_jerarquia(tmp_path):
    docs = BOEReader().load_data(mini_norm(tmp_path))
    assert [d.doc_id for d in docs] == [f"BOE-A-0000-1#a{i}" for i in (1, 2, 3, 4)]
    assert docs[0].metadata["titulo_seccion"] == "TÍTULO I. Disposiciones"


def test_nodos_norma_articulo_apartado(tmp_path):
    nodes = ingest(mini_norm(tmp_path), cache_dir=None).nodes
    by_id = {n.node_id: n for n in nodes}
    assert by_id["BOE-A-0000-1"].metadata["nivel"] == "norma"
    art = by_id["BOE-A-0000-1#a1"]
    assert art.metadata["nivel"] == "articulo"
    ap1, ap2 = by_id["BOE-A-0000-1#a1.1"], by_id["BOE-A-0000-1#a1.2"]
    assert "a) Una letra del primero." in ap1.text  # las letras quedan dentro de su apartado
    assert ap2.text.startswith("2. Segundo")
    assert ap1.relationships[NodeRelationship.PARENT].node_id == art.node_id
    assert {c.node_id for c in art.relationships[NodeRelationship.CHILD]} == {
        ap1.node_id,
        ap2.node_id,
    }
    assert art.relationships[NodeRelationship.PARENT].node_id == "BOE-A-0000-1"


def test_articulo_sin_apartados_es_hoja_y_derogado_se_marca(tmp_path):
    res = ingest(mini_norm(tmp_path), cache_dir=None)
    by_id = {n.node_id: n for n in res.nodes}
    assert by_id["BOE-A-0000-1#a3"].metadata["derogado"] is True
    leaves = {n.node_id for n in leaf_nodes(res.nodes)}
    assert "BOE-A-0000-1#a2" in leaves
    assert "BOE-A-0000-1#a1" not in leaves
    assert "BOE-A-0000-1#a3" not in leaves  # un artículo derogado no se recupera


def test_dedupe_de_hojas_con_texto_identico(tmp_path):
    res = ingest(mini_norm(tmp_path), cache_dir=None)
    ids = {n.node_id for n in res.nodes}
    assert "BOE-A-0000-1#a2" in ids
    assert "BOE-A-0000-1#a4" not in ids
    assert res.duplicates_removed == 1
    kept = next(n for n in res.nodes if n.node_id == "BOE-A-0000-1#a2")
    assert kept.metadata["alias_ids"] == ["BOE-A-0000-1#a4"]


def test_todo_nodo_tiene_metadatos_de_procedencia(tmp_path):
    for n in ingest(mini_norm(tmp_path), cache_dir=None).nodes:
        for k in ("boe_id", "norma", "nivel", "url_fuente", "fecha_descarga", "atribucion"):
            assert n.metadata.get(k), (n.node_id, k)


def test_idempotente_y_cache(tmp_path):
    d = mini_norm(tmp_path)
    c = tmp_path / "cache"
    r1 = ingest(d, cache_dir=c)
    r2 = ingest(d, cache_dir=c)
    assert [(n.node_id, n.text) for n in r1.nodes] == [(n.node_id, n.text) for n in r2.nodes]
    assert r2.cache_hit is True and r1.cache_hit is False


@pytest.mark.skipif(not (DATA / "boe").exists(), reason="sin corpus")
def test_corpus_real_recuento_coherente():
    res = ingest(DATA / "boe", cache_dir=None)
    n_norm = sum(n.metadata["nivel"] == "norma" for n in res.nodes)
    arts = [n for n in res.nodes if n.metadata["nivel"] == "articulo"]
    aps = [n for n in res.nodes if n.metadata["nivel"] == "apartado"]
    expected_preceptos = sum(
        1
        for f in (DATA / "boe").glob("*.json")
        for b in json.loads(f.read_text(encoding="utf-8"))["blocks"]
        if b["tipo"] == "precepto"
    )
    assert n_norm == 7
    assert expected_preceptos - res.duplicates_removed <= len(arts) <= expected_preceptos
    assert len(aps) > len(arts) // 2
    assert len({n.node_id for n in res.nodes}) == len(res.nodes)
    assert sum(1 for n in arts if n.metadata["derogado"]) >= 10


def test_el_titulo_del_articulo_entra_en_el_texto_a_embeber(tmp_path):
    from llama_index.core.schema import MetadataMode

    nodes = ingest(mini_norm(tmp_path), cache_dir=None).nodes
    ap = next(n for n in nodes if n.node_id == "BOE-A-0000-1#a1.1")
    content = ap.get_content(metadata_mode=MetadataMode.EMBED)
    assert "Objeto." in content and "Norma X" in content
    assert "url_fuente" not in content and "fecha_descarga" not in content


def test_criterios_se_ingieren_como_hojas_con_procedencia(tmp_path):
    crit = tmp_path / "criterios.yaml"
    crit.write_text(
        "criterios:\n"
        "  - id: CR-99\n    tema: comisiones\n    regla: Regla de prueba.\n"
        "    resultado_si_se_cumple: procede\n"
        "    fuente: {tipo: bde, titulo: Memoria X, url: 'https://bde.es/x', edicion: M, "
        "fecha_consulta: '2026-12-03'}\n"
        "    articulos_boe:\n"
        "      - {boe_id: BOE-A-0000-1, bloque: a1, articulo: 'Artículo 1'}\n",
        encoding="utf-8",
    )
    res = ingest(mini_norm(tmp_path), criterios_path=crit, cache_dir=None)
    n = next(x for x in res.nodes if x.node_id == "CR-99")
    assert n.metadata["nivel"] == "criterio"
    assert "Regla de prueba." in n.text and "procede" in n.text
    assert n.metadata["url_fuente"] == "https://bde.es/x"
    assert n.metadata["articulos_relacionados"] == ["BOE-A-0000-1#a1"]
    assert n in leaf_nodes(res.nodes)
    for k in ("boe_id", "norma", "atribucion", "fecha_descarga"):
        assert n.metadata[k]
    assert res.counts["criterio"] == 1
