"""Configuración por variables de entorno (prefijo RECL_). Sin secretos."""

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="RECL_", env_file=".env", extra="ignore")

    data_dir: Path = ROOT / "data"
    cache_dir: Path = ROOT / ".cache"

    llm_provider: Literal["ollama", "fake"] = "ollama"
    llm_model: str = "qwen2.5:7b-instruct"
    ollama_url: str = "http://localhost:11434"
    llm_timeout_s: float = 120.0

    embedder: Literal["hf", "hash"] = "hf"
    embed_model: str = "BAAI/bge-m3"

    reranker: Literal["none", "cross-encoder"] = "cross-encoder"  # docs/decisiones.md
    reranker_model: str = "BAAI/bge-reranker-v2-m3"

    trace_path: Path = ROOT / ".cache" / "trazas.jsonl"

    top_k: int = 5
    candidate_k: int = 20


def get_settings() -> Settings:
    return Settings()
