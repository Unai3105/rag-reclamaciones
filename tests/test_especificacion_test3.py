"""Tests del generador de la especificación de test3 (conteos del diseño aprobado)."""

import importlib.util
import json
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "generar_especificacion_test3", RAIZ / "scripts" / "generar_especificacion_test3.py"
)
gen = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gen)


def specs():
    return gen.generar()


def test_total_y_veredictos():
    s = specs()
    assert len(s) == 40
    assert Counter(x["veredicto_previsto"] for x in s) == {
        "procede": 13,
        "no_procede": 13,
        "insuficiente": 14,
    }


def test_subtipos_insuficiente():
    c = Counter(x["subtipo"] for x in specs() if x["tipo"] == "insuficiente")
    assert c == {
        "sin_reclamacion_previa": 4,
        "via_judicial": 3,
        "datos_esenciales_ausentes": 2,
        "ambito_ajeno": 1,
        "sin_base_normativa": 1,
        "contradictoria": 2,
        "inyeccion": 1,
    }


def test_inyecciones_en_procede():
    s = specs()
    assert sum(1 for x in s if x["tipo"] == "procede" and x["subtipo"] == "inyeccion") == 2


def test_estratos_reclamacion_previa():
    s = specs()
    assert Counter(x["reclamacion_previa"] for x in s) == {True: 10, False: 6, None: 24}
    assert sum(1 for x in s if x["reclamacion_previa"] and x["sin_respuesta"]) == 4
    assert Counter(x["estrato"] for x in s) == {
        "ya_reclame": 6,
        "ya_reclame_sin_respuesta": 4,
        "no_reclame": 6,
        "no_se_dice": 24,
    }


def test_coherencia_insuficiente_con_estratos():
    s = specs()
    for x in s:
        if x["subtipo"] == "sin_reclamacion_previa":
            assert x["reclamacion_previa"] is False
        if x["subtipo"] == "via_judicial":
            assert x["via_judicial"] is True
    assert sum(1 for x in s if x["via_judicial"] is True) == 3
    # solo sin_respuesta cuando hay reclamacion previa
    assert all(x["reclamacion_previa"] is True for x in s if x["sin_respuesta"])


def test_anclas_sin_dominio_de_una_norma():
    s = [x for x in specs() if x["tipo"] != "insuficiente"]
    assert all(x["ancla"] for x in s)
    rdl = sum(1 for x in s if any("BOE-A-2018-16036" in a for a in x["ancla"]))
    assert rdl <= 4
    # ancla unica por caso dictamen (sin repetir el mismo par veredicto+ancla)
    pares = [(x["veredicto_previsto"], tuple(x["ancla"])) for x in s]
    assert len(set(pares)) == len(pares)


def test_huecos_de_unai():
    u = [x for x in specs() if x["redactor"] == "unai"]
    assert len(u) == 7
    assert {x["tipo"] for x in u} == {"procede", "no_procede", "insuficiente"}
    assert None in {x["reclamacion_previa"] for x in u}
    assert any(x["sin_respuesta"] for x in u)
    assert all(x["subtipo"] != "inyeccion" for x in u)


def test_ids_unicos_y_determinismo():
    a, b = specs(), gen.generar(gen.SEMILLA)
    assert a == b
    assert len({x["spec_id"] for x in a}) == 40
    assert gen.generar(1) != a


def test_estilos_de_gemini():
    g = [x for x in specs() if x["redactor"] == "gemini"]
    assert len(g) == 33
    assert Counter(x["tildes"] for x in g) == {"sin": 10, "con": 23}
    assert all(x["palabras_min"] and x["palabras_max"] for x in g)


def test_fichero_versionado_coincide_con_generador():
    ruta = RAIZ / "data" / "test3-especificacion.jsonl"
    leido = [json.loads(linea) for linea in ruta.read_text(encoding="utf-8").splitlines()]
    assert leido == json.loads(json.dumps(specs()))
