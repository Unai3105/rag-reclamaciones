from reclamaciones.config import Settings


def test_defaults_sin_secretos():
    s = Settings(_env_file=None)
    assert s.llm_model == "qwen2.5:7b-instruct"
    assert s.ollama_url == "http://localhost:11434"
    assert s.reranker == "none"
    assert s.top_k == 5


def test_override_por_entorno(monkeypatch):
    monkeypatch.setenv("RECL_RERANKER", "cross-encoder")
    monkeypatch.setenv("RECL_TOP_K", "8")
    s = Settings(_env_file=None)
    assert s.reranker == "cross-encoder"
    assert s.top_k == 8


def test_proveedor_invalido_rechazado(monkeypatch):
    import pytest
    from pydantic import ValidationError

    monkeypatch.setenv("RECL_EMBEDDER", "magia")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)
