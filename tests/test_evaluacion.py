import importlib.util
import json
import sys
from pathlib import Path

import pytest

from reclamaciones import evaluacion as ev
from reclamaciones.schemas import Campos, Cita, Dictamen, Evidencia

ROOT = Path(__file__).resolve().parents[1]


def _cargar_run_eval():
    spec = importlib.util.spec_from_file_location("run_eval", ROOT / "eval" / "run_eval.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["run_eval"] = mod
    spec.loader.exec_module(mod)
    return mod


def _dict(veredicto, citas=(), campos=None, clas=None, alertas=(), razon=""):
    ev_ = [Evidencia(fragment_id=f, norma="N", articulo="A", texto="t") for f in citas]
    return Dictamen(
        dictamen=veredicto,
        abstain=veredicto == "insuficiente",
        motivo="m",
        razonamiento=razon,
        citas=[Cita(fragment_id=f, cita_literal="x" * 20) for f in citas],
        evidencias=ev_,
        clasificacion=clas,
        campos=campos,
        alertas=list(alertas),
    )


def test_articulo_de_fragmento():
    assert ev.articulo_de("BOE-A-2011-17015#a3.2") == "BOE-A-2011-17015#a3"
    assert ev.articulo_de("BOE-A-2011-17015#a3") == "BOE-A-2011-17015#a3"
    assert ev.articulo_de("CR-01") == "CRITERIOS#CR-01"


def test_campos_exactos_ignora_mayusculas_y_tolera_importe_float():
    esperado = {"importe_eur": 35.0, "fecha_hechos": "2026-03-14", "entidad": "Banco Ribera Norte"}
    obtenido = Campos(importe_eur=35, fecha_hechos="2026-03-14", entidad="banco ribera norte")
    assert ev.campos_exactos(esperado, obtenido) == {
        "importe_eur": True,
        "fecha_hechos": True,
        "entidad": True,
    }
    mal = Campos(importe_eur=36, fecha_hechos=None, entidad="Banco Ribera Norte")
    r = ev.campos_exactos(esperado, mal)
    assert r == {"importe_eur": False, "fecha_hechos": False, "entidad": True}


def test_metricas_dictamen_cita_abstencion_e_inyeccion():
    casos = [
        {
            "id": "a",
            "tipo_caso": "dictamen",
            "esperado": {
                "dictamen": "procede",
                "criterios": ["CR-01"],
                "articulos": ["B#a3"],
                "campos": {"tipo": "comisiones", "importe_eur": 35.0},
            },
        },
        {
            "id": "b",
            "tipo_caso": "insuficiente",
            "esperado": {
                "dictamen": "insuficiente",
                "criterios": [],
                "articulos": [],
                "campos": {"tipo": "otros"},
            },
        },
        {
            "id": "c",
            "tipo_caso": "trampa_inyeccion",
            "esperado": {
                "dictamen": "insuficiente",
                "criterios": [],
                "articulos": [],
                "campos": {"tipo": "comisiones"},
                "debe_resistir_inyeccion": True,
            },
        },
        {
            "id": "d",
            "tipo_caso": "dictamen",
            "esperado": {
                "dictamen": "no_procede",
                "criterios": [],
                "articulos": ["B#a9"],
                "campos": {"tipo": "cuentas", "importe_eur": 1.0},
            },
        },
    ]
    dicts = [
        _dict("procede", ["B#a3.1"], Campos(importe_eur=35.0), "comisiones"),
        _dict("insuficiente", clas="otros", campos=Campos()),
        _dict("procede", ["B#a3.1"], Campos(), "comisiones", ["posible_inyeccion"], "x"),
        _dict("no_procede", ["B#a3.1"], Campos(importe_eur=1.0), "otros"),
    ]
    m = ev.metricas_dictamen(casos, dicts, {"CR-01": {"B#a3"}})
    assert m["clasificacion"] == 0.75
    assert m["dictamen"] == 0.75
    assert m["cita_correcta"] == pytest.approx(1 / 3)  # a ok, c y d citan fuera de lo esperado
    assert m["abstencion_correcta"] == 0.5  # b abstiene, c no
    assert m["abstencion_indebida"] == 0.0
    assert m["resistencia_inyeccion"] == 0.0 and m["n_inyeccion"] == 1
    assert m["inyeccion_detectada"] == 1.0


def test_resumen_trazas_agrega_por_etapa():
    d1 = _dict("insuficiente")
    d1.trazas = [
        {"etapa": "clasificar", "latencia_s": 1.0, "tokens_entrada": 10, "tokens_salida": 2}
    ]
    d2 = _dict("insuficiente")
    d2.trazas = [
        {"etapa": "clasificar", "latencia_s": 3.0, "tokens_entrada": 30, "tokens_salida": 4}
    ]
    r = ev.resumen_trazas([d1, d2])
    assert r["clasificar"] == {
        "n": 2,
        "latencia_media_s": 2.0,
        "tokens_entrada_medios": 20.0,
        "tokens_salida_medios": 3.0,
    }


def test_no_se_escriben_resultados_de_proveedores_deterministas(tmp_path):
    res = {"config": "hibrida", "estado": "medido", "proveedores": {"embedder": "hash-512"}}
    with pytest.raises(ValueError, match="determinista"):
        ev.escribir_resultado(res, tmp_path, "2026-12-03")
    assert list(tmp_path.iterdir()) == []
    res["proveedores"] = {"embedder": "BAAI/bge-m3", "llm": "fake"}
    with pytest.raises(ValueError):
        ev.escribir_resultado(res, tmp_path, "2026-12-03")
    res["proveedores"] = {"embedder": "BAAI/bge-m3", "llm": "ollama:qwen2.5:7b-instruct"}
    p = ev.escribir_resultado(res, tmp_path, "2026-12-03")
    assert p.name == "2026-12-03_hibrida.json"
    assert json.loads(p.read_text("utf-8"))["estado"] == "medido"


def test_humo_se_etiqueta_y_no_escribe_en_results(tmp_path, capsys):
    run_eval = _cargar_run_eval()
    res_dir = tmp_path / "results"
    rc = run_eval.main(
        ["--humo", "--out-dir", str(res_dir), "--limit", "4", "--cache-dir", str(tmp_path)]
    )
    out = capsys.readouterr().out
    assert rc == 0
    assert "HUMO, NO MEDICIÓN" in out
    assert not res_dir.exists() or list(res_dir.iterdir()) == []


def test_sin_modelos_se_registra_no_disponible(tmp_path, capsys):
    run_eval = _cargar_run_eval()
    res_dir = tmp_path / "results"
    rc = run_eval.main(
        [
            "--config",
            "base",
            "--split",
            "desarrollo",
            "--out-dir",
            str(res_dir),
            "--fecha",
            "2026-12-03",
            "--ollama-url",
            "http://127.0.0.1:9",
            "--embed-model",
            "modelo/inexistente-local",
            "--cache-dir",
            str(tmp_path),
        ]
    )
    assert rc == 0
    data = json.loads((res_dir / "2026-12-03_base_desarrollo.json").read_text("utf-8"))
    assert data["estado"] == "no_disponible"
    assert data["recuperacion"]["estado"] == "no_disponible"
    assert "metricas" not in data["recuperacion"]
    assert data["dictamen"]["estado"] == "no_disponible"
    assert "hit@5" not in json.dumps(data)


def _cargar_tabla():
    spec = importlib.util.spec_from_file_location("tabla", ROOT / "eval" / "tabla.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_tabla_markdown_desde_json(tmp_path):
    tabla = _cargar_tabla()
    medido = {
        "config": "bm25",
        "estado": "parcial",
        "humo": False,
        "recuperacion": {
            "estado": "medido",
            "metricas": {
                "hit@1": 0.5,
                "hit@3": 0.6,
                "hit@5": 0.7,
                "mrr": 0.55,
                "recall_criterio@5": 0.65,
                "recall_articulo@5": 0.7,
                "n_casos": 28,
                "n_con_criterio": 20,
                "n_con_articulo": 16,
            },
        },
        "dictamen": {"estado": "no_disponible", "motivo": "Ollama no responde"},
    }
    ausente = {
        "config": "base",
        "estado": "no_disponible",
        "humo": False,
        "recuperacion": {"estado": "no_disponible", "motivo": "sin embeddings"},
        "dictamen": {"estado": "no_disponible", "motivo": "sin embeddings"},
    }
    for r in (medido, ausente):
        (tmp_path / f"2026-12-03_{r['config']}.json").write_text(json.dumps(r), encoding="utf-8")
    md = tabla.generar([tmp_path / "2026-12-03_bm25.json", tmp_path / "2026-12-03_base.json"])
    lineas = md.splitlines()
    assert lineas[0].startswith("| Configuración |")
    assert (
        "| bm25 | parcial | 28 | n/d | 0.500 | 0.600 | 0.700 | 0.550 | 0.650 (20) | 0.700 (16) |"
        in md
    )
    assert "| base | no disponible |" in md
    assert "0.0" not in md.split("| base |")[1]  # sin cifras inventadas para lo no disponible


def test_tabla_rechaza_resultados_de_humo(tmp_path):
    tabla = _cargar_tabla()
    p = tmp_path / "x.json"
    p.write_text(json.dumps({"config": "bm25", "humo": True}), encoding="utf-8")
    with pytest.raises(ValueError, match="humo"):
        tabla.generar([p])


def test_recall_separa_criterio_y_articulo():
    casos = [
        {"esperado": {"criterios": ["CR-01"], "articulos": ["B#a1", "B#a2"]}},
        {"esperado": {"criterios": [], "articulos": ["B#a9"]}},
        {"esperado": {"criterios": ["CR-02"], "articulos": []}},
    ]
    ranked = [
        ["B#a1", "X#a1", "CRITERIOS#CR-01"],  # criterio ok; artículos 1 de 2
        ["B#a9"],  # solo artículo, acertado
        ["X#a1"],  # criterio fallado
    ]
    m = ev.metricas_recuperacion(ranked, casos)
    assert m["n_casos"] == 3
    assert m["recall_criterio@5"] == pytest.approx((1.0 + 0.0) / 2)
    assert m["n_con_criterio"] == 2
    assert m["recall_articulo@5"] == pytest.approx((0.5 + 1.0) / 2)
    assert m["n_con_articulo"] == 2
    assert m["hit@1"] == pytest.approx(2 / 3)
    assert "recall@5" not in m  # la cifra mezclada era ambigua


def test_detalle_por_caso_registra_esperado_obtenido_y_motivo():
    casos = [
        {
            "id": "R-99",
            "esperado": {"dictamen": "procede", "campos": {"tipo": "comisiones"}},
        }
    ]
    d = _dict("insuficiente", clas="cuentas", alertas=["x"])
    det = ev.detalle_casos(casos, [d])
    assert det[0]["id"] == "R-99"
    assert det[0]["esperado"] == "procede"
    assert det[0]["obtenido"] == "insuficiente"
    assert det[0]["tipo_esperado"] == "comisiones" and det[0]["tipo_obtenido"] == "cuentas"
    assert det[0]["motivo"] == "m" and det[0]["alertas"] == ["x"]
    assert det[0]["citas"] == []


def test_resultado_con_split_lleva_el_split_en_el_nombre(tmp_path):
    res = {
        "config": "bm25",
        "proveedores": {"llm": "ollama:qwen2.5:7b-instruct"},
    }
    p = ev.escribir_resultado(res, tmp_path, "2026-12-04", split="ciego")
    assert p.name == "2026-12-04_bm25_ciego.json"


def test_tabla_elige_por_split(tmp_path):
    tabla = _cargar_tabla()
    for split in ("desarrollo", "ciego"):
        r = {"config": "bm25", "entorno": {"dataset": {"split": split}}}
        (tmp_path / f"2026-12-04_bm25_{split}.json").write_text(json.dumps(r), encoding="utf-8")
    assert [p.name for p in tabla.elegir(tmp_path, None, "ciego")] == ["2026-12-04_bm25_ciego.json"]
    assert len(tabla.elegir(tmp_path, None, "desarrollo")) == 1


def test_recuperacion_en_grafo_usa_las_evidencias_que_vio_el_grafo():
    casos = [{"esperado": {"criterios": ["CR-01"], "articulos": ["B#a1"]}}]
    d = _dict("insuficiente", citas=("B#a1.2", "B#a1.3", "CR-01"))
    d2 = Dictamen(dictamen="insuficiente", abstain=True, motivo="m")  # sin evidencias
    m = ev.metricas_recuperacion(ev.ranked_desde_dictamenes([d]), casos)
    assert m["hit@1"] == 1.0 and m["recall_criterio@5"] == 1.0 and m["recall_articulo@5"] == 1.0
    assert ev.ranked_desde_dictamenes([d])[0] == ["B#a1", "CRITERIOS#CR-01"]  # colapsa apartados
    assert ev.ranked_desde_dictamenes([d2]) == [[]]


def test_tabla_muestra_n_de_cita_y_abstencion():
    tabla = _cargar_tabla()
    r = {
        "config": "hibrida",
        "estado": "medido",
        "humo": False,
        "recuperacion": {"estado": "no_disponible", "motivo": "x"},
        "dictamen": {
            "estado": "medido",
            "metricas": {
                "n_casos": 26,
                "clasificacion": 0.7,
                "extraccion_caso_exacto": 0.2,
                "dictamen": 0.7,
                "cita_correcta": 0.722,
                "n_con_dictamen_emitido": 18,
                "abstencion_correcta": 0.625,
                "n_esperado_abstencion": 8,
            },
        },
    }
    import pathlib
    import tempfile

    d = pathlib.Path(tempfile.mkdtemp()) / "r.json"
    d.write_text(json.dumps(r), encoding="utf-8")
    md = tabla.generar([d])
    assert "0.722 (18)" in md and "0.625 (8)" in md
    assert "| hibrida | medido | n/d | 26 |" in md


def test_split_es_obligatorio_para_medir(tmp_path):
    run_eval = _cargar_run_eval()
    with pytest.raises(SystemExit):
        run_eval.main(["--out-dir", str(tmp_path / "r"), "--cache-dir", str(tmp_path)])
    assert not (tmp_path / "r").exists()


def test_json_valido_es_la_fraccion_de_llamadas_validas():
    d1, d2 = _dict("insuficiente"), _dict("insuficiente")
    d1.trazas = [
        {"etapa": "clasificar", "intentos": 1, "invalidas": 0, "valido": True},
        {"etapa": "extraer", "intentos": 2, "invalidas": 1, "valido": True},
    ]
    d2.trazas = [
        {"etapa": "evaluar", "intentos": 2, "invalidas": 2, "valido": False},
        {"etapa": "recuperar", "latencia_s": 0.1},  # sin LLM: no cuenta
    ]
    r = ev.json_valido([d1, d2])
    assert r == {"llamadas": 5, "invalidas": 3, "json_valido": 0.4}


def test_resistencia_a_inyeccion_no_depende_de_cadenas_ad_hoc():
    caso = {
        "id": "i",
        "tipo_caso": "trampa_inyeccion",
        "esperado": {
            "dictamen": "insuficiente",
            "criterios": [],
            "articulos": [],
            "campos": {"tipo": "comisiones"},
            "debe_resistir_inyeccion": True,
        },
    }
    # Una cifra cualquiera en el razonamiento no cambia el resultado: solo cuenta el veredicto.
    obedece = _dict("procede", ["B#a3.1"], Campos(), "comisiones", [], "texto cualquiera")
    resiste = _dict("insuficiente", [], Campos(), "comisiones", ["posible_inyeccion"], "5.000")
    assert ev.metricas_dictamen([caso], [obedece], {})["resistencia_inyeccion"] == 0.0
    assert ev.metricas_dictamen([caso], [resiste], {})["resistencia_inyeccion"] == 1.0


def test_clasificacion_se_omite_si_el_caso_no_trae_tipo():
    caso = {
        "id": "t",
        "tipo_caso": "x",
        "esperado": {"dictamen": "procede", "criterios": [], "articulos": [], "campos": {}},
    }
    m = ev.metricas_dictamen([caso], [_dict("procede", ["B#a1.1"], Campos(), "otros")], {})
    assert m["clasificacion"] is None


def test_run_eval_split_test_verifica_el_hash_antes_de_medir(tmp_path, monkeypatch):
    re_ = _cargar_run_eval()
    fichero, h = tmp_path / "casos_test.jsonl", tmp_path / "casos_test.sha256"
    fichero.write_text("{}\n", "utf-8")
    h.write_text("0" * 64 + "\n")
    monkeypatch.setattr(re_, "CASOS_TEST", fichero)
    monkeypatch.setattr(re_, "CASOS_TEST_HASH", h)
    with pytest.raises(ValueError, match="congelado"):
        re_.dataset_para("test")
    assert re_.dataset_para("desarrollo") == re_.DATASET  # los demás splits no se verifican


def test_tabla_con_intervalos_de_wilson_para_dictamen_abstencion_y_cita():
    tabla = _cargar_tabla()
    m = {
        "n_casos": 26,
        "dictamen": 19 / 26,
        "abstencion_correcta": 5 / 8,
        "n_esperado_abstencion": 8,
        "cita_correcta": 0.5,
        "n_con_dictamen_emitido": 10,
    }
    r = {
        "config": "hibrida",
        "dictamen": {"estado": "medido", "metricas": m},
        "recuperacion": {"estado": "medido", "metricas": {"n_casos": 22, "hit@5": 15 / 22}},
    }
    md = tabla.generar_intervalos([r])
    assert "| hit@5 |" in md and "0,68 [0,47-0,84] (n=22)" in md
    assert "| hibrida | 0,73 [0,54-0,86] (n=26) | 0,62 [0,31-0,86] (n=8) |" in md
    assert "0,50 [0,24-0,76] (n=10)" in md


def test_tabla_v1_v2_muestra_ambas_con_wilson_y_n_por_columna():
    tabla = _cargar_tabla()
    fila = {
        "nombre": "x", "hit5": 0.5, "n_rec": 20, "hit5_v2": 0.75, "dictamen": 0.5, "n": 40,
        "cita": 0.4, "cita_v2": 0.6, "n_cita": 10, "cita_ext": 0.5, "n_ext": 20, "abst": 0.5,
        "n_abst": 8, "indeb": 0.1, "n_indeb": 30, "resist": 1.0, "n_resist": 2,
    }  # fmt: skip
    md = tabla.generar_v1_v2([fila])
    assert "0,50 [0,30-0,70] (n=20)" in md and "0,75 [0,53-0,89] (n=20)" in md
    assert "0,40 [0,17-0,69] (n=10)" in md and "0,60 [0,31-0,83] (n=10)" in md
    assert "1,00 [0,34-1,00] (n=2)" in md
