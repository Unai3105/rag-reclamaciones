import json

from fastapi.testclient import TestClient

from reclamaciones.api import create_app
from reclamaciones.schemas import Cita, Dictamen


class ServicioFalso:
    alertas: list[str] = []
    llm = type("L", (), {"name": "fake"})()
    retriever = type("R", (), {"mode": "bm25"})()

    def llm_disponible(self) -> bool:
        return True

    def dictaminar(self, reclamacion: str) -> Dictamen:
        return Dictamen(
            dictamen="procede",
            abstain=False,
            motivo="ok",
            citas=[Cita(fragment_id="N#a1", cita_literal="texto citado literal")],
            trazas=[
                {"etapa": "clasificar", "latencia_s": 0.5, "tokens_entrada": 10, "intentos": 1},
                {"etapa": "recuperar", "latencia_s": 0.1, "n_evidencias": 5},
            ],
        )


def _cliente(tmp_path):
    traza = tmp_path / "trazas.jsonl"
    app = create_app(servicio=ServicioFalso(), trace_path=traza)
    return TestClient(app), traza


def test_salud_informa_modo_y_llm(tmp_path):
    c, _ = _cliente(tmp_path)
    r = c.get("/salud")
    assert r.status_code == 200
    assert r.json()["estado"] == "ok"
    assert r.json()["recuperacion"] == "bm25"
    assert r.json()["llm"] == "fake"


def test_dictamen_devuelve_el_esquema(tmp_path):
    c, _ = _cliente(tmp_path)
    r = c.post("/dictamen", json={"reclamacion": "Me cobraron una comisión que no pedí."})
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["dictamen"] == "procede"
    assert cuerpo["citas"][0]["fragment_id"] == "N#a1"


def test_dictamen_rechaza_texto_vacio_o_ausente(tmp_path):
    c, _ = _cliente(tmp_path)
    assert c.post("/dictamen", json={"reclamacion": ""}).status_code == 422
    assert c.post("/dictamen", json={}).status_code == 422


def test_traza_jsonl_una_linea_por_etapa_con_mismo_id_de_peticion(tmp_path):
    c, traza = _cliente(tmp_path)
    c.post("/dictamen", json={"reclamacion": "texto de prueba"})
    lineas = [json.loads(x) for x in traza.read_text("utf-8").splitlines()]
    assert [x["etapa"] for x in lineas] == ["clasificar", "recuperar", "resultado"]
    assert len({x["id_peticion"] for x in lineas}) == 1
    assert lineas[0]["latencia_s"] == 0.5
    assert lineas[-1]["dictamen"] == "procede"
    assert "texto de prueba" not in traza.read_text("utf-8")  # la reclamación no se registra


def test_salud_refleja_ollama_caido_como_degradado(tmp_path):
    class SinLLM(ServicioFalso):
        def llm_disponible(self) -> bool:
            return False

    c = TestClient(create_app(servicio=SinLLM(), trace_path=tmp_path / "t.jsonl"))
    r = c.get("/salud").json()
    assert r["estado"] == "degradado"
    assert r["llm_disponible"] is False


def test_salud_ok_si_llm_responde(tmp_path):
    class ConLLM(ServicioFalso):
        def llm_disponible(self) -> bool:
            return True

    c = TestClient(create_app(servicio=ConLLM(), trace_path=tmp_path / "t.jsonl"))
    assert c.get("/salud").json()["estado"] == "ok"
