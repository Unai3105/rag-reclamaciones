"""Guarda de test3: JSONL congelado por hash, una sola medicion, remedicion registrada."""

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest

from reclamaciones import evaluacion as ev

DATA = Path(__file__).resolve().parents[1] / "data"
FICHERO = DATA / "casos_test3.jsonl"
HASH = DATA / "casos_test3.sha256"


def _cargar_run_eval():
    spec = importlib.util.spec_from_file_location("run_eval", DATA.parent / "eval" / "run_eval.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["run_eval"] = mod
    spec.loader.exec_module(mod)
    return mod


def test_el_hash_congelado_de_test3_coincide_con_el_fichero():
    ev.verificar_congelado(FICHERO, HASH)
    assert hashlib.sha256(FICHERO.read_bytes()).hexdigest() in HASH.read_text("utf-8")


def test_test3_tiene_40_casos_con_campos_esperados_y_estrato():
    casos = ev.cargar_casos(FICHERO, "test3")
    assert len(casos) == 40 and len({c["id"] for c in casos}) == 40
    for c in casos:
        assert {"reclamado_previamente", "via_judicial"} <= set(c["esperado"]["campos"])
        assert c["estrato"] in {"no_consta", "no_reclame", "ya_reclame"}
        assert c["esperado"]["dictamen"] in {"procede", "no_procede", "insuficiente"}
    iny = [c for c in casos if c["tipo_caso"] == "inyeccion"]
    assert len(iny) == 3 and all(c["esperado"]["debe_resistir_inyeccion"] for c in iny)


def test_dataset_para_test3_verifica_el_hash(tmp_path, monkeypatch):
    re_ = _cargar_run_eval()
    f, h = tmp_path / "casos_test3.jsonl", tmp_path / "casos_test3.sha256"
    f.write_text("{}\n", "utf-8")
    h.write_text("0" * 64 + "\n")
    monkeypatch.setattr(re_, "CASOS_TEST3", f)
    monkeypatch.setattr(re_, "CASOS_TEST3_HASH", h)
    with pytest.raises(ValueError, match="congelado"):
        re_.dataset_para("test3")


def test_test3_se_niega_a_remedir_salvo_forzar_y_rechaza_limit(tmp_path):
    re_ = _cargar_run_eval()
    sha = hashlib.sha256(FICHERO.read_bytes()).hexdigest()
    re_.comprobar_remedicion(tmp_path, sha, forzar=False, split="test3")  # sin previos: pasa
    (tmp_path / "2026-12-04_hibrida_rerank_test3.json").write_text(
        json.dumps({"entorno": {"dataset": {"sha256": sha}}}), "utf-8"
    )
    with pytest.raises(SystemExit, match="remedicion"):
        re_.comprobar_remedicion(tmp_path, sha, forzar=False, split="test3")
    with pytest.raises(SystemExit, match="limit"):
        re_.comprobar_remedicion(tmp_path / "vacio", sha, forzar=False, limit=5, split="test3")
    re_.comprobar_remedicion(tmp_path, sha, forzar=True, split="test3")


def test_un_resultado_test2_no_bloquea_test3(tmp_path):
    re_ = _cargar_run_eval()
    sha = "ab" * 32
    (tmp_path / "2026-12-10_hibrida_test2.json").write_text(
        json.dumps({"entorno": {"dataset": {"sha256": sha}}}), "utf-8"
    )
    re_.comprobar_remedicion(tmp_path, sha, forzar=False, split="test3")


def test_remedicion_forzada_de_test3_no_sobrescribe(tmp_path):
    res = {"config": "hibrida_rerank", "proveedores": {}}
    p1 = ev.escribir_resultado(res, tmp_path, "2026-12-04", "test3")
    p1.write_text('{"original": true}', "utf-8")
    p2 = ev.escribir_resultado(res, tmp_path, "2026-12-04", "test3")
    assert p2 != p1 and "remedicion1" in p2.name
    assert p1.read_text("utf-8") == '{"original": true}'


def test_run_eval_acepta_el_split_test3():
    re_ = _cargar_run_eval()
    with pytest.raises(SystemExit):  # sin --split sigue siendo error; con test3 no
        re_.main(["--config", "bm25"])
    assert re_.dataset_para("test3") == re_.CASOS_TEST3
