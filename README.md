# Chat With Your Docs

A retrieval-augmented (RAG) application for a healthcare context: upload documents, then chat
with them and get answers **grounded in those documents, with inline citations** — and an honest
"I don't know" when the answer isn't in the corpus.

I wanted a focused, well-built RAG system, not one full of features. The client is in healthcare,
so I built everything around one idea: the assistant answers only from the given documents,
shows where each claim comes from, and says "I don't know" instead of guessing proper answers. The stack, the retrieval, and the guardrails all follow from that. It runs end to end with one `docker compose up`.

---

## 1. Quick setup

**Prerequisites:** Docker + Docker Compose.

```bash
git clone <repo-url> && cd chat-with-docs
cp .env.example .env          # then set OPENAI_API_KEY and ANTHROPIC_API_KEY in .env
docker compose up --build     # web :3000 · api :8000 · postgres :5432
```

- **Web app:** <http://localhost:3000>
- **API:** <http://localhost:8000> (OpenAPI docs at `/docs`)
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

**Notes.** I built the app so this step is cheap, not so it is done now. The API is **stateless**
(all state is in Postgres), so scaling it behind a load balancer is a deploy change, not a code
change. Documents, vectors, and keyword search all live in one Postgres, so the production path is
just move to managed Postgres with pgvector, not adding a second database. For a much bigger
corpus I would look at a dedicated vector DB again. Secrets are already env-only and scoped to the
API, so swapping `.env` for a managed secrets manager is mostly wiring. The first thing I would move
off the request path is heavy ingestion, into a background worker — a Postgres-backed queue (keeping
the single-datastore design) or SQS on AWS, with an async worker (`arq`) or Celery on top. After
that come auth/multi-tenancy and rate limiting, which a real healthcare deployment has to have.

---

## 4. RAG / LLM approach & decisions

Options considered and the final choice for each, with the reasoning behind it.

| Decision              | Options considered                                                   | Chosen                                                                          |
| --------------------- | -------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| LLM                   | Anthropic Claude, OpenAI GPT, open models (Llama / Mistral)          | **Anthropic Claude `claude-sonnet-4-6`, streaming**                             |
| Embedding model       | OpenAI `text-embedding-3-small` / `-3-large`, open (BGE / E5)        | **OpenAI `text-embedding-3-small` (1536-dim)**                                  |
| Vector store          | pgvector, dedicated DB (Pinecone / Weaviate / Qdrant), FAISS         | **pgvector (Postgres 16, HNSW)**                                                |
| Keyword search        | Postgres full-text search, Elasticsearch / OpenSearch, external BM25 | **Postgres FTS (`tsvector` + GIN)**                                             |
| Orchestration         | LangChain / LlamaIndex, thin custom code                             | **Thin custom code (no heavy framework)**                                       |
| Chunking              | fixed-size, recursive structure-aware, semantic                      | **Recursive + structure-aware, token-based (512 / 50 overlap, configurable)**   |
| Retrieval             | vector-only, keyword-only, hybrid + fusion, + reranker               | **Hybrid (vector + FTS) fused with Reciprocal Rank Fusion**                     |
| Prompt / context mgmt | inline prompt strings, versioned typed templates                     | **Versioned typed templates in `prompts/`**                                     |
| Guardrails            | none, strict grounding + abstention + citation validation            | **Strict grounding, exact "I don't know", post-generation citation validation** |
| Observability         | none, logs only, logs + tracing + cost                               | **structlog JSON + request tracing + per-query cost**                           |

**Reasoning**

- **LLM — Claude Sonnet (streaming).** What mattered most was how well the model follows the
  grounding rules: answer only from the given context, and say "I don't know" otherwise. In
  healthcare, an honest "I don't know" is better than a smooth guess, and Claude kept that rule well
  in my tests. Streaming is for UX: the user sees the answer appear instead of waiting.
- **Embedding — `text-embedding-3-small` (1536-dim).** Cheap, fast, and good enough for this corpus.
  `-large` costs more but gives no real gain here. For a real healthcare product I'd test a
  self-hosted model (e.g. BGE) so document content never leaves the environment.
- **Vector store — pgvector.** Vectors, full-text, metadata, and relational links all live in one
  Postgres. Fewer moving parts, transactional consistency, and hybrid retrieval runs in one database
  with no separate vector service. A dedicated vector DB would be too much at this scale; I'd look at
  one only at millions of vectors.
- **Keyword search — Postgres FTS.** Postgres is already here, so its built-in full-text search gives
  the keyword channel with no new dependency. Elasticsearch would mean running a separate cluster for
  something Postgres already does; I'd use it only on a much bigger corpus.
