"""Idempotently seed demo tenant and fixture sources. Run after migrations."""
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import select

from core.db.models import Group, Source, Tenant
from core.db.session import make_engine, make_session_factory
from core.embeddings.factory import embedder_from_env
from core.ingestion.service import run_source_sync
from core.search_index.client import make_opensearch_client
from core.search_index.sync import sync_and_index
from seed_dev import main as seed_users

ROOT = Path(__file__).resolve().parents[1]


def main():
    load_dotenv(ROOT / ".env")
    if os.getenv("ENVIRONMENT", "dev") != "dev":
        raise SystemExit("Demo seeding is development-only")
    seed_users()
    factory = make_session_factory(make_engine(os.environ["DATABASE_URL"]))
    local = os.getenv("SEARCH_PROVIDER") == "local"
    client = None if local else make_opensearch_client(os.environ["OPENSEARCH_URL"])
    try:
        with factory() as db:
            tenant = db.execute(select(Tenant).filter_by(slug="acme")).scalar_one()
            for directory, group_name in (("eng", "eng"), ("hr", "hr-managers")):
                group = db.execute(select(Group).filter_by(tenant_id=tenant.id, name=group_name)).scalar_one()
                name = f"demo:{directory}"
                source = db.execute(select(Source).filter_by(tenant_id=tenant.id, name=name)).scalar_one_or_none()
                config = {"root": str(ROOT / "packages/core/core/eval/fixtures" / directory),
                          "allowed_group_ids": [str(group.id)]}
                if source is None:
                    source = Source(tenant_id=tenant.id, kind="local_fs", name=name, config=config)
                    db.add(source)
                else:
                    source.config = config
                db.commit()
                if local:
                    report = run_source_sync(db, tenant.id, source.id)
                else:
                    report, _, _ = sync_and_index(db, client, embedder_from_env(),
                                                   tenant.id, source.id)
                if report.failed:
                    raise RuntimeError(f"Failed documents: {report.failed}")
                print(f"{name}: {report}")
    finally:
        if client is not None:
            client.close()


if __name__ == "__main__":
    main()
