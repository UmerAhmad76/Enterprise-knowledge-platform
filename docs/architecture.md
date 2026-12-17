# Architecture and trust boundaries

## Identity and retrieval

The token establishes user and tenant, then the database resolves active user/tenant and current groups. Both BM25 and kNN requests include the tenant and user-or-group ACL clause. RRF merges candidate rankings. Before the live API exposes candidates or generates an answer, it loads current SQL chunks and verifies document status, tenant and grants. SQL content replaces the indexed text to protect against stale or corrupted hits.

This is defense in depth, not a substitute for securing the OpenSearch and database network. The offline adapter ranks only SQL-authorized chunks; its keyword score is not BM25. The default extractive engine quotes relevant passages and abstains if none overlap. Anthropic outputs are probabilistic: citation number validation is not proof of factual faithfulness.

## Ingestion and indexing

A local connector enumerates .txt and .md files and skips hidden files/symlinks. SHA-256 detects content updates. SQL records current document versions, ACL-only changes, chunks and retirement; unreadable previously indexed files are retired to avoid retaining stale grants. Both worker and CLI reconcile every known document in a source after sync, including deleted documents and unchanged documents from interrupted runs. This intentionally trades index work for recovery simplicity. OpenSearch refresh happens after reconciliation.

SQL is authoritative, but search availability can temporarily lag, and concurrent source syncs/model migration need operational coordination. The active alias must match the configured model. A new model requires a full rebuild before switching; do not switch a shared alias after indexing only one source.

## Development and deployment

The local demo uses SQLite; the full development architecture uses PostgreSQL, Redis, OpenSearch and Celery. Docker Compose uses localhost bindings plus health gates, and applies migrations before worker startup. This is not a production security deployment. OIDC, rate limiting, distributed locking, monitoring, storage snapshots and a managed production infrastructure are outside the current verified scope.
