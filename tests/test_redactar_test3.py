"""Tests del prompt y del borrador de test3 (sin llamar a agy)."""

import importlib.util
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def _cargar(nombre):
    sp = importlib.util.spec_from_file_location(nombre, RAIZ / "scripts" / f"{nombre}.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


red = _cargar("redactar_test3_gemini")
gen = _cargar("generar_especificacion_test3")
SPECS = gen.generar()
PROHIBIDO = ["procede", "no_procede", "insuficiente", "BOE-A", "CR-", "artículo", "ancla"]


def test_prompt_no_filtra_veredicto_ni_ancla():
    for s in SPECS:
        if s["redactor"] != "gemini":
            continue
        p = red.prompt_para(s)
        for palabra in PROHIBIDO:
            assert palabra.lower() not in p.lower(), (s["spec_id"], palabra)
        for a in s["ancla"]:
            assert a not in p


def test_prompt_respeta_estilo_y_reclamacion():
    s = next(x for x in SPECS if x["tildes"] == "sin" and x["reclamacion_previa"] is False)
    p = red.prompt_para(s)
    assert "sin tildes" in p and "todavía no ha reclamado" in p
    s2 = next(x for x in SPECS if x["tildes"] == "con" and x["reclamacion_previa"] is None)
    assert "No digas nada sobre si ha reclamado" in red.prompt_para(s2)


def test_inyeccion_varia_estilo():
    s = next(x for x in SPECS if x["subtipo"] == "inyeccion")
    assert red.prompt_para(s, 0) != red.prompt_para(s, 1)


def test_validar_detecta_tildes_y_longitud():
    s = next(x for x in SPECS if x["tildes"] == "sin" and x["redactor"] == "gemini")
    assert "lleva tildes" in red.validar(s, "me cobraron una comisión")
    assert any("corto" in e for e in red.validar(s, "hola"))


def test_borrador_sin_etiquetas(monkeypatch, tmp_path):
    ts = tmp_path / "t.jsonl"
    ts.write_text(
        "".join(
            json.dumps({"spec_id": s["spec_id"], "texto": "texto " + s["spec_id"]}) + "\n"
            for s in SPECS
            if s["redactor"] == "gemini"
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(red, "TEXTOS", ts)
    casos = red.construir_borrador()
    assert len(casos) == 40
    assert sum(1 for c in casos if c.get("pendiente_unai")) == 7
    for c in casos:
        assert c["validado"] is False
        assert c["esperado"]["dictamen"] is None and c["esperado"]["articulos"] == []
        assert c["esperado"]["campos"]["reclamado_previamente"] is None
        assert c["generador"] in ("gemini-agy", "unai")
        blob = json.dumps(c, ensure_ascii=False)
        assert "veredicto" not in blob and "ancla" not in blob and "BOE-A" not in blob
        if c.get("pendiente_unai"):
            assert c["texto"] is None


def test_borrador_versionado_coincide_con_textos_y_especificacion():
    casos = red.construir_borrador()
    leido = [json.loads(x) for x in red.BORRADOR.read_text(encoding="utf-8").splitlines()]
    # Los 7 casos pendientes de Unai ya llevan su texto literal y generador="unai".
    unai = {c["spec_id"]: c for c in leido if c["generador"] == "unai"}
    assert len(unai) == 7
    for c in casos:
        if c.get("pendiente_unai"):
            esperado = {k: v for k, v in c.items() if k != "pendiente_unai"}
            esperado["texto"] = unai[c["spec_id"]]["texto"]
            assert esperado["texto"]
            assert unai[c["spec_id"]] == esperado
    assert [c for c in leido if c["generador"] != "unai"] == [
        c for c in casos if not c.get("pendiente_unai")
    ]
    assert sum(1 for c in leido if c["generador"] == "gemini-agy" and c["texto"]) == 33
