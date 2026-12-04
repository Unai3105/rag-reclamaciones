"""kappa_test3: κ de Cohen, acuerdo, matriz y comparación con la especificación."""

import importlib.util
from pathlib import Path

import pytest

_ruta = Path(__file__).resolve().parents[1] / "eval" / "diagnostico" / "kappa_test3.py"
_spec = importlib.util.spec_from_file_location("kappa_test3", _ruta)
k3 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(k3)


def test_kappa_acuerdo_perfecto():
    k, _ = k3.kappa(["a", "b", "a", "b"], ["a", "b", "a", "b"])
    assert k == 1.0


def test_kappa_valor_conocido():
    # A: 35 s y 15 n; B: 30 s y 20 n -> po=0.7, pe=(35*30+15*20)/2500=0.54, κ=0.16/0.46
    a = ["s"] * 25 + ["s"] * 10 + ["n"] * 5 + ["n"] * 10
    b = ["s"] * 25 + ["n"] * 10 + ["s"] * 5 + ["n"] * 10
    k, ee = k3.kappa(a, b)
    assert k == pytest.approx(0.16 / 0.46)
    assert k3.acuerdo(a, b) == pytest.approx(0.7)
    assert ee > 0


def test_kappa_indefinido_con_una_sola_clase():
    assert k3.kappa(["a", "a"], ["a", "a"]) == (None, None)


def test_kappa_azar_es_cero_o_negativo():
    k, _ = k3.kappa(["a", "a", "b", "b"], ["a", "b", "a", "b"])
    assert k == pytest.approx(0.0)


def test_matriz_cuenta_pares():
    m = k3.matriz(["x", "x", "y"], ["x", "y", "y"], ["x", "y", "z"])
    assert m["x"] == {"x": 1, "y": 1, "z": 0}
    assert m["y"]["y"] == 1 and m["z"] == {"x": 0, "y": 0, "z": 0}


def test_comparar_trata_null_como_clase():
    r = k3.comparar([(None, None), (True, True), (False, None), (None, None)])
    assert r["n"] == 4 and r["acuerdo"] == 0.75


def _et(i, d, r=None, v=None):
    return {"spec_id": i, "dictamen": d, "reclamado_previamente": r, "via_judicial": v}


def _es(i, d, r=None, v=None):
    return {"spec_id": i, "veredicto_previsto": d, "reclamacion_previa": r, "via_judicial": v}


def test_calcular_compara_con_especificacion():
    A = [_et("S1", "procede"), _et("S2", "no_procede"), _et("S3", "insuficiente")]
    B = [_et("S1", "procede"), _et("S2", "procede"), _et("S3", "insuficiente")]
    E = [_es("S1", "procede"), _es("S2", "no_procede"), _es("S3", "insuficiente")]
    r = k3.calcular(A, B, E)
    assert r["n"] == 3
    assert r["A_vs_B"]["dictamen"]["acuerdo"] == pytest.approx(0.667, abs=1e-3)
    assert r["A_vs_espec"]["dictamen"]["kappa"] == 1.0
    assert r["matriz_dictamen_A_filas_B_columnas"]["no_procede"]["procede"] == 1


def test_datos_reales_40_casos_y_markdown():
    r = k3.calcular(
        k3.leer_jsonl(k3.ETIQ / "etiquetas_A.jsonl"),
        k3.leer_jsonl(k3.ETIQ / "etiquetas_B.jsonl"),
        k3.leer_jsonl(k3.ESPEC),
    )
    assert r["n"] == 40
    assert "Matriz de dictamen" in k3.a_markdown(r)
