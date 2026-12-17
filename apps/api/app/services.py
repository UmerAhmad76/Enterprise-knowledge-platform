"""Chat ki dependencies: embedder, search, reranker aur LLM. Settings se bante hain, aur tests inhe override kar sakte hain."""
from dataclasses import dataclass
from functools import lru_cache

from core.embeddings.base import Embedder
from core.embeddings.factory import build_embedder
from core.llm.base import LLM
from core.retrieval.pipeline import SearchFn
from core.retrieval.reranker import NoopReranker, Reranker
from core.search_index.client import make_opensearch_client
from core.search_index.index_manager import ACTIVE_ALIAS, build_index_name
from core.search_index.local import make_local_search
from core.search_index.search import make_search

from app.config import Settings, get_settings
from app.db import SessionLocal


@dataclass(frozen=True)
class ChatServices:
    """Ek jagah sab dependencies: route sirf ye object leta hai."""

    embedder: Embedder
    search: SearchFn
    llm: LLM
    reranker: Reranker
    authorize: bool = True  # test doubles may opt out; live services always verify SQL ACL


@lru_cache
def get_chat_services() -> ChatServices:
    """Pehli call par banta hai, phir same object milta hai. OpenSearch client yahin ek dafa banta hai."""
    settings = get_settings()
    embedder = _build_embedder(settings)
    if settings.search_provider == "local":
        search = make_local_search(SessionLocal, embedder)
    else:
        client = make_opensearch_client(settings.opensearch_url)
        expected_index = build_index_name(embedder.model_name, embedder.model_version)

        def search(body):
            aliases = client.indices.get_alias(name=ACTIVE_ALIAS)
            if set(aliases) != {expected_index}:
                raise RuntimeError("Active search index does not match configured embedding model")
            return make_search(client, index=expected_index)(body)
    return ChatServices(
        embedder=embedder,
        search=search,
        llm=_build_llm(settings),
        reranker=NoopReranker(),
        authorize=True,
    )


def _build_embedder(settings: Settings) -> Embedder:
    """Embedder bhi LLM ki tarah settings se banta hai, taake dono provider ek saath badlein aur mismatch na ho."""
    return build_embedder(settings.embedding_provider, settings.embedding_dimension)


def _build_llm(settings: Settings) -> LLM:
    """Provider ke hisaab se LLM banata hai. Anthropic ke liye key lazmi hai, warna startup par hi error."""
    if settings.llm_provider == "anthropic":
        if not settings.anthropic_api_key:
            raise RuntimeError("LLM_PROVIDER=anthropic but ANTHROPIC_API_KEY is empty")
        from core.llm.providers.anthropic_llm import AnthropicLLM

        return AnthropicLLM(api_key=settings.anthropic_api_key, model=settings.llm_model)
    if settings.llm_provider in {"fake", "extractive"}:
        from core.llm.extractive import ExtractiveLLM

        return ExtractiveLLM()
    raise RuntimeError(f"Unknown LLM_PROVIDER: {settings.llm_provider}")