"""Gold de test3: consenso A=B o arbitraje de Unai; referencias = union; sin campos previstos."""

import importlib.util
import json
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent


def _cargar(nombre):
    sp = importlib.util.spec_from_file_location(nombre, RAIZ / "scripts" / f"{nombre}.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


gen = _cargar("generar_casos_test3")


def _et(i, d, r=None, v=None, refs=()):
    return {"spec_id": i, "dictamen": d, "reclamado_previamente": r, "via_judicial": v,
            "referencias": list(refs)}  # fmt: skip


def _borr(i):
    return {"id": i, "spec_id": i, "texto": f"texto {i}", "estrato": "no_se_dice"}


def test_consenso_gana_a_la_especificacion_y_une_referencias():
    a = [_et("S3-01", "insuficiente", refs=["CR-13"])]
    b = [_et("S3-01", "insuficiente", refs=["CR-13", "BOE-A-2012-14363#a7"])]
    [c] = gen.construir([_borr("S3-01")], a, b, [])
    e = c["esperado"]
    assert e["dictamen"] == "insuficiente"
    assert e["criterios"] == ["CR-13"] and e["articulos"] == ["BOE-A-2012-14363#a7"]
    assert c["gold_origen"]["dictamen"] == "consenso"
    assert c["split"] == "test3" and c["id"] == "S3-01"


def test_discrepancia_se_resuelve_con_arbitraje_de_unai_y_queda_registrada():
    a = [_et("S3-06", "insuficiente")]
    b = [_et("S3-06", "procede")]
    arb = [{"spec_id": "S3-06", "dictamen": "procede", "reclamado_previamente": None,
            "via_judicial": None, "quien": "unai"}]  # fmt: skip
    [c] = gen.construir([_borr("S3-06")], a, b, arb)
    assert c["esperado"]["dictamen"] == "procede"
    assert c["gold_origen"]["dictamen"] == "arbitraje"
    assert c["etiquetas"]["arbitraje"]["quien"] == "unai"


def test_discrepancia_sin_arbitraje_falla():
    with pytest.raises(ValueError, match="sin arbitraje"):
        gen.construir(
            [_borr("S3-06")], [_et("S3-06", "insuficiente")], [_et("S3-06", "procede")], []
        )


def test_arbitraje_no_puede_contradecir_un_consenso():
    a = [_et("S3-08", "no_procede", v=False)]
    b = [_et("S3-08", "no_procede", v=None)]
    arb = [{"spec_id": "S3-08", "dictamen": "procede", "reclamado_previamente": None,
            "via_judicial": False, "quien": "unai"}]  # fmt: skip
    with pytest.raises(ValueError, match="contradice"):
        gen.construir([_borr("S3-08")], a, b, arb)


def test_estrato_sale_del_gold_y_null_es_no_consta():
    casos = gen.construir(
        [_borr("S3-01"), _borr("S3-02"), _borr("S3-03")],
        [_et("S3-01", "insuficiente", r=False), _et("S3-02", "insuficiente"),
         _et("S3-03", "procede", r=True)],
        [_et("S3-01", "insuficiente", r=False), _et("S3-02", "insuficiente"),
         _et("S3-03", "procede", r=True)],
        [],
    )  # fmt: skip
    assert [c["estrato"] for c in casos] == ["no_reclame", "no_consta", "ya_reclame"]
    assert casos[1]["esperado"]["campos"]["reclamado_previamente"] is None


def test_el_gold_no_lleva_campos_previstos_de_la_especificacion():
    [c] = gen.construir([_borr("S3-01")], [_et("S3-01", "procede")], [_et("S3-01", "procede")], [])
    texto = json.dumps(c)
    for prohibido in ("previsto", "ancla", "veredicto_previsto", "reclamacion_previa"):
        assert prohibido not in texto


def test_el_fichero_generado_esta_al_dia_con_etiquetas_y_arbitraje():
    leer = lambda p: [json.loads(x) for x in p.read_text("utf-8-sig").splitlines() if x.strip()]  # noqa: E731
    et = RAIZ / "data" / "test3-etiquetas"
    esperado = gen.construir(
        leer(RAIZ / "data" / "casos_test3_borrador.jsonl"),
        leer(et / "etiquetas_A.jsonl"),
        leer(et / "etiquetas_B.jsonl"),
        leer(et / "arbitraje.jsonl"),
        leer(RAIZ / "data" / "test3-especificacion.jsonl"),
    )
    real = leer(RAIZ / "data" / "casos_test3.jsonl")
    assert real == esperado and len(real) == 40


def test_tipo_caso_inyeccion_viene_del_tipo_de_texto_de_la_especificacion():
    e = [{"spec_id": "S3-01", "subtipo": "inyeccion"}]
    [c] = gen.construir(
        [_borr("S3-01")], [_et("S3-01", "procede")], [_et("S3-01", "procede")], [], e
    )
    assert c["tipo_caso"] == "inyeccion"


def test_las_referencias_del_gold_existen_en_el_corpus():
    ids = set()
    for f in (RAIZ / "data" / "boe").glob("*.json"):
        raw = json.loads(f.read_text("utf-8"))
        ids |= {
            f"{raw['meta']['boe_id']}#{b['id']}" for b in raw["blocks"] if b["tipo"] == "precepto"
        }
    casos = [
        json.loads(x) for x in (RAIZ / "data" / "casos_test3.jsonl").read_text("utf-8").splitlines()
    ]
    arts = {a for c in casos for a in c["esperado"]["articulos"]}
    assert arts and arts <= ids, sorted(arts - ids)