- **Orchestration — thin custom code.** For a simple pipeline (chunk > embed > retrieve > generate),
  a heavy framework like LangChain adds layers that get in the way of controlling the prompt and
  context, and pulls in dependencies I don't need. Writing it myself keeps full control and keeps the
  code easy to read. Knowing when not to add a framework is part of the job.
- **Chunking — recursive, structure-aware, 512/50.** Chunking quality matters more for retrieval than
  the embedding model. Recursive splitting follows the document structure (paragraphs, headings)
  instead of cutting mid-sentence. 512 tokens with 50 overlap is a good baseline and is configurable.
- **Retrieval — hybrid + RRF.** Pure vector search misses exact matches like drug names, dosages, and
  NDC codes, which matter a lot on medical labels. The keyword channel catches those; the vector
  channel catches meaning and paraphrase. Reciprocal Rank Fusion (RRF) merges the two rankings with no
  training. Hybrid fits this kind of document set best.
- **Prompt / context — versioned typed templates.** Prompts live in their own module, not inline in
  the logic, so I can version them and change them without touching the pipeline. It is the same
  no-hardcoding rule, applied to prompts.
- **Guardrails — strict grounding + abstention + citation validation.** This is the core of trust for
  a healthcare assistant: answer only when the context supports it, otherwise say "I don't know," and
  after generation check that every `[n]` citation really exists in the given context. A made-up
  dosage is dangerous, so saying "I don't know" is a feature, not a failure.
- **Observability — structlog + tracing + cost.** Structured JSON logs with a `request_id` on every
  line, latency, and a per-query cost (tokens × configurable price constants). Healthcare needs an
  audit trail, and per-query cost keeps spend visible.

---

## 5. Key technical decisions

- **Modular-monolith monorepo; frontend and backend as separate containers.** One repo and one
  `docker compose up` for the reviewer, with clean module boundaries inside. Splitting into separate
  services or repos only pays off with several teams and independent deploys. At this size it would
  just be extra complexity.
- **Single Postgres for documents, vectors (pgvector/HNSW), and keyword search (FTS/GIN).** One source
  of truth, transactional consistency, simpler backup/audit (part of  §4 for the full reasoning).
- **SQLAlchemy 2.0 async + Alembic; Alembic owns all DDL including the vector and FTS indexes.**
  Versioned migrations (including the HNSW and GIN index DDL), typed for mypy, and standard enough
  that another engineer can follow them. I chose this over raw asyncpg for the migrations and
  readability.
- **uv for Python packaging; committed lockfile.** Deterministic, reproducible installs and good Docker
  layer caching, so the reviewer gets exactly my dependency versions.
- **Hybrid retrieval fused with RRF computed in Python (vs. a single SQL CTE).** Clearer and easier
  to unit-test than one big SQL statement; the fusion logic has tests.
- **Server-Sent Events for streaming chat (vs. WebSockets).** Simpler than WebSockets, and a one-way
  token stream is exactly what a chat response needs.
- **Cost-per-query + request tracing via structured logging.** Audit trail and budget visibility (part of §4).
- **Graceful degradation.** With no embedding key configured, retrieval falls back to keyword-only
  instead of failing, so a partially-configured stack still runs.
- **Single-turn grounded Q&A (retrieval per question).** Each question retrieves fresh context;
  multi-turn chat memory is left out on purpose (part of §6).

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
- Self-documenting code via naming + types; comments reserved for the _why_; docstrings on public
  APIs; no dead code or restate-comments.
- Tests on the logic that can break (chunking, RRF, context assembler, citation validation, cost,
  config, loaders, embedding batching, prompt rendering, chat orchestration, eval scoring) +
  Postgres integration tests (vector / keyword / hybrid). External APIs mocked; one command (`pytest`).
- Eval harness with a golden set and a results table.
- An API-level scenario script (`scripts/scenario_check.py`) that runs real and adversarial questions
  against the live `/chat/stream` endpoint and asserts grounding vs. abstention.
- GitHub Actions CI (backend + frontend).

**Skipped (deliberately)**

- **Full browser end-to-end tests (Playwright / Cypress)** — the correctness risk is in the backend,
  which is covered by unit + Postgres integration tests; the full UI flow is checked by hand and by the
  scenario script. Browser e2e is the first thing I'd add for production, but it is not the most useful
  test here.
- **Exhaustive frontend component test suites** — too much for a thin, 3-feature UI; I'd add them as the
  UI grows.
