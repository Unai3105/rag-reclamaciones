"""Interfaces Embedder / Reranker y sus proveedores.

Reales (se cargan de forma perezosa; los modelos NO se descargan al importar):
  - HFEmbedder: HuggingFaceEmbedding de LlamaIndex (por defecto BAAI/bge-m3).
  - CrossEncoderReranker: sentence-transformers CrossEncoder (bge-reranker-v2-m3).
Deterministas (tests y desarrollo sin modelos):
  - HashEmbedder: bolsa de palabras con hashing; sin semántica, pero estable.
  - OverlapReranker: solapamiento léxico con la consulta.
"""

import hashlib
import json
import math
import re
import unicodedata
from pathlib import Path
from typing import Any, Protocol

from llama_index.core.base.embeddings.base import BaseEmbedding

from reclamaciones.config import Settings
from reclamaciones.errors import ModelUnavailable

# bge-reranker admite 8192 tokens; sin tope, 20 pares largos por consulta tardan minutos.
# 512 es el valor recomendado por el autor del modelo para reranking de pasajes.
MAX_LEN_RERANKER = 512
TOKEN_RE = re.compile(r"\w+", re.UNICODE)


class Embedder(Protocol):
    name: str

    def embed_texts(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class Reranker(Protocol):
    name: str

    def rerank(self, query: str, texts: list[str]) -> list[float]:
        """Una puntuación por texto (mayor = más relevante)."""
        ...


def _tokens(text: str) -> list[str]:
    t = unicodedata.normalize("NFKD", text.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return TOKEN_RE.findall(t)


class HashEmbedder:
    def __init__(self, dim: int = 512):
        self.dim = dim
        self.name = f"hash-{dim}"

    def _embed(self, text: str) -> list[float]:
        v = [0.0] * self.dim
        for tok in _tokens(text):
            h = int.from_bytes(hashlib.sha1(tok.encode("utf-8")).digest()[:8], "big")
            v[h % self.dim] += 1.0 if (h >> 63) & 1 else -1.0
        norm = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / norm for x in v]

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)


def kwargs_dispositivo() -> dict[str, Any]:
    """fp16 solo con GPU (el modelo fp32 de 568M parámetros ocupa 2,3 GB; en fp16, la mitad).

    Con dos modelos HF más el LLM en 12 GB, fp32 desborda la VRAM y la ejecución se arrastra.
    """
    import torch

    return {"dtype": torch.float16} if torch.cuda.is_available() else {}


class HFEmbedder:
    def __init__(self, model_name: str):
        try:
            from llama_index.embeddings.huggingface import HuggingFaceEmbedding
        except ImportError as e:
            raise ModelUnavailable(
                "Embeddings reales no disponibles: instala el extra [modelos] "
                "(scripts/setup-modelos.ps1)."
            ) from e
        self.name = model_name
        self._model = HuggingFaceEmbedding(model_name=model_name, model_kwargs=kwargs_dispositivo())

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return self._model.get_text_embedding_batch(texts)

    def embed_query(self, text: str) -> list[float]:
        return self._model.get_query_embedding(text)


class CachedEmbedder:
    """Caché en disco por hash del texto (el índice vectorial real tarda minutos en CPU)."""

    def __init__(self, inner: Embedder, path: Path | None):
        self.inner, self.path, self.name = inner, path, inner.name
        self._mem: dict[str, list[float]] = {}
        if path and path.exists():
            self._mem = json.loads(path.read_text(encoding="utf-8"))

    def _key(self, text: str) -> str:
        return hashlib.sha1(f"{self.name}\n{text}".encode()).hexdigest()

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        missing = [t for t in texts if self._key(t) not in self._mem]
        if missing:
            for t, v in zip(missing, self.inner.embed_texts(missing), strict=True):
                self._mem[self._key(t)] = v
            if self.path:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                self.path.write_text(json.dumps(self._mem), encoding="utf-8")
        return [self._mem[self._key(t)] for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self.inner.embed_query(text)


class LlamaEmbedderAdapter(BaseEmbedding):
    """Expone un Embedder propio como embed_model de LlamaIndex."""

    inner: Any

    def _get_query_embedding(self, query: str) -> list[float]:
        return self.inner.embed_query(query)

    async def _aget_query_embedding(self, query: str) -> list[float]:
        return self.inner.embed_query(query)

    def _get_text_embedding(self, text: str) -> list[float]:
        return self.inner.embed_texts([text])[0]

    def _get_text_embeddings(self, texts: list[str]) -> list[list[float]]:
        return self.inner.embed_texts(texts)


class OverlapReranker:
    name = "overlap"

    def rerank(self, query: str, texts: list[str]) -> list[float]:
        q = set(_tokens(query))
        return [len(q & set(_tokens(t))) / (len(q) or 1) for t in texts]


class CrossEncoderReranker:
    def __init__(self, model_name: str):
        try:
            from sentence_transformers import CrossEncoder
        except ImportError as e:
            raise ModelUnavailable(
                "Reranker real no disponible: instala el extra [modelos] "
                "(scripts/setup-modelos.ps1)."
            ) from e
        self.name = model_name
        self._model = CrossEncoder(
            model_name, max_length=MAX_LEN_RERANKER, model_kwargs=kwargs_dispositivo()
        )

    def rerank(self, query: str, texts: list[str]) -> list[float]:
        return [float(s) for s in self._model.predict([(query, t) for t in texts])]


def make_embedder(s: Settings) -> Embedder:
    inner: Embedder = HashEmbedder() if s.embedder == "hash" else HFEmbedder(s.embed_model)
    return CachedEmbedder(inner, s.cache_dir / f"emb-{inner.name.replace('/', '_')}.json")


def make_reranker(s: Settings) -> Reranker | None:
    return CrossEncoderReranker(s.reranker_model) if s.reranker == "cross-encoder" else None
