# Enterprise Knowledge Platform (EKP)

A permission-aware enterprise RAG portfolio project by **Umer Ahmad**. Employees search company documents and ask questions; tenant and document ACLs restrict retrieval, and answers include inspectable citations.

![Chat with citations (original preview)](docs/screenshots/chat.png)

## What works

- FastAPI authentication, identity, chat, search, citation inspection and owner-only feedback.
- PostgreSQL schema and Alembic migrations; SQLite for the offline developer demo.
- Tenant-scoped local-folder ingestion, content hashing, ACL-only updates and deletion handling.
- OpenSearch BM25 + filtered kNN and reciprocal rank fusion; DB reauthorization of candidate chunks before sending content to the model.
- Celery source synchronization and index reconciliation, including recovery after an interrupted indexing run.
- Credential-free **extractive** answers (quotes from actual source passages), optional Anthropic completion, and optional BGE embeddings.
- React frontend with login, chat, clickable citations, feedback and logout.
- Golden dataset evaluation with Recall@k, MRR, nDCG and forbidden-title checks.

**Scope:** development/portfolio-ready core, not a production-certified service. The default login is deliberately development-only. Consult [verification and limitations](docs/verification.md) before deployment.

## Quick start — working local demo (no Docker or LLM key)

Install Python 3.11+ and Node.js 20+. From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .\.venv\Scripts\Activate.ps1
python -m pip install -e './packages/core[dev]' -e './apps/api[dev]' -e './apps/worker[dev]'
```

**PowerShell**:

```powershell
$env:DATABASE_URL = "sqlite:///" + (Join-Path (Get-Location) "ekp-demo.sqlite3").Replace("\","/")
$env:SEARCH_PROVIDER = "local"
$env:ENVIRONMENT = "dev"
$env:LLM_PROVIDER = "extractive"
cd packages/core
python -m alembic -c core/alembic.ini upgrade head
cd ../..
python scripts/seed_demo.py
python eval/runners/run_retrieval_eval.py --local
cd apps/api
python -m uvicorn app.main:app --port 8000
```

**Linux/macOS**:

```bash
export DATABASE_URL="sqlite:///$(pwd)/ekp-demo.sqlite3"
export SEARCH_PROVIDER=local ENVIRONMENT=dev LLM_PROVIDER=extractive
(cd packages/core && python -m alembic -c core/alembic.ini upgrade head)
python scripts/seed_demo.py
python eval/runners/run_retrieval_eval.py --local
(cd apps/api && python -m uvicorn app.main:app --port 8000)
```

In a separate terminal, from the root:

```bash
cd apps/web
npm ci
npm run dev
```

Open http://localhost:5173. Select workspace `acme`.

| User | Allowed documents | Example |
|---|---|---|
| alice@acme.test | Engineering (leave, onboarding) | How many days of annual leave do employees get? |
| bob@acme.test | HR (salary reviews) | When are salary reviews held? |

No passwords: this is a **local development login only**. Click a citation to inspect its authorized passage. Use thumbs up/down to submit feedback. Sign out to switch users. The local search adapter is a small-corpus SQL/keyword/vector implementation, **not** OpenSearch BM25.

## Full infrastructure — Docker Compose (development)

From the repository root, copy `.env.example` to `.env` (PowerShell: `Copy-Item .env.example .env`; Bash: `cp .env.example .env`). Defaults use OpenSearch and deterministic embeddings; no LLM API key required. Keep these unsecured development services bound to localhost.

```bash
docker compose -f deploy/docker/docker-compose.yml up -d --build --wait
docker compose -f deploy/docker/docker-compose.yml exec api python /app/scripts/seed_demo.py
```

The API container applies migrations at start. Seed paths are identical inside the API and worker images. Open http://localhost:5173; the API docs are at http://localhost:8000/docs.

For host-run scripts rather than containers, start only `postgres redis opensearch`, set up the Python environment above, run migrations and seed from the host. Do not mix host-only source paths with a container worker. Custom sources require a folder mounted at the same path in the API/worker containers.

```bash
python scripts/add_local_source.py acme /absolute/path/to/docs --group eng
python scripts/index_source.py acme SOURCE_ID
python eval/runners/run_retrieval_eval.py
```

To queue the equivalent sync on the running worker, use tenant and source IDs from the seed/registration output or database:

```bash
celery -A worker.celery_app call ingestion.sync_source --args='["TENANT_UUID","SOURCE_UUID"]'
```

## Optional AI providers

- **Extractive** (default): deterministic source excerpt; no external model. Legacy `LLM_PROVIDER=fake` also selects this provider at runtime; `FakeLLM` remains a test double.
- **Anthropic**: install `./packages/core[anthropic]`, set `LLM_PROVIDER=anthropic`, `ANTHROPIC_API_KEY`, and a model ID available to your account. Requires network and credentials; do not send sensitive documents without appropriate policy.
- **BGE**: install `./packages/core[semantic]`, set `EMBEDDING_PROVIDER=bge` and `EMBEDDING_DIMENSION=384`. Downloads the BAAI BGE small English model. Run against a fresh database/index for the demo, or perform a full migration of all sources before switching the active index. The API, worker, CLI and eval share model configuration. BGE is not included in default Docker images; install the semantic extra in both images if using it there.

## Architecture

```text
React ── Bearer JWT ──► FastAPI ──► PostgreSQL (identity, ACL, content, audit)
                            │
                            ├──► OpenSearch (BM25 + kNN, prefiltered)
                            │    └──► RRF ──► SQL reauthorization ──► answer
                            │
Local folders ──► ingestion ──► SQL ──► index reconciliation
                      ▲
                 Celery / Redis
```

See [architecture](docs/architecture.md) and [API reference](docs/api.md).

## Tests and evaluation

```bash
(cd packages/core && python -m pytest -q)
(cd apps/api && python -m pytest -q)
(cd apps/worker && python -m pytest -q)
python -m ruff check apps/api/app
(cd apps/web && npm ci && npm run build)
```

On Windows run the directory commands individually (or use Git Bash). With the local demo running: `python tests/integration/http_smoke.py`. For the browser smoke install Playwright (`pip install playwright` and `python -m playwright install chromium`), start both development servers and run `python tests/browser/smoke.py`.

For OpenSearch round-trip tests, set `OPENSEARCH_URL` and run the core suite against a development instance. CI has separate real-infrastructure and local jobs. The retrieval gate writes a JSON report to `eval/reports/retrieval.json`, returns nonzero on failure, and labels the backend. The dataset has 7 quality and 3 ACL cases; these results do not represent enterprise-scale accuracy or security guarantees.

## Remaining production work

- Replace dev-token authentication with company OIDC/SSO, implement audited administration and RBAC for source management.
- Implement external connectors (Confluence/Jira/Drive), PDF parsing, scheduled sync, object storage and operational monitoring.
- Add distributed rate limiting, secured TLS-enabled services, production secrets, backup/restore, load testing, deployment manifests and a much larger evaluation corpus.
- Confirm real OpenSearch/PostgreSQL/Celery end-to-end and actual model outputs in a Docker-capable environment; verify BGE weights / Anthropic credentials.

See [verification](docs/verification.md) for the exact checks and remaining constraints. MIT license.
