# Evals

A lightweight harness that runs a golden Q&A set through the live `/chat/stream` endpoint
and scores four things plus latency:

- **grounding accuracy** — does the system answer when it should and abstain ("I don't know")
  when the answer isn't in the corpus?
- **retrieval hit-rate** — does retrieval surface a source containing the expected term?
- **answer relevance** — does a grounded answer contain the expected facts (keyword match)?
- **citation validity** — does every cited `[n]` resolve to a real source?

## Run

The harness makes real OpenAI + Anthropic calls, so bring the stack up and configure keys first:

```bash
docker compose up -d
# seed the corpus the golden set expects (see scripts/seed.py / seed_data/)
API_URL=http://localhost:8000 uv run python evals/harness.py
```

It prints a results table and writes `evals/results.md`.

## Golden set

`golden_set.json` is keyed to the seed corpus. The committed set is a starter (aspirin facts
plus out-of-corpus probes). Expanding it to 15–20 items over the real public seed documents
(FDA labels, PubMed/ClinicalTrials open-access summaries) is the intended next step.

Scoring logic lives in `scoring.py` (pure, unit-tested in `tests/test_evals_scoring.py`).
