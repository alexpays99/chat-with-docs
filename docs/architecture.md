# Architecture

## System overview

```mermaid
flowchart LR
  subgraph browser["Browser — Next.js 15 (App Router, strict TS)"]
    UI["Upload UI · Document list<br/>Streaming chat · Clickable citations"]
  end

  subgraph api["API — FastAPI (async, Python 3.12)"]
    direction TB
    H["/health"]
    D["/documents (upload · list)"]
    S["/search"]
    C["/chat/stream (SSE)"]
    ING["ingestion: load · chunk · embed"]
    RET["retrieval: vector + FTS + RRF + assembler"]
    GEN["generation: prompt · stream · citation check"]
  end

  DB[("Postgres 16 + pgvector<br/>documents · chunks<br/>HNSW (cosine) · GIN (tsvector)")]
  OAI["OpenAI · text-embedding-3-small"]
  ANT["Anthropic · claude-sonnet-4-6"]

  UI --> D --> ING
  UI --> C --> RET --> GEN
  UI --> S --> RET
  ING --> OAI
  ING --> DB
  RET --> OAI
  RET --> DB
  GEN --> ANT
  GEN --> UI
```

## Ingestion flow

```mermaid
sequenceDiagram
  participant U as Browser
  participant A as API (ingestion)
  participant O as OpenAI
  participant P as Postgres

  U->>A: POST /documents (multipart)
  A->>A: validate size/type · sha256 dedupe
  A->>A: load (pdf/txt/md) → structure-aware token chunks
  A->>O: embed chunks (batched)
  O-->>A: vectors (1536-dim)
  A->>P: persist document + chunks + embeddings
  A-->>U: 201 document (status, chunk_count)
```

## Query flow

```mermaid
sequenceDiagram
  participant U as Browser
  participant A as API (retrieval + generation)
  participant O as OpenAI
  participant P as Postgres
  participant N as Anthropic

  U->>A: POST /chat/stream { query }
  A->>O: embed query
  A->>P: vector search (cosine, HNSW)
  A->>P: keyword search (FTS, GIN)
  A->>A: Reciprocal Rank Fusion → token-budget context
  A-->>U: SSE: sources
  A->>N: stream grounded prompt
  N-->>A: answer tokens
  A-->>U: SSE: tokens
  A->>A: validate citations · log cost
  A-->>U: SSE: done (grounded, citations)
```

## Notes

- One Postgres instance backs documents, vector similarity (pgvector / HNSW, cosine), and keyword
  search (a generated `tsvector` column with a GIN index).
- Alembic migrations own all DDL, including the HNSW and GIN indexes.
- Without an embedding key, retrieval degrades to keyword-only; chat requires the generation key.
- Streaming uses Server-Sent Events: `sources` → `token`… → `done` (or `error`).
