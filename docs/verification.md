# Verification report — December 17, 2026

## Executed checks

| Check | Result |
|---|---|
| Core pytest suite | 95 passed; 3 skipped (requires live OpenSearch) |
| API pytest suite | 33 passed |
| Worker pytest suite | 1 passed (mocked broker/index wiring) |
| Total executed pytest cases | 129 passed, 0 failures |
| API lint (Ruff) | Pass |
| Frontend npm ci + Vite production build | Pass |
| Python wheels: core, API and worker | Built successfully |
| SQLite Alembic upgrade, metadata check, downgrade, re-upgrade | Pass |
| Seed demo twice | Pass; second run unchanged, no duplicate users/sources |
| Actual Uvicorn HTTP smoke on SQLite + local search | Pass |
| Local retrieval evaluation | Pass: Recall@5 1.0, MRR 1.0, nDCG 1.0, 0 forbidden titles (10 cases) |
| Compose and CI YAML parsed | Pass (syntax only) |

Live HTTP smoke included unauthenticated denial, real token issuance, two independent group identities, chat, citation inspection, denying another group's citation, search ACLs, and owner-only feedback. No route dependencies were mocked in that smoke. Regression tests additionally covered stale search hits, retired/unreadable documents, inactive tenants, unsigned/expired/missing expiry tokens, and source index reconciliation. The local evaluation JSON is saved in local-evaluation-baseline.json.

## Not verified in this environment

- Docker executable unavailable: three OpenSearch round-trip cases skipped; real PostgreSQL, Redis, Celery broker/task runs and Docker images could not be tested here. A CI integration job is included, but has not been run on GitHub.
- Browser: the installed Chromium launcher lacked the browser binary, and Playwright's browser download was denied. The browser smoke script and CI step are included, but the UI was not visually/end-to-end verified here. The frontend did compile successfully.
- BGE weights/actual model inference and Anthropic API calls were not verified. The embedding factory validation was tested.
- Dependency deprecation warnings from pytest/AnyIO and Starlette's test client were observed; no functional failures in the executed suites.
- Local evaluation uses the SQL development adapter and only seven quality + three ACL cases. It is not evidence that real OpenSearch or hosted model quality is equivalent, nor a security certification.

## Deliberate implementation decisions

Keep the existing React/FastAPI/Celery/OpenSearch architecture. Add an explicitly dev-only SQLite/local-search profile so the project can be demonstrated without credentials or Docker; use actual source excerpts instead of a constant "Fake answer [1]". Keep the placeholder-free repository focused on functional code, and document incomplete integrations in the roadmap. Reconcile entire source indexes on sync to recover from prior partial failures, and verify SQL authorization at response time rather than trusting stale indexed ACLs. Provide a search endpoint and click-to-inspect citations, using the same current authoritative permissions.

Production deployment still needs OIDC/SSO, audited admin/RBAC, rate limiting, secure infrastructure, scheduling, external connectors, raw-document storage, load/monitoring and a broader evaluation program. No claim of perfection or production readiness is made.
