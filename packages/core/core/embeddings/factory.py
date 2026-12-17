"""Use consistent embedding settings in API, worker, CLI and evaluation."""
import os

from core.embeddings.base import Embedder
from core.embeddings.fake import FakeEmbedder


def build_embedder(provider: str, dimension: int) -> Embedder:
    if dimension < 1:
        raise ValueError("Embedding dimension must be positive")
    if provider == "fake":
        return FakeEmbedder(dimension)
    if provider == "bge":
        from core.embeddings.bge import BGEEmbedder

        if dimension != BGEEmbedder.dimension:
            raise ValueError("BGE requires EMBEDDING_DIMENSION=384")
        return BGEEmbedder()
    raise ValueError(f"Unknown embedding provider: {provider}")


def embedder_from_env() -> Embedder:
    return build_embedder(os.getenv("EMBEDDING_PROVIDER", "fake"), int(os.getenv("EMBEDDING_DIMENSION", "64")))
