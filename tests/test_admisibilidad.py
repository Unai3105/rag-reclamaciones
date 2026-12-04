import json

import pytest

from reclamaciones.admisibilidad import MOTIVOS, motivo_inadmision
from reclamaciones.graph import build_graph, run_graph
from reclamaciones.schemas import Campos
from test_graph import RECLAMACION, js, llm_ok, retriever

_COMPLETO = {"producto": "cuenta", "importe_eur": 30.0, "pretension": "devolución"}


def test_reclamacion_previa_no_hecha_es_inadmision_art_7():
    c = Campos(**_COMPLETO, reclamado_previamente_a_la_entidad=False)
    assert motivo_inadmision(c) == MOTIVOS["sin_reclamacion_previa"]
    assert "art. 7" in MOTIVOS["sin_reclamacion_previa"]


def test_via_judicial_en_curso_es_inadmision_art_10():
    c = Campos(**_COMPLETO, reclamado_previamente_a_la_entidad=True, via_judicial_en_curso=True)
    assert motivo_inadmision(c) == MOTIVOS["via_judicial"]
    assert "art. 10" in MOTIVOS["via_judicial"]


def test_sin_pretension_producto_ni_importe_es_datos_esenciales_omitidos():
    assert motivo_inadmision(Campos()) == MOTIVOS["datos_esenciales"]
    c = Campos(datos_faltantes=["todo"], reclamado_previamente_a_la_entidad=True)
    assert motivo_inadmision(c) == MOTIVOS["datos_esenciales"]


@pytest.mark.parametrize("previo", [True, None])
def test_solo_se_abstiene_con_no_o_en_curso_explicitos(previo):
    """Desconocido (None) no es «no»: la regla no se activa por dato ausente."""
    c = Campos(**_COMPLETO, reclamado_previamente_a_la_entidad=previo, via_judicial_en_curso=None)
    assert motivo_inadmision(c) is None
    c = Campos(**_COMPLETO, reclamado_previamente_a_la_entidad=previo, via_judicial_en_curso=False)
    assert motivo_inadmision(c) is None


def _extraer(**kw):
    base = {
        "producto": "cuenta",
        "entidad": None,
        "importe_eur": 30,
        "fecha_hechos": None,
        "pretension": "devolución",
        "reclamado_previamente_a_la_entidad": True,
        "via_judicial_en_curso": None,
        "datos_faltantes": [],
    }
    return js(**{**base, **kw})


def test_el_grafo_se_abstiene_antes_del_dictamen_con_motivo_fijo_y_conserva_evidencias():
    llm = llm_ok(extraer=_extraer(reclamado_previamente_a_la_entidad=False))
    out = run_graph(build_graph(llm, retriever()), RECLAMACION)
    assert out.abstain and out.dictamen == "insuficiente"
    assert out.motivo == MOTIVOS["sin_reclamacion_previa"]
    assert not any(c["stage"] in ("evaluar", "dictamen") for c in llm.calls)
    assert out.evidencias  # la recuperación se hizo: la métrica de recuperación no cambia
    assert "inadmision:sin_reclamacion_previa" in out.alertas


def test_el_grafo_se_abstiene_con_via_judicial_en_curso():
    llm = llm_ok(extraer=_extraer(via_judicial_en_curso=True))
    out = run_graph(build_graph(llm, retriever()), RECLAMACION)
    assert out.abstain and out.motivo == MOTIVOS["via_judicial"]


def test_con_datos_desconocidos_el_flujo_normal_continua_y_la_ablacion_la_desactiva():
    llm = llm_ok(extraer=_extraer(reclamado_previamente_a_la_entidad=None))
    assert run_graph(build_graph(llm, retriever()), RECLAMACION).dictamen == "procede"
    llm = llm_ok(extraer=_extraer(reclamado_previamente_a_la_entidad=False))
    out = run_graph(build_graph(llm, retriever(), admisibilidad=False), RECLAMACION)
    assert out.dictamen == "procede"


def test_el_esquema_de_extraccion_incluye_via_judicial_en_curso_obligatorio():
    llm = llm_ok()
    run_graph(build_graph(llm, retriever()), RECLAMACION)
    esq = next(c["schema"] for c in llm.calls if c["stage"] == "extraer")
    assert "via_judicial_en_curso" in esq["required"]
    json.dumps(esq)


