"""Comparacion pareada de test3: McNemar exacto, bootstrap, regla pre-registrada."""

import importlib.util
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sp = importlib.util.spec_from_file_location(
    "comparar_test3", RAIZ / "eval" / "diagnostico" / "comparar_test3.py"
)
cmp = importlib.util.module_from_spec(sp)
sys.modules["comparar_test3"] = cmp
sp.loader.exec_module(cmp)

OK = "Dictamen con citas verificadas"


def _caso(i, dictamen, estrato="no_consta", arts=(), crit=()):
    return {
        "id": i, "estrato": estrato,
        "esperado": {"dictamen": dictamen, "articulos": list(arts), "criterios": list(crit),
                     "campos": {"reclamado_previamente": None}},
    }  # fmt: skip


def _pc(i, obtenido, rec=None, citas=(), motivo=OK, alertas=()):
    return {
        "id": i, "obtenido": obtenido, "citas": list(citas), "motivo": motivo,
        "alertas": list(alertas), "evidencias": [],
        "campos_obtenidos": {"reclamado_previamente_a_la_entidad": rec},
    }  # fmt: skip


def test_mcnemar_exacto_bilateral_valores_conocidos():
    assert cmp.mcnemar_exacto(0, 0) == 1.0
    assert cmp.mcnemar_exacto(5, 5) == 1.0
    assert cmp.mcnemar_exacto(0, 5) == pytest.approx(2 * 0.5**5)
    assert cmp.mcnemar_exacto(1, 6) == pytest.approx(2 * (1 + 7) * 0.5**7)
    assert cmp.mcnemar_exacto(6, 1) == cmp.mcnemar_exacto(1, 6)


def test_bootstrap_es_reproducible_y_contiene_la_diferencia_observada():
    a = [True] * 10 + [False] * 10
    b = [True] * 14 + [False] * 6
    r1 = cmp.diff_pareada_ic(a, b, seed=1, n_boot=2000)
    r2 = cmp.diff_pareada_ic(a, b, seed=1, n_boot=2000)
    assert r1 == r2
    d, lo, hi = r1
    assert d == pytest.approx(0.2) and lo <= d <= hi


def test_metricas_por_caso_dictamen_abstencion_y_reclamado():
    c = _caso("S3-01", "insuficiente")
    m = cmp.metricas_caso(c, _pc("S3-01", "insuficiente", rec=False), {})
    assert m["dictamen_ok"] and m["abstencion_correcta"] and not m["abstencion_indebida"]
    assert m["reclamado_obtenido"] is False and m["false_espurio"] and not m["no_consta_ok"]
    c2 = _caso("S3-02", "procede")
    m2 = cmp.metricas_caso(c2, _pc("S3-02", "insuficiente", rec=None), {})
    assert not m2["dictamen_ok"] and m2["abstencion_indebida"] and m2["no_consta_ok"]


def test_cita_v1_y_v2_solo_si_hay_dictamen_emitido():
    c = _caso("S3-03", "procede", arts=["BOE-X#a1"], crit=["CR-01"])
    por_criterio = {"CR-01": {"BOE-Y#a2"}}
    m = cmp.metricas_caso(c, _pc("S3-03", "procede", citas=["BOE-Y#a2.1"]), por_criterio)
    assert m["cita_v1"] is True and m["cita_v2"] is True  # permitido: artículo del criterio
    m = cmp.metricas_caso(c, _pc("S3-03", "procede", citas=["BOE-Z#a9"]), por_criterio)
    assert m["cita_v1"] is False and m["cita_v2"] is False
    m = cmp.metricas_caso(c, _pc("S3-03", "insuficiente"), por_criterio)
    assert m["cita_v1"] is None and m["cita_v2"] is None


def _res(sin, con):
    casos = [_caso(f"S3-{i:02d}", "procede") for i in range(len(sin))]
    ps = [_pc(c["id"], "procede" if ok else "no_procede") for c, ok in zip(casos, sin, strict=True)]
    pc = [_pc(c["id"], "procede" if ok else "no_procede") for c, ok in zip(casos, con, strict=True)]
    return cmp.comparar(casos, ps, pc, {})


def test_discordantes_con_direccion_y_mcnemar():
    res = _res([True, False, False, True, True], [True, True, False, False, False])
    # b = sin acierta y con falla (idx 3,4); c = con acierta y sin falla (idx 1)
    assert res["global"]["b"] == 2 and res["global"]["c"] == 1
    dirs = {d["id"]: d["direccion"] for d in res["discordantes"]}
    assert dirs == {"S3-01": "solo_con", "S3-03": "solo_sin", "S3-04": "solo_sin"}
    assert res["global"]["mcnemar_p"] == 1.0
    assert res["baseline_mayoritaria"] == 1.0  # todos procede


def test_regla_pre_registrada_exige_mejora_p_menor_010_y_no_aumentar_false():
    r = {
        "global": {"c": 8, "b": 1, "mcnemar_p": 0.04},
        "no_consta": {"false_sin": 2, "false_con": 2},
    }
    assert cmp.aplicar_regla(r)["adoptar_con_prompt"] is True
    r["no_consta"]["false_con"] = 3
    assert cmp.aplicar_regla(r)["adoptar_con_prompt"] is False
    r["no_consta"]["false_con"] = 1
    r["global"]["mcnemar_p"] = 0.12
    assert cmp.aplicar_regla(r)["adoptar_con_prompt"] is False
    r["global"].update(mcnemar_p=0.01, c=1, b=8)  # significativo pero empeora
    assert cmp.aplicar_regla(r)["adoptar_con_prompt"] is False


def test_motivos_de_abstencion_usan_las_categorias_del_diagnostico():
    casos = [_caso("S3-01", "insuficiente"), _caso("S3-02", "procede")]
    ps = [
        _pc("S3-01", "insuficiente", motivo="El modelo considera que no hay base suficiente"),
        _pc(
            "S3-02", "insuficiente", motivo="Ningún fragmento recuperado es relevante para decidir"
        ),
    ]
    res = cmp.comparar(casos, ps, ps, {})
    m = res["motivos_abstencion"]["sin"]
    assert m["dictamen_insuficiente_modelo"] == {"n": 1, "correctas": 1, "indebidas": 0}
    assert m["evaluar_0_relevantes"] == {"n": 1, "correctas": 0, "indebidas": 1}
