import uuid

from sqlalchemy import delete, select

from core.acl.principals import Principals
from core.db.models import Chunk, DocumentACL, Group, Source, Tenant, User
from core.ingestion.service import run_source_sync
from core.retrieval.authorization import authorize_chunks
from core.retrieval.types import RetrievedChunk


def test_revoked_and_deleted_chunks_fail_closed(db_session, tmp_path):
    tenant = Tenant(slug="test", name="Test")
    db_session.add(tenant)
    db_session.flush()
    user = User(tenant_id=tenant.id, email="user@test", display_name="User")
    group = Group(tenant_id=tenant.id, name="eng")
    db_session.add_all([user, group])
    db_session.flush()
    source = Source(tenant_id=tenant.id, name="docs", kind="local_fs",
                    config={"root": str(tmp_path), "allowed_group_ids": [str(group.id)]})
    db_session.add(source)
    db_session.commit()
    path = tmp_path / "policy.md"
    path.write_text("# Policy\nAnnual leave is 20 days.")
    run_source_sync(db_session, tenant.id, source.id)
    chunk = db_session.execute(select(Chunk)).scalar_one()
    principal = Principals(user.id, tenant.id, frozenset({group.id}))
    hit = RetrievedChunk(str(chunk.id), "forged", 1.0, "forged", "stale or forged content")
    authorized = authorize_chunks(db_session, principal, [hit])
    assert len(authorized) == 1
    assert authorized[0].document_id == str(chunk.document_id)
    assert "20 days" in authorized[0].text
    assert authorize_chunks(db_session, Principals(user.id, uuid.uuid4(), principal.group_ids), [hit]) == []
    assert authorize_chunks(db_session, Principals(user.id, tenant.id), [hit]) == []
    db_session.execute(delete(DocumentACL))
    db_session.commit()
    assert authorize_chunks(db_session, principal, [hit]) == []
    run_source_sync(db_session, tenant.id, source.id)
    assert authorize_chunks(db_session, principal, [hit])
    path.write_bytes(b"\xff\xfe")
    report = run_source_sync(db_session, tenant.id, source.id)
    assert report.failed == ["policy.md"]
    assert authorize_chunks(db_session, principal, [hit]) == []