- **Auth / multi-tenancy** — out of scope for the take-home, flagged as needed for production.
- **GraphRAG / knowledge graphs; Corrective-RAG (CRAG) graders; reranker cross-encoder** — over-engineering
  for this brief; hybrid retrieval + RRF is enough and much simpler to reason about. I'd add a reranker or
  CRAG first if eval numbers showed retrieval was the bottleneck.
- **Query rewriting / decomposition / routing; semantic caching; multimodal RAG; multi-agent orchestration**
  — none are needed to answer single-document medical questions well; each would add complexity with no
  payoff at this size.
- **Multi-turn chat memory** — single-turn grounded Q&A is enough here; conversation memory is a clear
  next step, not a gap.
- **Async/queued ingestion; a deploy stage / IaC** — production concerns documented in §3.

---

## 7. How I used AI tools

I used the AI coding assistant as a fast implementer working from a spec I owned, and I reviewed at
every boundary. It does not design or decide on its own.

**What worked**

- A structured `CLAUDE.md` as the source of truth (locked stack, repo layout, code-quality bar, workflow
  rules), re-read by the agent before every milestone — this is what kept the work repeatable and stopped
  it from drifting.
- Milestone gates: build one milestone, stop, I review, then an explicit "go."
- On every real trade-off the agent surfaced two options + a recommendation, and I made the call
  (persistence layer, Python packaging, PDF library, embeddings/tokenizer, LLM-provider fallback).
- Lint / type-check / tests as a hard barrier the work had to pass.
- The agent drafts, I review every Q&A and decision — I don't accept output I can't explain.
- Commit per milestone.
- Used **Context7 MCP** to pull current SDK documentation (Anthropic async streaming) instead of relying
  on the model's possibly-stale memory.
- Wrote an end-to-end scenario script over `/chat/stream` to run real + adversarial questions before
  submission, and verified the cited passages actually exist via `/search` rather than trusting the
  model's answer.

**What I avoided**

- Don't let the agent add libraries or abstractions without asking.
- Don't accept LLM-written README prose — the reasoning here is in my own voice.
- Don't burn API cost / rate limits — external APIs are mocked with fakes in tests.
- Don't split the core build across parallel sub-agents — the frontend and backend share an evolving
  HTTP/JSON contract and would drift; I built the core sequentially. Bounded sub-agent tasks (gathering
  public seed docs, expanding the eval golden set) are where parallel agents fit, with my review.

**Repeatability / maintainability:** typed config and zero hardcoding (including UI colors via tokens),
versioned prompts, and tests acting as a contract.

---

## 8. What I'd do differently with more time

- **Harden the prompt-injection surface.** This is the one I'd do first: a RAG system answers from
  user-supplied documents, so a malicious instruction hidden in an uploaded file is a real attack. I'd
  add input sanitisation, clear instruction/data separation in the prompt, and tests that try to make a
  document override the grounding rules — plus a dependency/SAST scan.
- **End-to-end error handling.** Typed error boundaries on the frontend and a more detailed API error
  type, so failures show up predictably instead of as generic 500s.
- **Result/Either-typed service errors** instead of exceptions used for control flow, for more
  predictable errors in the service layer.
- **Browser e2e (e.g. Playwright)** on the upload > ask > cited-answer flow, currently out of scope and
  covered by backend unit/integration tests.
- **A larger, harder eval set.** The current golden set passes, but the retrieval hit-rate is partly
  down to the small corpus; I'd add multi-hop questions, close-but-wrong distractors, and LLM-graded
  relevance so the numbers measure ranking quality, not corpus size.
- **Centralised, i18n-ready UI copy** on a real/larger product; kept inline here to avoid over-engineering
  a single-language take-home.
- **Grow into feature-first frontend structure** as functionality and team size increase.

---

## 9. Screenshots / video

![Grounded answer with inline citations and a "Grounded in N sources" badge](docs/screenshots/grounded-answer.png)

_Grounded answer with clickable `[n]` citations; each cited source is listed below the answer._

![Honest abstention on an out-of-corpus question](docs/screenshots/abstain.png)

_Honest abstention: when the documents don't support an answer, it replies "I don't know" with a "Not grounded in your documents" badge instead of guessing._

![Retrieved sources under the answer](docs/screenshots/answer-sources.png)

_The sources behind an answer (filename · page), expandable to the source text._

![Documents sidebar and chat](docs/screenshots/documents.png)

_Two-pane layout: uploaded documents on the left, grounded chat on the right._

![Drag-and-drop upload with per-file progress](docs/screenshots/upload.png)

_Drag-and-drop upload with per-file progress and status._
