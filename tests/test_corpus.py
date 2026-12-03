import json
from pathlib import Path

import pytest
import yaml

DATA = Path(__file__).resolve().parents[1] / "data"
BOE_FILES = sorted((DATA / "boe").glob("*.json"))


def test_hay_siete_normas_con_procedencia():
    assert len(BOE_FILES) == 7
    for f in BOE_FILES:
        meta = json.loads(f.read_text(encoding="utf-8"))["meta"]
        for k in ("boe_id", "titulo", "url_fuente", "fecha_descarga", "atribucion", "aviso"):
            assert meta.get(k), (f.name, k)
        assert meta["atribucion"].startswith("Fuente de los datos: Agencia Estatal")
        assert "no oficial" in meta["aviso"]
        assert meta["boe_id"] == f.stem


def _criterios():
    return yaml.safe_load((DATA / "criterios.yaml").read_text(encoding="utf-8"))["criterios"]


def test_criterios_entre_12_y_16_con_id_fuente_y_fecha():
    cs = _criterios()
    assert 12 <= len(cs) <= 16
    assert len({c["id"] for c in cs}) == len(cs)
    for c in cs:
        assert c["regla"] and c["tema"]
        assert c["resultado_si_se_cumple"] in {"procede", "no_procede", "insuficiente"}
        assert c["fuente"]["url"].startswith("https://")
        assert c["fuente"]["fecha_consulta"]


def test_articulos_citados_existen_en_el_boe_descargado():
    for c in _criterios():
        for a in c["articulos_boe"]:
            f = DATA / "boe" / f"{a['boe_id']}.json"
            if not f.exists():
                pytest.fail(f"{c['id']}: falta {f.name}")
            blocks = {b["id"]: b for b in json.loads(f.read_text(encoding="utf-8"))["blocks"]}
            first = blocks[a["bloque"]]["paragraphs"][0]["text"]
            assert first.startswith(a["articulo"] + "."), (c["id"], a)
