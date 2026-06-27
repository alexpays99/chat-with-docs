# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

> **Purpose & persistence.** This is the project's source of truth and my (Claude's) persistent
> memory across milestones. Re-read it before starting each milestone so locked decisions are
> never re-invented mid-build. It records *what* and *how*, not narrative justification — the
> reasoning prose belongs in the README, which the author writes.

---

## 1. What we are building

A production-grade **RAG application** for a **healthcare** end-client: users upload documents,
then chat with them and receive answers **grounded strictly in those documents, with inline
citations**. Trustworthiness, honest "I don't know" behavior, and an audit trail are first-class
concerns.

This is a **single-developer take-home**. The bar is *a solid, well-engineered, simple solution* —
**over-engineering is a fail signal, not a plus.** Build the simplest thing that is correct and
clean, then enhance only where the brief asks.

Explicitly rewarded: clean modular code, **hybrid retrieval (vector + keyword)**, **evals as a
first-class discipline**, honest grounding + citation validation, a calm trustworthy healthcare UI,
and one-command setup.

---

## 2. Locked stack (do NOT substitute)

| Layer          | Choice                                                                              |
| -------------- | ----------------------------------------------------------------------------------- |
| Frontend       | Next.js 15 (App Router) + TypeScript (`strict`) + Tailwind + shadcn/ui              |
| Backend        | FastAPI (Python 3.12), fully async                                                  |
| Vector DB      | pgvector (Postgres 16, HNSW index)                                                  |
| Keyword search | Postgres full-text search (`tsvector`, GIN index)                                   |
| Embeddings     | OpenAI `text-embedding-3-small` (1536-dim)                                          |
| LLM            | Anthropic Claude (Sonnet) via streaming                                             |
| Orchestration  | Thin custom code — **NO heavy LangChain**                                           |
| Chunking       | Recursive + structure-aware; 512 tokens / 50 overlap baseline (configurable)        |
| Retrieval      | **Hybrid**: pgvector cosine + Postgres FTS, fused with Reciprocal Rank Fusion (RRF) |
| Prompts        | Versioned, typed templates in a dedicated `prompts/` module (never inlined)         |
| Containers     | docker compose: `web`, `api`, `postgres` (pgvector). One `docker compose up`.       |
| Tests          | pytest (backend), focused on retrieval / ingestion / citation logic                 |
| Observability  | structlog (JSON), request tracing, per-query latency + cost-per-query               |
| Evals          | Custom lightweight harness, 15–20 golden Q&A, results table                         |

### Confirmed build decisions (resolved with the author)
- **Persistence:** SQLAlchemy 2.0 (async, typed ORM over `asyncpg`) + **Alembic** migrations.
  Alembic owns all DDL including the pgvector HNSW index and the FTS GIN index.
- **Python packaging:** **uv** (`pyproject.toml` + `uv.lock`); used in the API Dockerfile.
- **Frontend packaging:** npm (`package.json` + `package-lock.json`).
- **Model defaults (config, never hardcoded in logic):** LLM `claude-sonnet-4-6`,
  embeddings `text-embedding-3-small` (1536-dim). Cost/price constants are added in Milestone 5
  and verified against current Anthropic/OpenAI pricing at that point.
- **Secrets / config:** single root `.env` for one-command compose. Backend secrets
  (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `DATABASE_URL`) are scoped to the `api` service only and
  never reach the `web` container or its bundle. The browser calls the api; the api calls the
  LLM/embedding providers. Only `NEXT_PUBLIC_API_URL` (public, non-secret) is exposed to the frontend.

### Dependency policy
- **Do not add any library not implied by the table above without asking first.**
- `pyproject.toml` / `package.json` declare bounded version ranges; the **lockfiles**
  (`uv.lock`, `package-lock.json`) pin exact versions and are committed.

---

## 3. Repository layout (single monorepo, modular monolith)

```
chat-with-docs/
├── docker-compose.yml          # web + api + postgres(pgvector). One command up.
├── .env.example                # every required var, placeholders only — no real secrets
├── README.md                   # author writes the prose; Claude fills FACTS only (Milestone 6)
├── backend/
│   ├── Dockerfile              # uv-based, Python 3.12-slim
│   ├── pyproject.toml          # deps + ruff + mypy + pytest config
│   ├── entrypoint.sh           # alembic upgrade head -> uvicorn
│   ├── alembic.ini
│   ├── app/
│   │   ├── main.py             # FastAPI app factory, lifespan, router wiring
│   │   ├── core/               # settings (pydantic-settings), constants, logging, exceptions
│   │   ├── db/                 # engine, session, Base, models, migrations (alembic)
│   │   ├── ingestion/          # loaders (pdf/txt/md), chunking, embedding        (Milestone 1)
│   │   ├── retrieval/          # vector search, keyword search, RRF, context assembler (M2)
│   │   ├── generation/         # prompt assembly, streaming Claude client, citation check (M3)
│   │   ├── prompts/            # versioned, typed prompt templates + registry       (M3)
│   │   └── api/                # routes (health; upload, documents, chat/stream later)
│   ├── evals/                  # golden_set.json, harness.py, results table          (M5)
│   ├── scripts/                # seed.py (public medical docs), healthcheck          (M1+)
│   └── tests/                  # pytest: ingestion + retrieval + citation logic
├── frontend/
│   ├── Dockerfile              # multi-stage, Next.js standalone output
│   ├── package.json
│   └── src/                    # app/ (App Router), components/, lib/ (typed api client), types/
└── docs/
    ├── architecture.md         # mermaid diagram (generated in Milestone 6)
    └── screenshots/            # placeholders (Milestone 6)
```

