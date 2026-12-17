from sqlalchemy import select

from app.auth import create_access_token
from core.db.models import Chunk, Group, Source
from core.ingestion.service import run_source_sync


def test_citation_inspection_rechecks_acl(client, world, tmp_path):
    with world["SessionLocal"]() as db:
        group = db.execute(select(Group).filter_by(tenant_id=world["acme"], name="eng")).scalar_one()
        source = Source(tenant_id=world["acme"], name="source", kind="local_fs",
                        config={"root": str(tmp_path), "allowed_group_ids": [str(group.id)]})
        db.add(source)
        db.commit()
        path = tmp_path / "policy.md"
        path.write_text("# Policy\nAnnual leave: twenty days.")
        run_source_sync(db, world["acme"], source.id)
        chunk_id = db.execute(select(Chunk.id)).scalar_one()

    def auth(user, tenant):
        return {"Authorization": f"Bearer {create_access_token(world[user], world[tenant])}"}

    url = f"/chunks/{chunk_id}"
    assert client.get(url).status_code == 401
    response = client.get(url, headers=auth("alice", "acme"))
    assert response.status_code == 200
    assert "twenty days" in response.json()["text"]
    assert client.get(url, headers=auth("bob", "acme")).status_code == 404
    assert client.get(url, headers=auth("eve", "globex")).status_code == 404
