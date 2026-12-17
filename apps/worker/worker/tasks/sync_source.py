"""Celery task: ek source ka sync chalata hai. Logic core mein hai, ye file sirf wiring karti hai."""
import os
import uuid

from celery.utils.log import get_task_logger
from sqlalchemy.exc import OperationalError

from core.db.session import make_engine, make_session_factory
from core.embeddings.factory import embedder_from_env
from core.search_index.client import make_opensearch_client
from core.search_index.sync import sync_and_index
from worker.celery_app import celery_app

log = get_task_logger(__name__)
_session_factory = None


def _get_session_factory():
    """Engine ek hi baar banta hai, pehli zaroorat par (lazy)."""
    global _session_factory
    if _session_factory is None:
        _session_factory = make_session_factory(make_engine(os.environ["DATABASE_URL"]))
    return _session_factory


@celery_app.task(
    name="ingestion.sync_source",
    autoretry_for=(OperationalError,),  # DB ka temporary issue: retry karo
    retry_backoff=True,
    retry_jitter=True,
    max_retries=5,
)
def sync_source_task(tenant_id: str, source_id: str) -> dict:
    """IDs string mein aate hen kyunke Celery JSON serialise karta hai. Result dict Redis mein jata hai."""
    with _get_session_factory()() as session:
        client = make_opensearch_client(os.environ.get("OPENSEARCH_URL", "http://localhost:9200"))
        try:
            report, indexed, _ = sync_and_index(session, client, embedder_from_env(),
                                                uuid.UUID(tenant_id), uuid.UUID(source_id))
        finally:
            client.close()
    log.info(
        "sync done source=%s new=%d changed=%d deleted=%d failed=%d",
        source_id, report.new, report.changed, report.deleted, len(report.failed),
    )
    return {
        "new": report.new,
        "changed": report.changed,
        "unchanged": report.unchanged,
        "deleted": report.deleted,
        "failed": report.failed,
        "acl_updated": report.acl_updated,
        "indexed": indexed,
    }