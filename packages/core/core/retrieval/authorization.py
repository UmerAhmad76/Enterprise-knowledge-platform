"""Database-backed defense in depth against stale or corrupt search documents."""
import uuid

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from core.acl.principals import Principals
from core.db.models import Chunk, Document, DocumentACL
from core.retrieval.types import RetrievedChunk


def authorize_chunks(session: Session, principals: Principals, chunks: list[RetrievedChunk]) -> list[RetrievedChunk]:
    ids = []
    for chunk in chunks:
        try:
            ids.append(uuid.UUID(chunk.chunk_id))
        except (ValueError, TypeError):
            continue
    if not ids:
        return []
    allowed = or_(
        and_(DocumentACL.principal_type == "user", DocumentACL.principal_id == principals.user_id),
        and_(DocumentACL.principal_type == "group", DocumentACL.principal_id.in_(principals.group_ids)),
    )
    rows = session.execute(
        select(Chunk, Document)
        .join(Document, Document.id == Chunk.document_id)
        .join(DocumentACL, DocumentACL.document_id == Document.id)
        .where(Chunk.id.in_(ids), Chunk.tenant_id == principals.tenant_id,
               Document.tenant_id == principals.tenant_id, Document.status == "active",
               DocumentACL.tenant_id == principals.tenant_id, allowed)
    ).all()
    current = {str(chunk.id): (chunk, doc) for chunk, doc in rows}
    # Use DB text/title, never stale indexed content, and never expose unverified IDs.
    return [
        RetrievedChunk(chunk_id=hit.chunk_id, document_id=str(current[hit.chunk_id][1].id),
                       score=hit.score, title=current[hit.chunk_id][1].title,
                       text=current[hit.chunk_id][0].content)
        for hit in chunks if hit.chunk_id in current
    ]
