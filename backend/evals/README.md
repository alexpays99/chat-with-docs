# Evals

A lightweight harness that runs a golden Q&A set through the live `/chat/stream` endpoint
and scores four things plus latency:

- **grounding accuracy** — does the system answer when it should and abstain ("I don't know")
  when the answer isn't in the corpus?
- **retrieval hit-rate** — does retrieval surface a source containing the expected term?
- **answer relevance** — does a grounded answer contain the expected facts (keyword match)?
- **citation validity** — does every cited `[n]` resolve to a real source?

## Run

The harness makes real OpenAI + Anthropic calls, so bring the stack up, seed the corpus the
golden set expects, then run:

```bash
docker compose up -d
# seed the eval corpus (6 documents the golden set is keyed to)
SEED_DIR="$(pwd)/evals/corpus" API_URL=http://localhost:8000 uv run python scripts/seed.py
# run the 22-item golden set
API_URL=http://localhost:8000 uv run python evals/harness.py
```

It prints a results table and writes `evals/results.md`.

## Golden set & corpus

`golden_set.json` is 22 items (14 grounded across 6 medications + 8 out-of-corpus probes that
must trigger honest abstention), keyed to the documents in `corpus/`.

The files in `corpus/` are **illustrative demo content, clearly labelled as such** — short
stand-ins for the real public seed documents (FDA/DailyMed labels, PubMed/ClinicalTrials
open-access summaries). Swapping them for real fetched documents (and growing the golden set
to match) is the intended production step.

Scoring logic lives in `scoring.py` (pure, unit-tested in `tests/test_evals_scoring.py`).