def test_una_extraccion_invalida_no_se_toma_por_datos_omitidos():
    llm = llm_ok(extraer="no es json")
    out = run_graph(build_graph(llm, retriever()), RECLAMACION)
    assert "extraccion_no_valida" in out.alertas
    assert not any(a.startswith("inadmision:") for a in out.alertas)


def test_no_consta_no_bloquea_pero_la_regla_de_datos_esenciales_sigue_igual():
    """None en ambos tri-estados no bloquea; solo faltan a la vez pretensión, producto e importe."""
    sin_constancia = dict(reclamado_previamente_a_la_entidad=None, via_judicial_en_curso=None)
    assert motivo_inadmision(Campos(**_COMPLETO, **sin_constancia)) is None
    assert motivo_inadmision(Campos(producto="cuenta", **sin_constancia)) is None
    assert motivo_inadmision(Campos(importe_eur=0.0, **sin_constancia)) is None
    assert motivo_inadmision(Campos(**sin_constancia)) == MOTIVOS["datos_esenciales"]


_SIN_CONSTANCIA = [
    "no_consta", "no consta", "null", "", "desconocido", "unknown", "n/a", "na",
    "no se menciona", "no mencionado", "no especificado", "sin datos",
]  # fmt: skip


@pytest.mark.parametrize("valor", _SIN_CONSTANCIA)
def test_extraccion_con_no_consta_como_texto_se_trata_como_desconocido(valor):
    from reclamaciones.schemas import CamposExtraidos

    obj = json.loads(_extraer())
    obj.update(reclamado_previamente_a_la_entidad=valor, via_judicial_en_curso=valor)
    c = CamposExtraidos(**obj).a_campos()
    assert c.reclamado_previamente_a_la_entidad is None and c.via_judicial_en_curso is None
    assert motivo_inadmision(c) is None


@pytest.mark.parametrize("valor", ["no", "n", "f", "0", "false", "False", "off"])
def test_cadenas_de_negacion_las_valida_pydantic_laxo_como_false(valor):
    """Fija el comportamiento (no es un diseño elegido): pydantic en modo laxo convierte estas
    cadenas en False, y False explícito sí bloquea la admisibilidad. Si la reclamación no dice
    que no reclamó, el extractor no debería devolverlas; el prompt es lo único que lo evita."""
    from reclamaciones.schemas import CamposExtraidos

    obj = json.loads(_extraer())
    obj.update(reclamado_previamente_a_la_entidad=valor)
    c = CamposExtraidos(**obj).a_campos()
    assert c.reclamado_previamente_a_la_entidad is False


@pytest.mark.parametrize("valor", ["true", "True", "si", "sí"])
def test_cadenas_afirmativas_se_validan_como_true_o_son_rechazadas(valor):
    """Hueco conocido: «si»/«sí» no son booleanos para pydantic y la extracción entera falla
    (el grafo la trata como extraccion_no_valida); «true» sí se acepta."""
    from pydantic import ValidationError

    from reclamaciones.schemas import CamposExtraidos

    obj = json.loads(_extraer())
    obj.update(reclamado_previamente_a_la_entidad=valor)
    if valor.casefold() == "true":
        assert CamposExtraidos(**obj).reclamado_previamente_a_la_entidad is True
    else:
        with pytest.raises(ValidationError):
            CamposExtraidos(**obj)


def test_el_grafo_no_se_abstiene_por_admisibilidad_con_no_consta():
    llm = llm_ok(extraer=_extraer(reclamado_previamente_a_la_entidad="no_consta"))
    out = run_graph(build_graph(llm, retriever()), RECLAMACION)
    assert not out.abstain and out.dictamen == "procede"
    # sin A3 la cadena invalidaba la extracción: Campos() vacío + alerta, y esto pasaba igual
    assert "extraccion_no_valida" not in out.alertas
    assert out.campos is not None
    assert out.campos.reclamado_previamente_a_la_entidad is None
    assert out.campos.producto == "cuenta"


def test_prompt_del_extractor_contenido_no_consta_y_reclamar_sin_respuesta():
    """Test de CONTENIDO del prompt (frágil a propósito): solo comprueba que el texto mantiene
    estas dos instrucciones; el comportamiento real del extractor no se prueba sin LLM."""
    from reclamaciones.prompts import SYS_EXTRAER

    assert "no_consta" in SYS_EXTRAER
    assert "aunque no le hayan contestado" in SYS_EXTRAER