---

## 4. Code-quality bar (acceptance criteria, not aspiration)

**Python / backend**
- Full type hints on every signature + return; `mypy` passes.
- `ruff` (lint + format) passes with zero warnings.
- Pydantic models for all request/response/config — no loose dicts crossing boundaries.
- Proper async: no blocking calls in async paths; async DB driver + async HTTP/SDK clients.
- Custom exception types + centralized handlers; never swallow errors silently.
- Small single-responsibility functions; clear names; no dead code; no leftover TODOs.
- Docstrings on public functions/classes: one line of intent + non-obvious params.
- Dependency injection via FastAPI `Depends`; no global mutable state, no hidden singletons
  (the engine/sessionmaker live on `app.state`, created in the lifespan).

**TypeScript / frontend**
- `strict: true`; no `any` unless justified in a comment. Explicit types on props + API responses.
- Small composable components; separate data-fetching, state, and presentation.
- Centralized typed API client; handle loading / error / empty states everywhere.
- ESLint + Prettier clean.

**Cross-cutting**
- **No hardcoded values** (secrets, magic numbers, model names, prices, strings) — settings /
  constants modules only. Secrets come from env; `.env.example` lists every var with placeholders.
- Every external call (OpenAI, Anthropic, DB) wrapped with retry/backoff + timeout where sensible.
- Tests assert real behavior (correct chunk retrieved, citation present in context, "I don't know"
  path triggers), not just HTTP 200.
- Comments explain *why*, never restate *what*. Clarity over cleverness; no premature abstraction.

### House style — conventions
- **One unit per file.** One React component per file; smart container (state/data via hooks) vs.
  dumb presentational children (props + callbacks). Used-once subcomponents stay a non-exported
  function in the same file; shared ones get their own file. Backend: small single-responsibility
  modules (ingestion / retrieval / generation / api).
- **Name by role.** Files kebab-case (TS) / snake_case (Py); components PascalCase. Role suffixes:
  `*-list`, `*-list-item`, `*-card`, `*-panel`, `*-message`.
- **No hardcoding — colours included.** Colours only via `globals.css` `@theme` oklch tokens
  (`bg-primary`, `text-danger`); never raw hex/`rgb()`/
  off-system palette. Icons via `lucide-react`; spacing via Tailwind tokens (no magic px). Strings
  stay inline for this single-language take-home (centralised copy / i18n noted as future work).
- **Typed boundaries.** Discriminated unions for event/state shapes (SSE `ChatPayload`); typed
  props/interfaces over loose objects; pydantic models across backend boundaries.
- **Pattern matching** for dispatch (`switch` on discriminated unions / Python `match`).
- **Extract shared, keep cohesive.** Pull cross-cutting concerns into their own module
  (`lib/errors.ts`); keep cohesive code together (one API-client file) — splitting an API client by
  resource at this scale is over-engineering.
- **Accessibility.** Semantic labels on interactive elements (`aria-label`, `aria-expanded`,
  `role="status"`); decorative icons `aria-hidden`.
- **Import order** framework → third-party → internal (`@/…`), blank line between groups; enforced
  on the backend by ruff isort.

### Testing strategy (build alongside each milestone — bounded on purpose)
- **DO:** fast deterministic backend unit tests on logic-heavy paths (chunking boundaries/overlap/
  metadata, RRF ranking, citation validation, context-assembler token budget); a small set of
  integration tests via FastAPI `TestClient` against a real test Postgres; **mock all external
  APIs** (OpenAI/Anthropic) with deterministic fakes — never hit live APIs. One command: `pytest`.
- **DO NOT** (state as deliberate decisions in README): full browser e2e (Playwright/Cypress);
  exhaustive frontend component suites (1–2 optional smoke tests at most).

---

## 5. Workflow rules (non-negotiable)

- **Stop at every milestone boundary and wait for review.** Never run ahead.
- On decisions with real trade-offs, present **2 options + a recommendation with reasoning**,
  then let the author choose. Do not silently pick.
- Do not add unlisted libraries without asking.
- Keep diffs small and reviewable. **Commit per milestone** with clear messages.
- Explain every non-obvious decision in a brief code comment (the *why*).
- Never hardcode secrets/magic numbers/model names/prices/strings — typed settings/constants only.
- The **README prose belongs to the author.** Claude fills FACTS only (Milestone 6); no
  reasoning/trade-off narrative anywhere in the README.
