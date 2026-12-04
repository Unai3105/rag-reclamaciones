"""Interfaz LLM y proveedores: Ollama (HTTP local), simulado para tests."""

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

import httpx

from reclamaciones.config import Settings
from reclamaciones.errors import LLMUnavailable

MAX_TOKENS_SALIDA = 1024  # las salidas JSON de este sistema caben de sobra en ~400 tokens


@dataclass
class LLMResponse:
    text: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_s: float = 0.0


class LLM(Protocol):
    name: str

    def complete(
        self, system: str, user: str, *, stage: str = "", schema: dict | None = None
    ) -> LLMResponse: ...


class OllamaLLM:
    """Ollama vía HTTP (localhost:11434). Temperatura 0 y salida JSON."""

    def __init__(
        self,
        url: str,
        model: str,
        timeout_s: float = 120.0,
        client: httpx.Client | None = None,
        reintentos: int = 2,
        espera_s: float = 1.0,
    ):
        self.name = f"ollama:{model}"
        self.url, self.model = url.rstrip("/"), model
        self.reintentos, self.espera_s = reintentos, espera_s
        self._client = client or httpx.Client(timeout=timeout_s)

    def complete(
        self, system: str, user: str, *, stage: str = "", schema: dict | None = None
    ) -> LLMResponse:
        body = {
            "model": self.model,
            "stream": False,
            "format": schema or "json",  # con esquema, decodificación restringida
            "options": {"temperature": 0, "seed": 0, "num_predict": MAX_TOKENS_SALIDA},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        t0 = time.perf_counter()
        data = self._post(body)
        return LLMResponse(
            text=data["message"]["content"],
            prompt_tokens=int(data.get("prompt_eval_count", 0)),
            completion_tokens=int(data.get("eval_count", 0)),
            latency_s=time.perf_counter() - t0,
        )

    def disponible(self) -> bool:
        """Ollama responde y el modelo configurado está descargado (sin generar texto)."""
        try:
            r = self._client.get(f"{self.url}/api/tags", timeout=3.0)
            r.raise_for_status()
            nombres = {m.get("name", "") for m in r.json().get("models", [])}
        except (httpx.HTTPError, ValueError):
            return False
        return self.model in nombres or f"{self.model}:latest" in nombres

    def _post(self, body: dict) -> dict:
        """POST con reintentos acotados (1 + `reintentos`) solo para fallos transitorios."""
        for intento in range(self.reintentos + 1):
            ultimo = intento == self.reintentos
            try:
                r = self._client.post(f"{self.url}/api/chat", json=body)
                r.raise_for_status()
                return r.json()
            except httpx.HTTPStatusError as e:
                code = e.response.status_code
                if code == 404:  # modelo sin descargar: reintentar no sirve
                    raise LLMUnavailable("Ollama respondió 404: modelo no descargado") from e
                if code < 500 or ultimo:
                    raise LLMUnavailable(f"Ollama respondió {code}: {e}") from e
            except httpx.HTTPError as e:
                if ultimo:
                    raise LLMUnavailable(f"Ollama no responde en {self.url}: {e}") from e
            time.sleep(self.espera_s * (2**intento))
        raise AssertionError("inalcanzable")  # pragma: no cover


EXTRAER_VACIO = (
    '{"producto": null, "entidad": null, "importe_eur": null, "fecha_hechos": null, '
    '"pretension": null, "reclamado_previamente_a_la_entidad": null, '
    '"via_judicial_en_curso": null, "datos_faltantes": []}'
)


class FakeLLM:
    """LLM simulado y determinista para tests: una respuesta (o función) por etapa."""

    name = "fake"

    def __init__(self, responses: dict[str, str | Callable[[str, str], str]]):
        self.responses = responses
        self.calls: list[dict] = []

    def complete(
        self, system: str, user: str, *, stage: str = "", schema: dict | None = None
    ) -> LLMResponse:
        self.calls.append({"stage": stage, "system": system, "user": user, "schema": schema})
        r = self.responses[stage]
        return LLMResponse(text=r(system, user) if callable(r) else r, prompt_tokens=1)


def make_llm(s: Settings) -> LLM:
    if s.llm_provider == "fake":
        # Solo para humo local: nunca emite veredicto, así que el flujo siempre se abstiene.
        return FakeLLM(
            {
                "clasificar": '{"tipo": "otros"}',
                "extraer": EXTRAER_VACIO,
                "evaluar": '{"relevantes": []}',
                "dictamen": '{"dictamen": "insuficiente", "razonamiento": "simulado", "citas": []}',
            }
        )
    return OllamaLLM(s.ollama_url, s.llm_model, s.llm_timeout_s)
