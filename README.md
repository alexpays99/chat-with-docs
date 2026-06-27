# Chat With Your Docs

A retrieval-augmented (RAG) application for a healthcare context: upload documents, then chat
with them and get answers **grounded in those documents, with inline citations** — and an honest
"I don't know" when the answer isn't in the corpus.

<!-- TODO(Alex): one-paragraph personal intro / framing in your own words -->

---

## 1. Quick setup

**Prerequisites:** Docker + Docker Compose.

```bash
git clone <repo-url> && cd chat-with-docs
cp .env.example .env          # then set OPENAI_API_KEY and ANTHROPIC_API_KEY in .env
docker compose up --build     # web :3000 · api :8000 · postgres :5432
```

- **Web app:** http://localhost:3000
- **API:** http://localhost:8000 (OpenAPI docs at `/docs`)
- **Health:** `curl localhost:8000/health` → `{"status":"healthy","database":"ok","pgvector":"ok"}`
- **Teardown:** `docker compose down -v` (also wipes the database volume)

The API container applies database migrations on startup, then serves.

### Required environment variables

Only the two provider keys are required; everything else has a default (see `.env.example`).

| Variable            | Purpose                                                                        |
| ------------------- | ------------------------------------------------------------------------------ |
| `OPENAI_API_KEY`    | Embeddings (`text-embedding-3-small`) — needed for ingestion and vector search |
| `ANTHROPIC_API_KEY` | Generation (`claude-sonnet-4-6`) — needed for chat answers                     |

### Seeding documents

