"""Diagnóstico de abstenciones (eval/diagnostico/abstenciones.py): clasificación de motivos."""

import importlib.util
from pathlib import Path

import pytest

from reclamaciones.admisibilidad import MOTIVOS

_spec = importlib.util.spec_from_file_location(
    "abstenciones", Path(__file__).resolve().parents[1] / "eval" / "diagnostico" / "abstenciones.py"
)
ab = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ab)


def _c(motivo, alertas=(), obtenido="insuficiente"):
    return {"obtenido": obtenido, "motivo": motivo, "alertas": list(alertas), "evidencias": []}


def test_dictamen_emitido_no_es_abstencion():
    assert ab.clasificar_motivo(_c(ab.OK_DICTAMEN, obtenido="procede")) is None


@pytest.mark.parametrize("regla", list(MOTIVOS))
def test_inadmision_por_regla(regla):
    c = _c(MOTIVOS[regla], [f"inadmision:{regla}"])
    assert ab.clasificar_motivo(c) == f"inadmision:{regla}"


def test_inyeccion_y_motivos_fijos():
    assert ab.clasificar_motivo(_c("posible_inyeccion", ["posible_inyeccion"])) == "inyeccion"
    assert (
        ab.clasificar_motivo(_c("El modelo considera que no hay base suficiente"))
        == "dictamen_insuficiente_modelo"
    )
    assert ab.clasificar_motivo(_c(ab._EVALUAR_0)) == "evaluar_0_relevantes"
    c = _c(ab._EVALUAR_0, ["evaluacion_no_valida"])
    assert ab.clasificar_motivo(c) == "evaluar_json_invalido"
    assert ab.clasificar_motivo(_c("algo nuevo")).startswith("otro:")


def test_hit5_usa_la_definicion_de_evaluacion():
    esp = {"dictamen": "procede", "articulos": ["B#a3"], "criterios": [], "campos": {}}
    caso = {"esperado": esp}
    por_cr = {}
    assert ab.hits(caso, {"evidencias": ["B#a3.1", "X#a1"]}, por_cr) == (True, True)
    assert ab.hits(caso, {"evidencias": ["X#a1"]}, por_cr) == (False, False)
    sin_gold = {"esperado": {"dictamen": "insuficiente", "articulos": [], "criterios": []}}
    assert ab.hits(sin_gold, {"evidencias": ["X#a1"]}, por_cr) == (None, None)
