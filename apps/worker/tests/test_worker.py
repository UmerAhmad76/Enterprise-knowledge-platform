import uuid
from types import SimpleNamespace

from worker.tasks import sync_source


def test_worker_invokes_sync_and_indexes(monkeypatch):
    ids = uuid.uuid4(), uuid.uuid4()
    session = object()

    class Context:
        def __enter__(self):
            return session

        def __exit__(self, *args):
            pass

    class Client:
        closed = False

        def close(self):
            self.closed = True

    client = Client()
    calls = []
    def sync(db, os_client, embedder, tenant, source):
        calls.append((db, os_client, tenant, source))
        return SimpleNamespace(new=1, changed=0, unchanged=0, deleted=0,
                               failed=[], acl_updated=0), 4, "index"

    monkeypatch.setattr(sync_source, "_get_session_factory", lambda: Context)
    monkeypatch.setattr(sync_source, "make_opensearch_client", lambda url: client)
    monkeypatch.setattr(sync_source, "sync_and_index", sync)
    result = sync_source.sync_source_task.run(*(str(i) for i in ids))
    assert calls == [(session, client, *ids)]
    assert result["indexed"] == 4 and client.closed
