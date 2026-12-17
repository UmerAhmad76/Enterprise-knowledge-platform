"""Small-corpus development adapter; SQL ACL filtering precedes ranking.

This is not an OpenSearch/BM25 implementation. It enables a working,
credential-free demo and smoke tests with SQLite and deterministic vectors.
"""
import uuid

from sqlalchemy import and_, or_, select

from core.db.models import Chunk, Document, DocumentACL
from core.embeddings.base import Embedder
from core.llm.extractive import terms
from core.retrieval.pipeline import SearchFn


def make_local_search(session_factory, embedder: Embedder) -> SearchFn:
    def search(body: dict) -> list[dict]:
        query = body["query"]
        dense = "knn" in query
        if dense:
            clause = query["knn"]["embedding"]
            acl = clause["filter"]["bool"]
            vector = clause["vector"]
        else:
            acl = query["bool"]["filter"][0]["bool"]
            words = terms(query["bool"]["must"][0]["multi_match"]["query"])
        tenant = uuid.UUID(acl["filter"][0]["term"]["tenant_id"])
        grants = []
        for item in acl["should"]:
            if "term" in item and "allowed_users" in item["term"]:
                grants.append(and_(DocumentACL.principal_type == "user",
                                   DocumentACL.principal_id == uuid.UUID(item["term"]["allowed_users"])))
            elif "terms" in item and "allowed_groups" in item["terms"]:
                groups = [uuid.UUID(g) for g in item["terms"]["allowed_groups"]]
                grants.append(and_(DocumentACL.principal_type == "group", DocumentACL.principal_id.in_(groups)))
            else:
                raise ValueError("Unsupported ACL clause")
        if not grants:
            return []
        with session_factory() as session:
            rows = session.execute(select(Chunk, Document).join(Document, Document.id == Chunk.document_id)
                .join(DocumentACL, DocumentACL.document_id == Document.id)
                .where(Chunk.tenant_id == tenant, Document.tenant_id == tenant, Document.status == "active",
                       DocumentACL.tenant_id == tenant, or_(*grants))).unique().all()
            hits = []
            for chunk, doc in rows:
                if dense:
                    embedding = embedder.embed_query(chunk.content)
                    score = sum(x * y for x, y in zip(vector, embedding, strict=True))
                else:
                    score = 2 * len(words & terms(doc.title)) + len(words & terms(chunk.content))
                if score > 0:
                    hits.append((score, {"_source": {"chunk_id": str(chunk.id), "document_id": str(doc.id),
                                                       "title": doc.title, "content": chunk.content}}))
            hits.sort(key=lambda hit: (-hit[0], hit[1]["_source"]["chunk_id"]))
            return [hit for _, hit in hits[:body["size"]]]
    return search
