from sqlalchemy import select

from core.db.models import Document, Source, Tenant
from core.embeddings.fake import FakeEmbedder
from core.search_index.sync import sync_and_index


class Client:
    def __init__(self):
        self.indices = self
        self.alias = {}
        self.docs = {}
        self.created = False

    def exists(self, index):
        return self.created

    def create(self, index, body):
        self.created = True

    def exists_alias(self, name):
        return bool(self.alias)

    def get_alias(self, name):
        return self.alias

    def update_aliases(self, body):
        self.alias = {body["actions"][-1]["add"]["index"]: {}}

    def refresh(self, index):
        pass

    def index(self, index, id, body, refresh):
        self.docs[id] = body

    def delete_by_query(self, index, body, **kwargs):
        terms = {k: v for clause in body["query"]["bool"]["filter"] for k, v in clause["term"].items()}
        self.docs = {i: d for i, d in self.docs.items() if not all(d[k] == v for k, v in terms.items())}


def test_full_reconciliation_repairs_missing_index_and_deletes(db_session, tmp_path):
    tenant = Tenant(slug="sync", name="Sync")
    db_session.add(tenant)
    db_session.flush()
    source = Source(tenant_id=tenant.id, name="docs", kind="local_fs", config={"root": str(tmp_path)})
    db_session.add(source)
    db_session.commit()
    path = tmp_path / "doc.txt"
    path.write_text("A document")
    client = Client()
    args = (db_session, client, FakeEmbedder(), tenant.id, source.id)
    report, indexed, _ = sync_and_index(*args)
    assert report.new == indexed == 1
    client.docs.clear()
    report, indexed, _ = sync_and_index(*args)
    assert report.unchanged == indexed == 1
    assert len(client.docs) == 1
    path.unlink()
    report, indexed, _ = sync_and_index(*args)
    assert report.deleted == 1 and indexed == 0 and not client.docs
    assert db_session.execute(select(Document)).scalar_one().status == "deleted"
