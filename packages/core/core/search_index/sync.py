"""Shared worker/CLI sync: reconcile the complete source after each DB sync.

Reconciliation also repairs an interrupted indexing run, even when no source files
changed. SQL is authoritative for access and current chunk content.
"""
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from core.db.models import Document, EmbeddingVersion
from core.embeddings.base import Embedder
from core.ingestion.service import run_source_sync
from core.search_index.index_manager import ACTIVE_ALIAS, build_index_name, create_versioned_index, switch_active_alias
from core.search_index.indexer import index_document


def sync_and_index(session: Session, client, embedder: Embedder, tenant_id: uuid.UUID, source_id: uuid.UUID):
    index = build_index_name(embedder.model_name, embedder.model_version)
    # Do not silently switch a shared live alias to a partially populated index.
    if client.indices.exists_alias(name=ACTIVE_ALIAS):
        if set(client.indices.get_alias(name=ACTIVE_ALIAS)) != {index}:
            raise RuntimeError("Embedding index differs from active alias; migrate all sources first")
    create_versioned_index(client, index, embedder.dimension)
    version = session.execute(select(EmbeddingVersion).filter_by(
        model_name=embedder.model_name, model_version=embedder.model_version
    )).scalar_one_or_none()
    if version is not None and version.dimension != embedder.dimension:
        raise ValueError("Embedding dimension differs from existing index; use a new model version")
    if version is None:
        session.add(EmbeddingVersion(model_name=embedder.model_name, model_version=embedder.model_version,
                                    dimension=embedder.dimension, index_name=index, status="active"))
    report = run_source_sync(session, tenant_id, source_id)
    ids = session.execute(select(Document.id).where(
        Document.tenant_id == tenant_id, Document.source_id == source_id
    )).scalars().all()
    indexed = sum(index_document(session, client, embedder, index, tenant_id, doc_id) for doc_id in ids)
    client.indices.refresh(index=index)
    if not client.indices.exists_alias(name=ACTIVE_ALIAS):
        switch_active_alias(client, index)
    return report, indexed, index
