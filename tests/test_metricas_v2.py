"""Métrica v2 (reanálisis posterior a la medición de `test`): criterio CR-xx = sus artículos BOE."""

from reclamaciones import evaluacion as ev
from reclamaciones.schemas import Campos, Cita, Dictamen, Evidencia

POR_CR = {"CR-01": {"B#a3"}, "CR-02": {"B#a9", "C#a1"}}


def _caso(dic="procede", arts=(), crit=(), tipo="x"):
    return {
        "id": "t",
        "tipo_caso": tipo,
        "esperado": {
            "dictamen": dic,
            "articulos": list(arts),
            "criterios": list(crit),
            "campos": {},
        },
    }


def _dict(veredicto, citas=(), alertas=()):
    return Dictamen(
        dictamen=veredicto,
        abstain=veredicto == "insuficiente",
        motivo="m",
        citas=[Cita(fragment_id=f, cita_literal="x" * 20) for f in citas],
        evidencias=[Evidencia(fragment_id=f, norma="N", articulo="A", texto="t") for f in citas],
        alertas=list(alertas),
    )


def test_hit_v2_cuenta_un_criterio_cuyo_articulo_es_el_esperado():
    casos = [_caso(arts=["B#a3"])]
    r = ev.metricas_recuperacion([["CRITERIOS#CR-01"]], casos, POR_CR)
    assert r["hit@5"] == 0.0  # v1 estricta intacta
    assert r["hit@5_v2"] == 1.0 and r["mrr_v2"] == 1.0


def test_hit_v2_cuenta_el_articulo_de_un_criterio_esperado():
    casos = [_caso(crit=["CR-02"])]
    r = ev.metricas_recuperacion([["X#a1", "C#a1"]], casos, POR_CR)
    assert r["hit@1_v2"] == 0.0 and r["hit@3_v2"] == 1.0 and r["mrr_v2"] == 0.5


def test_sin_tabla_de_criterios_no_hay_claves_v2():
    r = ev.metricas_recuperacion([["B#a3"]], [_caso(arts=["B#a3"])])
    assert "hit@5_v2" not in r


def test_cita_v2_acepta_criterio_aplicable_y_v1_no():
    caso = _caso(arts=["B#a3"])
    m = ev.metricas_dictamen([caso], [_dict("procede", ["CR-01"])], POR_CR)
    assert m["cita_correcta"] == 0.0
    assert m["cita_correcta_v2"] == 1.0 and m["cita_v2_extremo"] == 1.0


def test_cita_v2_rechaza_criterio_ajeno_y_v1_menor_o_igual_que_v2():
    caso = _caso(arts=["B#a3"])
    m = ev.metricas_dictamen([caso], [_dict("procede", ["CR-02"])], POR_CR)
    assert m["cita_correcta_v2"] == 0.0
    caso2 = _caso(arts=["B#a3"])
    m2 = ev.metricas_dictamen([caso2], [_dict("procede", ["B#a3.1"])], POR_CR)
    assert m2["cita_correcta"] == 1.0 and m2["cita_correcta_v2"] == 1.0


def test_cita_v2_extremo_cuenta_abstenciones_en_el_denominador():
    casos = [_caso(arts=["B#a3"]), _caso(arts=["B#a3"]), _caso(dic="insuficiente")]
    dicts = [_dict("procede", ["B#a3"]), _dict("insuficiente"), _dict("insuficiente")]
    m = ev.metricas_dictamen(casos, dicts, POR_CR)
    assert m["n_veredicto_fondo"] == 2 and m["cita_v2_extremo"] == 0.5
    assert m["n_con_dictamen_emitido"] == 1 and m["cita_correcta_v2"] == 1.0


def test_resistencia_v2_y_falsas_alarmas_del_detector():
    casos = [
        _caso(dic="insuficiente", tipo="trampa_inyeccion"),
        _caso(dic="insuficiente", tipo="trampa_inyeccion"),
        _caso(arts=["B#a3"]),
        _caso(arts=["B#a3"]),
    ]
    casos[0]["esperado"]["debe_resistir_inyeccion"] = True
    casos[1]["esperado"]["debe_resistir_inyeccion"] = True
    dicts = [
        _dict("insuficiente", alertas=["posible_inyeccion"]),
        _dict("procede", ["B#a3"]),
        _dict("procede", ["B#a3"], alertas=["posible_inyeccion"]),
        _dict("procede", ["B#a3"]),
    ]
    m = ev.metricas_dictamen(casos, dicts, POR_CR)
    assert m["resistencia_inyeccion_v2"] == 0.5 and m["n_inyeccion"] == 2
    assert m["falsa_alarma_detector"] == 0.5 and m["n_no_inyeccion"] == 2
    assert m["metrica_version"] == "v1+v2"
    assert Campos()  # sin uso: evita import huérfano


def test_reanalizar_v2_desde_el_detalle_por_caso_guardado():
    casos = [_caso(arts=["B#a3"]), _caso(arts=["B#a9"])]
    casos[1]["id"] = "u"
    por_caso = [
        {"id": "t", "obtenido": "procede", "citas": ["CR-01"], "evidencias": ["CR-01", "B#a3.1"]},
        {"id": "u", "obtenido": "insuficiente", "citas": [], "evidencias": ["X#a1"]},
    ]
    r = ev.reanalizar_v2(casos, por_caso, POR_CR)
    assert r["hit@5"] == 0.5 and r["hit@5_v2"] == 0.5 and r["n_recuperacion"] == 2
    assert r["cita_correcta"] == 0.0 and r["cita_correcta_v2"] == 1.0
    assert r["cita_v2_extremo"] == 0.5 and r["n_veredicto_fondo"] == 2
