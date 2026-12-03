class ModelUnavailable(RuntimeError):
    """Un modelo real (embeddings, reranker, LLM) no está instalado o no responde."""


class LLMUnavailable(ModelUnavailable):
    """El LLM no está disponible (Ollama caído, modelo sin descargar, timeout)."""
