"""Permission-aware search and citation inspection."""
import uuid

from core.acl.principals import Principals
from core.retrieval.authorization import authorize_chunks
from core.retrieval.pipeline import retrieve
from core.retrieval.types import RetrievedChunk
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_db
from app.dependencies import get_principals
from app.schemas.chat import ChatRequest
from app.services import ChatServices, get_chat_services

router = APIRouter(tags=["search"])


class SearchResult(BaseModel):
    chunk_id: str
    document_id: str
    title: str
    text: str
    score: float


@router.post("/search", response_model=list[SearchResult])
def search(
    body: ChatRequest,
    principals: Principals = Depends(get_principals),
    services: ChatServices = Depends(get_chat_services),
    db: Session = Depends(get_db),
):
    try:
        chunks = retrieve(body.question, principals, services.embedder, services.search,
                          top_k=body.top_k, reranker=services.reranker)
        return authorize_chunks(db, principals, chunks)
    except Exception as exc:
        raise HTTPException(503, "Search is temporarily unavailable") from exc


@router.get("/chunks/{chunk_id}", response_model=SearchResult)
def get_chunk(
    chunk_id: uuid.UUID,
    principals: Principals = Depends(get_principals),
    db: Session = Depends(get_db),
):
    chunks = authorize_chunks(db, principals, [RetrievedChunk(str(chunk_id), "", 0)])
    if not chunks:
        raise HTTPException(404, "chunk not found")
    return chunks[0]
