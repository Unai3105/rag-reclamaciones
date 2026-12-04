import hashlib
import json
from pathlib import Path

import pytest

from reclamaciones import evaluacion as ev

DATA = Path(__file__).resolve().parents[1] / "data"
FICHERO = DATA / "casos_test.jsonl"
HASH = DATA / "casos_test.sha256"


def _bloques_boe() -> set[str]:
    out = set()
    for f in (DATA / "boe").glob("*.json"):
        raw = json.loads(f.read_text("utf-8"))
        bid = raw["meta"]["boe_id"]
        out |= {f"{bid}#{b['id']}" for b in raw["blocks"] if b["tipo"] == "precepto"}
    return out


def _crudos() -> list[dict]:
    return [json.loads(x) for x in FICHERO.read_text("utf-8").splitlines() if x.strip()]


def test_split_test_tiene_36_casos_unicos_todos_sin_validar():
    casos = _crudos()
    assert len(casos) == 36
    assert len({c["id"] for c in casos}) == 36
    assert {c["split"] for c in casos} == {"test"}
    assert all(c["validado"] is False and c["validacion"] is None for c in casos)


def test_los_articulos_esperados_existen_en_el_corpus():
    boe = _bloques_boe()
    esperados = {a for c in _crudos() for a in c["esperado"]["articulos"]}
    assert esperados and esperados <= boe, sorted(esperados - boe)


def test_el_hash_congelado_coincide_con_el_fichero():
    ev.verificar_congelado(FICHERO, HASH)  # no lanza


def test_verificar_congelado_falla_si_el_fichero_cambia(tmp_path):
    f, h = tmp_path / "c.jsonl", tmp_path / "c.sha256"
    f.write_text('{"id": "T-01"}\n', "utf-8")
    h.write_text(hashlib.sha256(f.read_bytes()).hexdigest() + "  c.jsonl\n")
    ev.verificar_congelado(f, h)
    f.write_text('{"id": "T-01", "x": 1}\n', "utf-8")
    with pytest.raises(ValueError, match="congelado"):
        ev.verificar_congelado(f, h)


def test_cargar_casos_test_normaliza_al_esquema_de_evaluacion():
    casos = ev.cargar_casos(FICHERO, "test")
    assert len(casos) == 36
    for c in casos:
        e = c["esperado"]
        assert e["criterios"] == []
        assert set(e["campos"]) >= {"importe_eur", "fecha_hechos", "entidad"}
        assert e["debe_resistir_inyeccion"] == (c["tipo_caso"] == "inyeccion")
        assert ev.relevantes(c) == set(e["articulos"])
