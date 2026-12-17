# Development troubleshooting

- 401/404 at sign-in: seed the Acme tenant, verify ENVIRONMENT=dev, workspace and email. Never expose dev login publicly.
- API unreachable: check /health and /health/db, and the frontend VITE_API_URL. Use http://localhost:5173 (matching CORS).
- OpenSearch not ready: check container logs and health. On Linux increase vm.max_map_count as required by OpenSearch.
- No documents: seed sources; inspect sync output, ACLs and the active index. Re-run the index helper to reconcile.
- Model dimension/alias mismatch: do not reuse an incompatible index; use a fresh dev stack or plan full reindex.
- Source deleted or changed: run sync again. If search still contains an old hit, API authorization should deny stale content; inspect reconciliation logs.
- Remove local demo DB only if you intend to discard all demo data; rerun migrations and seed to reset.
