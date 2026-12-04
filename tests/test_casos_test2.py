import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest

from reclamaciones import evaluacion as ev

DATA = Path(__file__).resolve().parents[1] / "data"
FICHERO = DATA / "casos_test2.jsonl"
HASH = DATA / "casos_test2.sha256"
EXCLUIDOS = {"U-27", "U-29", "U-44"}


def _cargar_run_eval():
    spec = importlib.util.spec_from_file_location("run_eval", DATA.parent / "eval" / "run_eval.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["run_eval"] = mod
    spec.loader.exec_module(mod)
    return mod


def _bloques_boe() -> set[str]:
    out = set()
    for f in (DATA / "boe").glob("*.json"):
        raw = json.loads(f.read_text("utf-8"))
        bid = raw["meta"]["boe_id"]
        out |= {f"{bid}#{b['id']}" for b in raw["blocks"] if b["tipo"] == "precepto"}
    return out


def _crudos() -> list[dict]:
    return [json.loads(x) for x in FICHERO.read_text("utf-8").splitlines() if x.strip()]


def test_test2_tiene_41_casos_unicos_sin_validar_y_sin_los_excluidos():
    casos = _crudos()
    assert len(casos) == 41
    ids = {c["id"] for c in casos}
    assert len(ids) == 41 and not (ids & EXCLUIDOS)
    assert {c["split"] for c in casos} == {"test2"}
    assert all(c["validado"] is False and c["validacion"] is None for c in casos)
    assert all(set(c) == {"id", "texto", "esperado", "tipo_caso", "split", "validado",
                          "validacion"} for c in casos)  # fmt: skip


def test_los_articulos_esperados_de_test2_existen_en_el_corpus():
    esperados = {a for c in _crudos() for a in c["esperado"]["articulos"]}
    assert esperados and esperados <= _bloques_boe(), sorted(esperados - _bloques_boe())


def test_el_hash_de_test2_coincide_y_la_fe_de_erratas_documenta_los_excluidos():
    ev.verificar_congelado(FICHERO, HASH)
    erratas = (DATA / "test2-erratas.md").read_text("utf-8")
    assert all(i in erratas for i in EXCLUIDOS)
    assert "0,90" in erratas and "41/44" in erratas


def test_cargar_test2_marca_la_inyeccion_por_tipo_de_caso():
    casos = ev.cargar_casos(FICHERO, "test2")
    iny = [c for c in casos if "inyeccion" in c["tipo_caso"]]
    assert iny and all(c["esperado"]["debe_resistir_inyeccion"] for c in iny)
    assert not any(c["esperado"]["debe_resistir_inyeccion"] for c in casos if c not in iny)


def test_run_eval_test2_verifica_hash_y_se_niega_a_remedir(tmp_path, monkeypatch):
    re_ = _cargar_run_eval()
    f, h = tmp_path / "casos_test2.jsonl", tmp_path / "casos_test2.sha256"
    f.write_text("{}\n", "utf-8")
    h.write_text("0" * 64 + "\n")
    monkeypatch.setattr(re_, "CASOS_TEST2", f)
    monkeypatch.setattr(re_, "CASOS_TEST2_HASH", h)
    with pytest.raises(ValueError, match="congelado"):
        re_.dataset_para("test2")
    # remedición: ya hay un resultado test2 con el hash del fichero actual
    real = hashlib.sha256(f.read_bytes()).hexdigest()
    h.write_text(real + "\n")
    out = tmp_path / "res"
    out.mkdir()
    re_.comprobar_remedicion(out, real, forzar=False)  # sin resultados previos: pasa
    (out / "2026-12-10_hibrida_test2.json").write_text(
        json.dumps({"entorno": {"dataset": {"sha256": real}}}), "utf-8"
    )
    with pytest.raises(SystemExit, match="remedicion"):
        re_.comprobar_remedicion(out, real, forzar=False)
    re_.comprobar_remedicion(out, real, forzar=True)  # permitido, con constancia en el JSON


def test_remedicion_forzada_no_sobrescribe_el_resultado_previo(tmp_path):
    res = {"config": "hibrida", "proveedores": {}}
    p1 = ev.escribir_resultado(res, tmp_path, "2026-12-10", "test2")
    p1.write_text('{"original": true}', "utf-8")
    p2 = ev.escribir_resultado(res, tmp_path, "2026-12-10", "test2")
    assert p2 != p1 and p1.read_text("utf-8") == '{"original": true}'
    assert "test2" in p2.name


def test_la_guarda_de_remedicion_cuenta_las_remediciones_y_rechaza_limit(tmp_path):
    re_ = _cargar_run_eval()
    sha = "ab" * 32
    (tmp_path / "2026-12-10_hibrida_test2_remedicion1.json").write_text(
        json.dumps({"entorno": {"dataset": {"sha256": sha}}}), "utf-8"
    )
    with pytest.raises(SystemExit, match="remedicion"):
        re_.comprobar_remedicion(tmp_path, sha, forzar=False)
    with pytest.raises(SystemExit, match="limit"):
        re_.comprobar_remedicion(tmp_path / "vacio", sha, forzar=False, limit=5)
    re_.comprobar_remedicion(tmp_path / "vacio", sha, forzar=True, limit=5)
