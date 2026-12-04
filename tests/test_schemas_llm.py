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
    # tope de generación: una salida desbocada (>6000 tokens, observada con el esquema del
    # dictamen) agota el tiempo de espera y tumba el caso como «LLM no disponible»
    assert 0 < seen["body"]["options"]["num_predict"] <= 2048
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


def _ok():
    return httpx.Response(200, json={"message": {"content": "{}"}})


def test_ollama_reintenta_errores_transitorios_y_se_recupera():
    llamadas = []

    def handler(req: httpx.Request) -> httpx.Response:
        llamadas.append(1)
        return httpx.Response(503) if len(llamadas) == 1 else _ok()

    llm = OllamaLLM(
        "http://x",
        "m",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        reintentos=2,
        espera_s=0,
    )
    assert llm.complete("s", "u").text == "{}"
    assert len(llamadas) == 2


def test_ollama_reintentos_acotados_y_luego_llm_no_disponible():
    llamadas = []

    def handler(req: httpx.Request) -> httpx.Response:
        llamadas.append(1)
        raise httpx.ConnectError("caído")

    llm = OllamaLLM(
        "http://x",
        "m",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        reintentos=2,
        espera_s=0,
    )
    with pytest.raises(LLMUnavailable):
        llm.complete("s", "u")
    assert len(llamadas) == 3  # 1 intento + 2 reintentos, ni uno más


def test_ollama_no_reintenta_404_modelo_no_descargado():
    llamadas = []

    def handler(req: httpx.Request) -> httpx.Response:
        llamadas.append(1)
        return httpx.Response(404)

    llm = OllamaLLM(
        "http://x",
        "m",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        reintentos=2,
        espera_s=0,
    )
    with pytest.raises(LLMUnavailable):
        llm.complete("s", "u")
    assert len(llamadas) == 1


def test_campos_acepta_datos_faltantes_null_del_modelo():
    from reclamaciones.schemas import Campos

    assert Campos.model_validate({"datos_faltantes": None}).datos_faltantes == []


def test_ollama_disponible_comprueba_el_modelo_sin_generar():
    def handler(req: httpx.Request) -> httpx.Response:
        assert req.url.path == "/api/tags"
        return httpx.Response(200, json={"models": [{"name": "m:latest"}]})

    cliente = httpx.Client(transport=httpx.MockTransport(handler))
    assert OllamaLLM("http://x", "m", client=cliente).disponible() is True
    assert OllamaLLM("http://x", "otro", client=cliente).disponible() is False

    def caido(req):
        raise httpx.ConnectError("x")

    c2 = httpx.Client(transport=httpx.MockTransport(caido))
    assert OllamaLLM("http://x", "m", client=c2).disponible() is False


def test_ollama_pasa_el_json_schema_en_format_si_se_da():
    seen = {}

    def handler(req: httpx.Request) -> httpx.Response:
        seen["body"] = json.loads(req.content)
        return _ok()

    esquema = {"type": "object", "properties": {"tipo": {"type": "string"}}}
    _ollama(handler).complete("s", "u", stage="clasificar", schema=esquema)
    assert seen["body"]["format"] == esquema
    _ollama(handler).complete("s", "u")
    assert seen["body"]["format"] == "json"