- **Sub-agents:** allowed only for a bounded, well-specified *side* task (eval golden-set draft,
  gathering public seed docs, dependency/DDL research) and the result must be reviewed before use.
  Do **not** split the core frontend/backend build across parallel sub-agents (they share an
  evolving HTTP/JSON contract and would drift). Note any sub-agent use plainly for the README.

### Out of scope (do NOT build — named as deliberate decisions in README)
GraphRAG / knowledge graphs, agentic multi-step retrieval, Corrective-RAG graders, multimodal RAG,
reranker cross-encoders, semantic caching, query rewriting/decomposition/routing, multi-agent
orchestration, auth/multi-tenancy. If one seems genuinely needed, raise it as a trade-off; default NO.

---

## 6. Common commands

**Whole stack (from repo root)**
```bash
cp .env.example .env            # then fill in OPENAI_API_KEY / ANTHROPIC_API_KEY
docker compose up --build       # web :3000, api :8000, postgres :5432
docker compose down -v          # stop and wipe the db volume
```

**Backend (inside backend/, requires uv locally — or run via the api container)**
```bash
uv sync                         # install deps into .venv
uv run uvicorn app.main:app --reload      # dev server
uv run alembic upgrade head               # apply migrations
uv run alembic revision --autogenerate -m "msg"   # new migration
uv run ruff check . && uv run ruff format --check .
uv run mypy app
uv run pytest                             # all tests
uv run pytest tests/test_chunking.py -k overlap   # single test / pattern
```

**Frontend (inside frontend/)**
```bash
npm install
npm run dev                     # http://localhost:3000
npm run lint                    # eslint
npm run typecheck               # tsc --noEmit
npm run build
```

**Health check**
```bash
curl localhost:8000/health      # -> {"status": "...", "database": "...", "pgvector": "..."}
```

---

## 7. Milestone status

- [x] **M0 — Scaffolding:** monorepo, docker compose (web/api/postgres+pgvector), `uv`/ruff/mypy/
  pytest configured, Alembic with pgvector extension migration, `GET /health` (DB + pgvector
  status), Next.js app shell that reaches the API, complete `.env.example`. Verified live.
- [x] **M1 — Ingestion:** `POST /documents` upload, PDF/TXT/MD loaders, structure-aware token
  chunking (configurable size/overlap, page/section metadata), batched embeddings (retry/timeout),
  persistence with HNSW + FTS GIN indexes, `GET /documents`. 20 backend unit tests; ruff/mypy
  clean. Error precedence: size→type→empty→config. Verified live.
- [x] **M2 — Retrieval:** vector (pgvector cosine) + keyword (Postgres FTS) search, **RRF fusion**
  in Python, token-budget context assembler with citation metadata, `POST /search` (debug/demo).
  Degrades to keyword-only without an API key. Unit tests (fusion, assembler) + Postgres
  integration tests (vector/keyword/hybrid) — all verified live.
- [x] **M3 — Generation:** versioned prompt registry (`grounded_answer.v1`), streaming Claude
  (`claude-sonnet-4-6`, async SDK) with strict grounding + exact "I don't know" abstention,
  post-generation citation validation (flags hallucinated `[n]`), `POST /chat/stream` (SSE:
  sources → tokens → done). Empty-corpus short-circuits without an LLM call. 16 new unit tests.
  Verified live: grounded answer with `[n]` citations + honest exact "I don't know"; cost-per-query logged.
- [x] **M4 — Frontend:** two-pane app (documents sidebar + chat). Drag-drop upload with progress
  + document list with status; streaming SSE chat with **clickable inline `[n]` citations** that
  reveal the source chunk; "Grounded in N sources" / "Not grounded" indicators; unverified-citation
  warning; full loading/error/empty states; empty-corpus guidance; calm health-status header.
  Typecheck + ESLint + production build all clean.
- [x] **M5 — Evals + observability + CI:** request-tracing middleware (request_id + latency,
  `X-Request-ID`); per-query cost logging (latency + embedding/LLM tokens + USD from configurable
  prices); eval harness (`evals/`, pure scoring unit-tested) over a golden set with a results
  table; GitHub Actions CI (backend ruff/mypy/pytest with a pgvector service + migrations, frontend
  lint/typecheck/build); secrets-hygiene verified. Harness not run live (needs credits).
  ← **awaiting review**
- [x] **M6 — README scaffold (FACTS only):** `README.md` with all 9 required sections — setup +
  architecture (with mermaid) written fully; productionization checklist, RAG-decision tables,
  key-decisions, standards followed/skipped, "how I used AI tools" filled with facts; every
  reasoning/"why" block left as a `<!-- TODO(Alex): … -->` placeholder. `docs/architecture.md`
  (system + ingestion + query mermaid diagrams) and `docs/screenshots/`. ← **awaiting review**
