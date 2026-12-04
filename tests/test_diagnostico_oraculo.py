"""Diagnóstico oráculo (eval/diagnostico/oraculo.py): selección, buscador oráculo y pareado."""

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

_dir = Path(__file__).resolve().parents[1] / "eval" / "diagnostico"
sys.path.insert(0, str(_dir))
_spec = importlib.util.spec_from_file_location("oraculo", _dir / "oraculo.py")
orc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(orc)


def _hoja(nid):
    return SimpleNamespace(node_id=nid, metadata={"norma": "N"}, get_content=lambda: f"texto {nid}")


HOJAS = [_hoja("B#a1.1"), _hoja("B#a1.2"), _hoja("B#a2"), _hoja("CR-01")]


def _caso(dictamen="procede", articulos=("B#a1",), criterios=()):
    e = {"dictamen": dictamen, "articulos": list(articulos), "criterios": list(criterios)}
    return {"esperado": e}


def test_hojas_gold_incluye_todas_las_hojas_del_articulo_y_ningun_distractor():
    ids = [n.node_id for n in orc.hojas_gold(_caso(), HOJAS)]
    assert ids == ["B#a1.1", "B#a1.2"]


def test_hojas_gold_criterio():
    ids = [n.node_id for n in orc.hojas_gold(_caso(articulos=(), criterios=("CR-01",)), HOJAS)]
    assert ids == ["CR-01"]


def test_elegible_excluye_insuficiente_y_gold_ausente():
    assert orc.elegible(_caso(), HOJAS)
    assert not orc.elegible(_caso("insuficiente"), HOJAS)
    assert not orc.elegible(_caso(articulos=("B#a9",)), HOJAS)
    assert not orc.elegible(_caso(articulos=()), HOJAS)
    assert not orc.elegible(_caso(articulos=("B#a1", "B#a9")), HOJAS)


def test_retriever_oraculo_ignora_top_k_y_consulta():
    r = orc.RetrieverOraculo(HOJAS)
    r.caso = _caso(articulos=("B#a1", "B#a2"))
    hits = r.retrieve("lo que sea", top_k=1)
    assert [h.node_id for h in hits] == ["B#a1.1", "B#a1.2", "B#a2"]
    assert hits[0].text == "texto B#a1.1" and hits[0].metadata["norma"] == "N"


def _f(i, acierta, cita=True):
    return {"id": i, "acierta": acierta, "cita_v2": cita}


def test_pareado_cuenta_ambas_direcciones_solo_en_comunes():
    a = [_f("1", True), _f("2", False), _f("3", True), _f("4", False), _f("solo-a", True)]
    b = [_f("1", False), _f("2", True), _f("3", True), _f("4", False), _f("solo-b", True)]
    p = orc.pareado(a, b)
    assert p["n"] == 4
    v = p["veredicto"]
    assert list(v.values()) == [1, 1, 1, 1]


def test_pareado_veredicto_y_cita():
    a = [_f("1", True, True)]
    b = [_f("1", True, False)]
    assert orc.pareado(a, b)["veredicto_y_cita_v2"]["acierta_a_falla"] == 1
    assert orc.pareado(a, b)["veredicto"]["ambos_aciertan"] == 1


def test_grafo_con_oraculo_y_llm_registrado_da_veredicto_con_solo_gold():
    import json

    from reclamaciones.graph import build_graph, run_graph
    from reclamaciones.llm import EXTRAER_VACIO, FakeLLM

    frag = "Será imprescindible acreditar la reclamación previa ante la entidad"
    hojas = [
        SimpleNamespace(node_id="B#a1", metadata={"norma": "N"}, get_content=lambda: frag),
        _hoja("B#a2"),
    ]
    fake = FakeLLM(
        {
            "clasificar": '{"tipo": "otros"}',
            "extraer": EXTRAER_VACIO,
            "evaluar": '{"relevantes": ["B#a1"]}',
            "dictamen": json.dumps(
                {
                    "dictamen": "procede",
                    "razonamiento": "SECRETO",
                    "citas": [{"fragment_id": "B#a1", "cita_literal": frag}],
                }
            ),
        }
    )
    llm = orc.LLMRegistrado(fake)
    r = orc.RetrieverOraculo(hojas)
    r.caso = _caso(articulos=("B#a1",))
    d = run_graph(build_graph(llm, r, admisibilidad=False), "Reclamación de prueba con texto")
    assert [e.fragment_id for e in d.evidencias] == ["B#a1"]
    assert d.dictamen == "procede"
    vistas = llm.tomar()
    assert vistas[0] == {"etapa": "evaluar", "relevantes": ["B#a1"]}
    assert "SECRETO" not in json.dumps(vistas)


def _fila(motivo, ids, vistas):
    return {
        "motivo_abstencion": motivo,
        "fragmentos": [{"id": i} for i in ids],
        "salida_estructurada": vistas,
    }


def test_formato_ids_evaluar_con_corchetes_es_recuperable_y_inventado_no():
    ev_ok = _fila(
        "evaluar_0_relevantes", ["B#a1.1"], [{"etapa": "evaluar", "relevantes": ["[B#a1.1]"]}]
    )
    ev_mal = _fila(
        "evaluar_0_relevantes", ["B#a1.1"], [{"etapa": "evaluar", "relevantes": ["CR-1"]}]
    )
    vacio = _fila("evaluar_0_relevantes", ["B#a1.1"], [{"etapa": "evaluar", "relevantes": []}])
    assert orc.formato_ids(ev_ok) is True
    assert orc.formato_ids(ev_mal) is False
    assert orc.formato_ids(vacio) is False


def test_formato_ids_citas_con_corchetes_y_otros_motivos():
    cit = _fila(
        "citas_no_verificables",
        ["B#a1.1"],
        [
            {"etapa": "evaluar", "relevantes": ["B#a1.1"]},
            {"etapa": "dictamen", "citas_ids": ["[B#a1.1]"]},
        ],
    )
    assert orc.formato_ids(cit) is True
    assert orc.formato_ids(_fila("inyeccion", [], [])) is None
