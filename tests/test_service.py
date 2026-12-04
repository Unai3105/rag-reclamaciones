from pathlib import Path

import pytest

from reclamaciones.config import Settings
from reclamaciones.service import Servicio

DATA = Path(__file__).resolve().parents[1] / "data"
RECLAMACION = (
    "Mi banco me ha cobrado una comisión de mantenimiento por un servicio que nunca solicité. "
    "Pido que me devuelvan el importe."
)


@pytest.fixture
def settings_sin_modelos(tmp_path):
    # Sin modelos instalados ni Ollama: el puerto 1 rechaza la conexión al instante.
    return Settings(
        _env_file=None,
        data_dir=DATA,
        cache_dir=tmp_path / "cache",
        embedder="hf",
        llm_provider="ollama",
        ollama_url="http://127.0.0.1:1",
    )


def test_modo_degradado_sin_llm_devuelve_insuficiente_con_evidencias(settings_sin_modelos):
    try:
        import llama_index.embeddings.huggingface  # noqa: F401
    except ImportError:
        pass
    else:
        pytest.skip("el extra [modelos] está instalado")
    out = Servicio.desde_settings(settings_sin_modelos).dictaminar(RECLAMACION)
    assert out.dictamen == "insuficiente"
    assert out.abstain is True
    assert out.motivo == "LLM no disponible"
    assert out.servicio_degradado is True
    assert out.evidencias, "la recuperación BM25 debe seguir funcionando"
    assert any("EHA" in e.norma or "2899" in e.fragment_id for e in out.evidencias[:5])
    assert "recuperacion_solo_bm25" in out.alertas


def test_buscar_funciona_sin_modelos(settings_sin_modelos):
    try:
        import llama_index.embeddings.huggingface  # noqa: F401
    except ImportError:
        pass
    else:
        pytest.skip("el extra [modelos] está instalado (cargaría bge-m3 real)")
    hits = Servicio.desde_settings(settings_sin_modelos).buscar(
        "plazo máximo del expediente de reclamación", top_k=3
    )
    assert len(hits) == 3
