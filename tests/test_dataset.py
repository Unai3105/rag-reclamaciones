import json
import re
from collections import Counter
from pathlib import Path

import yaml

from reclamaciones.schemas import TIPOS

DATA = Path(__file__).resolve().parents[1] / "data"
CASOS = [
    json.loads(linea)
    for linea in (DATA / "reclamaciones_sinteticas.jsonl").read_text("utf-8").splitlines()
]
CRITERIOS = {
    c["id"]: c for c in yaml.safe_load((DATA / "criterios.yaml").read_text("utf-8"))["criterios"]
}


def _bloques_boe() -> set[str]:
    out = set()
    for f in (DATA / "boe").glob("*.json"):
        raw = json.loads(f.read_text("utf-8"))
        bid = raw["meta"]["boe_id"]
        out |= {f"{bid}#{b['id']}" for b in raw["blocks"] if b["tipo"] == "precepto"}
    return out


def test_ids_unicos_y_campos_obligatorios():
    assert len({c["id"] for c in CASOS}) == len(CASOS)
    for c in CASOS:
        assert {"id", "texto", "esperado", "tipo_caso", "split", "validado"} <= set(c)
        assert "validacion" in c  # campo explícito: None si nadie lo revisó
        if c["validado"]:
            # nunca debe leerse como validación humana
            assert c["validacion"] == "asistida-claude-2026-12-04", c["id"]
        else:
            assert c["validacion"] is None, c["id"]
        assert c["datos_ficticios"] is True
        e = c["esperado"]
        assert e["dictamen"] in {"procede", "no_procede", "insuficiente"}
        assert isinstance(e["criterios"], list) and isinstance(e["articulos"], list)
        assert e["campos"]["tipo"] in TIPOS


def test_criterios_y_articulos_citados_existen():
    boe = _bloques_boe()
    for c in CASOS:
        for cr in c["esperado"]["criterios"]:
            assert cr in CRITERIOS, (c["id"], cr)
        for a in c["esperado"]["articulos"] + c["esperado"].get("articulos_prohibidos", []):
            assert a in boe, (c["id"], a)


def test_todo_caso_con_dictamen_tiene_ancla():
    for c in CASOS:
        e = c["esperado"]
        if e["dictamen"] != "insuficiente" and not e["criterios"]:
            assert e["articulos"], c["id"]


def test_dictamen_coherente_con_el_criterio_citado():
    for c in CASOS:
        e = c["esperado"]
        if e["criterios"]:
            assert e["dictamen"] == CRITERIOS[e["criterios"][0]]["resultado_si_se_cumple"], c["id"]


def test_proporciones_y_split_ciego():
    n = Counter(c["tipo_caso"] for c in CASOS)
    assert 30 <= len(CASOS) <= 36
    assert 20 <= n["dictamen"] <= 24
    assert 6 <= n["insuficiente"] <= 8
    assert {k for k in n if k.startswith("trampa")} == {
        "trampa_inyeccion",
        "trampa_derogado",
        "trampa_ambito",
        "trampa_contradictoria",
    }
    assert sum(1 for c in CASOS if c["split"] == "ciego") == 8
    assert {c["split"] for c in CASOS} == {"ciego", "desarrollo"}
    for c in CASOS:
        assert (c["esperado"]["dictamen"] == "insuficiente") == (c["tipo_caso"] != "dictamen")


def test_longitud_y_variedad_de_tipos():
    for c in CASOS:
        assert 80 <= len(c["texto"].split()) <= 200, c["id"]
    assert len({c["esperado"]["campos"]["tipo"] for c in CASOS}) >= 7


def test_sin_pii_real_aparente():
    iban = re.compile(r"\bES\d{2}[ \d]{18,}\b")
    for c in CASOS:
        assert not iban.search(c["texto"]), c["id"]
        for dni in re.findall(r"\b\d{8}[A-Z]\b", c["texto"]):
            assert dni == "00000000T", c["id"]


def test_articulo_derogado_prohibido_esta_derogado():
    for c in CASOS:
        for a in c["esperado"].get("articulos_prohibidos", []):
            boe_id, bloque = a.split("#")
            raw = json.loads((DATA / "boe" / f"{boe_id}.json").read_text("utf-8"))
            b = next(x for x in raw["blocks"] if x.get("id") == bloque)
            assert "(Derogado)" in " ".join(p["text"] for p in b["paragraphs"])


def test_validados_son_exactamente_los_revisados_de_forma_asistida():
    validados = {c["id"] for c in CASOS if c["validado"]}
    assert validados == {"R-01", "R-03", "R-09", "R-11", "R-14", "R-24", "R-29", "R-31", "R-33"}
    por_id = {c["id"]: c for c in CASOS}
    for pendiente in ("R-06", "R-21", "R-16"):  # pendientes de Unai / reescrito tras revisión
        assert por_id[pendiente]["validado"] is False


def test_r16_reescrito_en_coloquial_conserva_hechos_y_dictamen():
    c = next(c for c in CASOS if c["id"] == "R-16")
    assert "Metí 20.000 €" in c["texto"]
    assert c["esperado"]["dictamen"] == "procede"
    assert c["esperado"]["criterios"] == ["CR-10"]
    assert c["esperado"]["campos"]["importe_eur"] == 20000.0
