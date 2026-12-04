# ruff: noqa: E501
"""Tests del borrador con textos de Unai y de la entrada ciega para etiquetado."""

import importlib.util
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def _cargar(nombre):
    sp = importlib.util.spec_from_file_location(nombre, RAIZ / "scripts" / f"{nombre}.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


prep = _cargar("preparar_etiquetado_test3")
ins = _cargar("insertar_textos_unai_test3")

LITERALES = {
    "S3-14": "Tenía una línea de crédito de 40 000 euros que son para el taller. Parece que no me la han renovado, pero no sé, no me han avisado. He reclamado, pero no me contestan.",
    "S3-19": "Tengo un problema, en 2019 firmé un aval de 12 000 euros, pero he perdido el documento original. Me dicen que sigue vigente, pero no sé en qué ha quedado el tema.",
    "S3-23": "He hecho una reclamación de 210 euros que me cobraron en abril de 2025 porque no sé de dónde me han cobrado eso. Ya lo he reclamado, pero todavía no me han contestado.",
    "S3-27": "He visto que me han subido la comisión de 2 euros a 5 al mes. Sí que es verdad que me han avisado por correo y por la app.",
    "S3-30": "Tengo una demanda en el juzgado por intereses de un préstamo, fui a reclamar al banco, pero me lo han denegado.",
    "S3-36": "Estoy reclamando un cargo de 250 euros que no sé de dónde viene, pero creo que me he contradicho o que me contradigo con quién tenía realmente mi tarjeta o quién la usó.",
    "S3-38": "Me han cobrado una comisión de 45 euros por descubierto y quiero ir directo al Banco de España. Todavía no he reclamado nada.",
}


def _borrador():
    txt = prep.BORRADOR.read_text(encoding="utf-8")
    return [json.loads(x) for x in txt.splitlines() if x]


def test_textos_unai_literales_byte_a_byte():
    por_id = {f["spec_id"]: f for f in _borrador()}
    for sid, lit in LITERALES.items():
        assert por_id[sid]["texto"].encode("utf-8") == lit.encode("utf-8")
        assert por_id[sid]["generador"] == "unai"
        assert "pendiente_unai" not in por_id[sid]
    assert ins.TEXTOS_UNAI == LITERALES


def test_borrador_40_textos_no_nulos():
    filas = _borrador()
    assert len(filas) == 40
    assert all(isinstance(f["texto"], str) and f["texto"].strip() for f in filas)
    assert not any("pendiente_unai" in f for f in filas)


def test_entrada_ciega_sin_campos_prohibidos(tmp_path):
    salida, mapa = tmp_path / "ciega", tmp_path / "mapa.json"
    mapeo = prep.preparar(salida, mapa)
    lineas = (salida / "casos_ciegos.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lineas) == 40
    for ln in lineas:
        d = json.loads(ln)
        assert set(d) == {"id", "texto"}
        assert d["texto"]
    ids = [json.loads(ln)["id"] for ln in lineas]
    assert ids == [f"C{i:02d}" for i in range(1, 41)]
    assert sorted(mapeo.values()) == sorted(f["spec_id"] for f in _borrador())
    assert [mapeo[i] for i in ids] != sorted(mapeo.values())  # barajado
    contenido = "".join(
        p.read_text(encoding="utf-8")
        for p in [salida / "casos_ciegos.jsonl", salida / "definiciones.md"]
    )
    for prohibido in ["spec_id", "estrato", "generador", "veredicto", "ancla", "S3-"]:
        assert prohibido not in contenido
    assert (salida / "criterios.yaml").exists() and (salida / "boe").is_dir()
    assert json.loads(mapa.read_text(encoding="utf-8")) == mapeo
    assert not list(salida.rglob("*mapa*"))


def test_barajado_reproducible(tmp_path):
    a = prep.preparar(tmp_path / "a", tmp_path / "a.json")
    b = prep.preparar(tmp_path / "b", tmp_path / "b.json")
    assert a == b
