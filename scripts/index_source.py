"""Sync and reconcile one source, using the same code as the worker."""
import os
import sys
import uuid

from dotenv import load_dotenv
from sqlalchemy import select

from core.db.models import Tenant
from core.db.session import make_engine, make_session_factory
from core.embeddings.factory import embedder_from_env
from core.search_index.client import make_opensearch_client
from core.search_index.sync import sync_and_index


def main(tenant_slug: str, source_id: str) -> None:
    load_dotenv()
    embedder = embedder_from_env()
    client = make_opensearch_client(os.environ["OPENSEARCH_URL"])
    factory = make_session_factory(make_engine(os.environ["DATABASE_URL"]))
    try:
        with factory() as db:
            tenant = db.execute(select(Tenant).where(Tenant.slug == tenant_slug)).scalar_one()
            report, indexed, index = sync_and_index(db, client, embedder, tenant.id, uuid.UUID(source_id))
        print(f"index={index} chunks indexed={indexed} sync={report}")
        if report.failed:
            raise SystemExit(1)
    finally:
        client.close()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: python scripts/index_source.py <tenant_slug> <source_id>")
    main(*sys.argv[1:])
