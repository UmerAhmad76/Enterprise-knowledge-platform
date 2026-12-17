"""Optional BGE semantic embeddings. Install the core 'semantic' extra."""
from core.embeddings.base import Embedder


class BGEEmbedder(Embedder):
    model_name = "bge-small-en-v1.5"
    model_version = "v1"
    dimension = 384

    def __init__(self):
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RuntimeError("Install ekp-core[semantic] to use BGE embeddings") from exc
        self.model = SentenceTransformer("BAAI/bge-small-en-v1.5")
        if self.model.get_sentence_embedding_dimension() != self.dimension:
            raise RuntimeError("Unexpected BGE embedding dimension")

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        return self.model.encode(texts, normalize_embeddings=True).tolist()

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents(["Represent this sentence for searching relevant passages: " + text])[0]
