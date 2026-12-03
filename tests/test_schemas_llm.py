import json

import httpx
import pytest
from pydantic import ValidationError

from reclamaciones.errors import LLMUnavailable
from reclamaciones.llm import FakeLLM, OllamaLLM
from reclamaciones.schemas import Cita, Dictamen


def test_dictamen_con_veredicto_exige_citas():
    with pytest.raises(ValidationError):
        Dictamen(dictamen="procede", abstain=False, motivo="x", citas=[])


def test_abstencion_solo_con_insuficiente():
    with pytest.raises(ValidationError):
        Dictamen(dictamen="procede", abstain=True, motivo="x", citas=[])
    d = Dictamen(dictamen="insuficiente", abstain=True, motivo="sin base")
    assert d.abstain and d.citas == []


def test_dictamen_valido_con_cita():
    d = Dictamen(
        dictamen="no_procede",
        abstain=False,
        motivo="ok",
        citas=[Cita(fragment_id="N#a1.1", cita_literal="texto citado del artículo")],
    )
    assert d.model_dump()["citas"][0]["fragment_id"] == "N#a1.1"


def _ollama(handler):
    return OllamaLLM(
        "http://localhost:11434",
        "qwen2.5:7b-instruct",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )


def test_ollama_envia_temperatura_0_y_devuelve_tokens():
    seen = {}

    def handler(req: httpx.Request) -> httpx.Response:
        seen["body"] = json.loads(req.content)
        seen["url"] = str(req.url)
        return httpx.Response(
            200,
            json={
                "message": {"content": '{"tipo": "otros"}'},
                "prompt_eval_count": 12,
                "eval_count": 5,
            },
        )

    r = _ollama(handler).complete("sistema", "usuario", stage="clasificar")
    assert r.text == '{"tipo": "otros"}'
    assert (r.prompt_tokens, r.completion_tokens) == (12, 5)
    assert seen["url"].endswith("/api/chat")
    assert seen["body"]["model"] == "qwen2.5:7b-instruct"
    assert seen["body"]["options"]["temperature"] == 0
    assert seen["body"]["format"] == "json" and seen["body"]["stream"] is False


def test_ollama_caido_o_sin_modelo_lanza_llm_unavailable():
    def caido(req):
        raise httpx.ConnectError("refused")

    def sin_modelo(req):
        return httpx.Response(404, json={"error": "model 'x' not found"})

    for h in (caido, sin_modelo):
        with pytest.raises(LLMUnavailable):
            _ollama(h).complete("s", "u")


def test_fake_llm_registra_llamadas_por_etapa():
    llm = FakeLLM({"clasificar": '{"tipo": "otros"}'})
    llm.complete("s", "u", stage="clasificar")
    assert llm.calls[0]["stage"] == "clasificar"
    with pytest.raises(KeyError):
        llm.complete("s", "u", stage="otra")