- **Via the UI:** open the web app and drag-drop PDF / TXT / Markdown files.
- **Via the script** (requires [uv](https://docs.astral.sh/uv/) locally): with the stack up,
  ```bash
  cd backend
  SEED_DIR="$(pwd)/evals/corpus" API_URL=http://localhost:8000 uv run python scripts/seed.py
  ```

### Local dev / checks (optional)

```bash
# backend (from backend/)
uv sync && uv run ruff check . && uv run mypy app && uv run pytest

# frontend (from frontend/)
npm ci && npm run lint && npm run typecheck && npm run build
```

---

## 2. Architecture overview

```mermaid
flowchart LR
  subgraph browser["Browser — Next.js 15"]
    UI["Upload UI · Streaming chat<br/>clickable citations"]
  end

  subgraph api["API — FastAPI (async)"]
    ING["Ingestion<br/>load · chunk · embed"]
    RET["Retrieval<br/>vector + FTS + RRF"]
    GEN["Generation<br/>prompt · stream · citation check"]
  end

  DB[("Postgres 16 + pgvector<br/>HNSW (vectors) · GIN (FTS)")]
  OAI["OpenAI<br/>text-embedding-3-small"]
  ANT["Anthropic<br/>claude-sonnet-4-6"]

  UI -->|"POST /documents"| ING
  UI -->|"POST /chat/stream (SSE)"| RET
  ING --> OAI
  ING -->|"chunks + embeddings"| DB
  RET --> OAI
  RET -->|"cosine + full-text"| DB
  RET --> GEN
  GEN --> ANT
  GEN -->|"tokens + sources + citations"| UI
```

**Components**

- **Frontend** (`frontend/`) — Next.js 15 (App Router), TypeScript (strict), Tailwind v4,
  shadcn-style primitives. Two-pane app: documents sidebar (upload + list) and streaming chat
  with clickable inline `[n]` citations that reveal the source chunk. Typed API client + SSE parser;
  data/state in hooks, separate from presentation.
- **Backend** (`backend/app/`) — FastAPI, fully async (Python 3.12, packaged with uv):
  - `core/` — typed settings (`pydantic-settings`), constants, structlog JSON logging, exception
    hierarchy + handlers, request-tracing middleware, per-query cost computation.
  - `db/` — SQLAlchemy 2.0 async (`asyncpg`), Alembic migrations (own the pgvector HNSW + FTS GIN DDL).
  - `ingestion/` — PDF/TXT/Markdown loaders, structure-aware token chunking (tiktoken), batched
    OpenAI embeddings.
  - `retrieval/` — pgvector cosine search + Postgres full-text search, fused with Reciprocal Rank
    Fusion, then a token-budget context assembler that attaches citation metadata.
  - `generation/` — versioned prompt templates, streaming Anthropic client, post-generation citation
    validation.
  - `api/` — routes: `GET /health`, `POST/GET /documents`, `POST /search`, `POST /chat/stream` (SSE).
- **Data store** — Postgres 16 with pgvector: a single store for documents, chunks, embeddings
  (HNSW index, cosine), and a generated `tsvector` column (GIN index) for keyword search.
- **Evals** (`backend/evals/`) — golden-set harness scoring grounding, retrieval hit-rate, answer
  relevance, citation validity, and latency.
- **CI** (`.github/workflows/ci.yml`) — GitHub Actions: backend (ruff · mypy · pytest over a pgvector
  service with migrations) and frontend (lint · typecheck · build).

A fuller diagram lives in [`docs/architecture.md`](docs/architecture.md).

---

## 3. Productionizing / scaling / hyperscaler deployment

Factual checklist of what this take-home does **not** include and would need for production
(AWS / GCP / Azure / Cloudflare):

- **Managed data store** — managed Postgres + pgvector (e.g. RDS / Cloud SQL / Neon) or a dedicated
  managed vector DB at larger scale; connection pooling (PgBouncer); read replicas.
- **Secrets** — a secrets manager with rotation (AWS Secrets Manager / GCP Secret Manager) instead of `.env`.
- **Compute & scaling** — horizontal autoscaling for the API; a managed runtime/CDN for the frontend.
- **CI/CD** — a deploy stage beyond the current test-only CI; Infrastructure as Code (Terraform).
- **Observability** — metrics + trace export (OpenTelemetry), dashboards, and alerting/on-call.
- **Reliability** — database backups + point-in-time recovery; health-gated rollouts.
- **Security & compliance** — authN/authZ + multi-tenancy with per-tenant data isolation; rate
  limiting + quotas; TLS termination + security headers; audit-log retention (healthcare).
- **Ingestion at scale** — async/queued ingestion workers for large files; upload hardening
  (size/type limits at the edge, malware scanning).
- **Cost & quality** — cost budgets/alerts per provider; eval gating in the deploy pipeline.

<!-- TODO(Alex): prose -->

---

## 4. RAG / LLM approach & decisions

Options considered and the final choice for each. (Reasoning is mine to add.)

| Decision              | Options considered                                                   | Chosen                                                                                               |
| --------------------- | -------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| LLM                   | Anthropic Claude, OpenAI GPT, open models (Llama / Mistral)          | Anthropic Claude `claude-sonnet-4-6`, streaming <!-- TODO(Alex): why -->                             |
| Embedding model       | OpenAI `text-embedding-3-small` / `-3-large`, open (BGE / E5)        | OpenAI `text-embedding-3-small` (1536-dim) <!-- TODO(Alex): why -->                                  |
| Vector store          | pgvector, dedicated DB (Pinecone / Weaviate / Qdrant), FAISS         | pgvector (Postgres 16, HNSW) <!-- TODO(Alex): why -->                                                |
| Keyword search        | Postgres full-text search, Elasticsearch / OpenSearch, external BM25 | Postgres FTS (`tsvector` + GIN) <!-- TODO(Alex): why -->                                             |
| Orchestration         | LangChain / LlamaIndex, thin custom code                             | Thin custom code (no heavy framework) <!-- TODO(Alex): why -->                                       |
| Chunking              | fixed-size, recursive structure-aware, semantic                      | Recursive + structure-aware, token-based (512 / 50 overlap, configurable) <!-- TODO(Alex): why -->   |
| Retrieval             | vector-only, keyword-only, hybrid + fusion, + reranker               | Hybrid (vector + FTS) fused with Reciprocal Rank Fusion <!-- TODO(Alex): why -->                     |
| Prompt / context mgmt | inline prompt strings, versioned typed templates                     | Versioned typed templates in `prompts/` <!-- TODO(Alex): why -->                                     |
| Guardrails            | none, strict grounding + abstention + citation validation            | Strict grounding, exact "I don't know", post-generation citation validation <!-- TODO(Alex): why --> |
| Observability         | none, logs only, logs + tracing + cost                               | structlog JSON + request tracing + per-query cost <!-- TODO(Alex): why -->                           |

---

## 5. Key technical decisions

<!-- TODO(Alex): reasoning for each bullet -->

- Modular-monolith monorepo; frontend and backend as separate containers.
- Single Postgres for documents, vectors (pgvector/HNSW), and keyword search (FTS/GIN).
- SQLAlchemy 2.0 async + Alembic; Alembic owns all DDL including the vector and FTS indexes.
- uv for Python packaging; committed lockfiles for reproducibility.
- Hybrid retrieval fused with RRF computed in Python (vs. a single SQL CTE).
- Server-Sent Events for streaming chat (vs. WebSockets).
- Cost-per-query + request tracing via structured logging.
- Graceful degradation: retrieval falls back to keyword-only when no embedding key is configured.
- Single-turn grounded Q&A (retrieval per question).

---

## 6. Engineering standards followed — and skipped

**Followed**

- Full type hints; `mypy --strict` (backend) and TypeScript `strict` (frontend).
- `ruff` lint + format; ESLint + Prettier. No `print` / `console.log` in service code — enforced in
  CI (ruff `T20`, ESLint `no-console`).
- Pydantic models at every request/response/config boundary; no loose dicts crossing boundaries.
- Fully async backend; async DB driver and async provider SDK clients.
- Custom exception hierarchy with centralized handlers; errors never leak internals to clients.
- Dependency injection via FastAPI `Depends`; no global mutable state (engine/clients live on
  `app.state`, created in the lifespan).
- No hardcoded secrets/magic values; typed settings + constants; secrets via env only; complete
  `.env.example`. Backend secrets are scoped to the API service and never reach the frontend bundle.
- Configurable retries + timeouts on external provider clients; `pool_pre_ping` on the DB engine.
- Structured logging (structlog JSON), per-request tracing (`X-Request-ID`), per-query cost.
- Self-documenting code via naming + types; comments reserved for the *why*; docstrings on public
  APIs; no dead code or restate-comments.
- Tests on the logic that can break (chunking, RRF, context assembler, citation validation, cost,
  config, loaders, embedding batching, prompt rendering, chat orchestration, eval scoring) +
  Postgres integration tests (vector / keyword / hybrid). External APIs mocked; one command (`pytest`).
- Eval harness with a golden set and a results table.
- GitHub Actions CI (backend + frontend).

**Skipped (deliberately)**

<!-- TODO(Alex): why skipped -->

- Full browser end-to-end tests (Playwright / Cypress) — the first thing I'd add for production.
- Exhaustive frontend component test suites.
- Auth / multi-tenancy.
- GraphRAG / knowledge graphs; Corrective-RAG (CRAG) graders; reranker cross-encoder.
- Query rewriting / decomposition / routing; semantic caching; multimodal RAG; multi-agent orchestration.
- Multi-turn chat memory.
- Async/queued ingestion; a deploy stage / IaC.

---

## 7. How I used AI tools

Facts of the workflow (my own commentary to follow):

<!-- TODO(Alex): my do's & don'ts, what made it repeatable -->

- A structured `CLAUDE.md` as persistent project memory (locked stack, repo layout, code-quality bar,
  workflow rules), re-read before each milestone.
- A milestone-gated prompt: build one milestone, stop, review, then an explicit "go".
- Review discipline: on real trade-offs, two options + a recommendation were surfaced for me to choose
  (persistence layer, Python packaging, PDF library, embeddings/tokenizer, LLM-provider fallback).
- Used the `claude-api` reference skill (a bounded lookup) to get the Anthropic async streaming SDK
  usage correct, rather than guessing it.
- The core frontend/backend was built sequentially (shared HTTP/JSON contract), not split across
  parallel sub-agents. Bounded sub-agent candidates noted for later: gathering real public seed
  documents and expanding the eval golden set.
- Several bugs were caught only by running the stack (CORS list-parsing on startup, blank-key parsing),
  not by static checks.

---

## 8. What I'd do differently with more time

<!-- TODO(Alex): entirely my prose -->

---

## 9. Screenshots / video

<!-- TODO(Alex): add screenshots/GIF of upload → chat → citation-click; place images in docs/screenshots/ -->

- `docs/screenshots/` — _(placeholder; add images here)_
