# API reference

Base URL: http://localhost:8000. Interactive OpenAPI: /docs.

| Method | Path | Authentication | Purpose |
|---|---|---|---|
| GET | /health | None | Liveness |
| GET | /health/db | None | Database readiness |
| POST | /auth/dev-token | Dev only | Obtain a one-hour Bearer token |
| GET | /me | Bearer | Current active user, tenant and groups |
| POST | /chat | Bearer | Ask a question and receive a cited answer and audit query ID |
| POST | /search | Bearer | Retrieve authorized chunk passages directly |
| GET | /chunks/{chunk_id} | Bearer | Inspect a current authorized chunk; 404 if unavailable |
| POST | /feedback | Bearer | Record or update feedback for one's own chat |

Dev login JSON: `{"tenant_slug":"acme","email":"alice@acme.test"}`. Use the returned access_token as `Authorization: Bearer TOKEN`.

Chat and search accept `{"question":"How many days of annual leave?", "top_k":8}`. Questions must be 1–1000 non-blank characters; top_k is 1–20. Chat returns answer, query_id, citations, invalid_citation_numbers, prompt_version and model_name. Search returns chunk IDs, document IDs, title, text and rank score.

Feedback accepts `{"query_id":"UUID", "rating":-1, "comment":"Optional explanation"}`; rating is -1 or 1. Omitted comment preserves the previous value; null clears it.

401: absent/invalid token; 403: inactive identity; 404: missing or inaccessible object; 422: invalid input; 503: retrieval or model temporarily unavailable. No caller-supplied tenant override exists for protected routes. Inspecting a citation rechecks its current ACL, even after the response was issued.
