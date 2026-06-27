"""Eval harness: run the golden set through the live API and print a results table.

Requires the stack up and OPENAI_API_KEY / ANTHROPIC_API_KEY configured (this makes real
API calls). Run from backend/:

    API_URL=http://localhost:8000 uv run python -m evals.harness
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from time import perf_counter

import httpx

from evals.scoring import GoldenItem, ItemScore, QueryResult, score_item, summarize

API_URL = os.environ.get("API_URL", "http://localhost:8000")
GOLDEN_SET = Path(__file__).parent / "golden_set.json"
RESULTS = Path(__file__).parent / "results.md"


def run_query(client: httpx.Client, question: str) -> QueryResult:
    sources: list[str] = []
    answer_parts: list[str] = []
    grounded = False
    invalid: list[int] = []

    started = perf_counter()
    with client.stream("POST", f"{API_URL}/chat/stream", json={"query": question}) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if not line.startswith("data: "):
                continue
            payload = json.loads(line[6:])
            if payload["type"] == "sources":
                sources = [s["content"] for s in payload["sources"]]
            elif payload["type"] == "token":
                answer_parts.append(payload["text"])
            elif payload["type"] == "done":
                grounded = payload["grounded"]
                invalid = payload["citations"]["invalid"]
            elif payload["type"] == "error":
                raise RuntimeError(payload["message"])

    return QueryResult(
        answer="".join(answer_parts),
        grounded=grounded,
        invalid_citations=tuple(invalid),
        source_texts=tuple(sources),
        latency_ms=round((perf_counter() - started) * 1000, 1),
    )


def render_report(scores: list[ItemScore]) -> str:
    summary = summarize(scores)
    lines = ["# Eval results", "", "## Summary", ""]
    lines += [f"- {key}: {value}" for key, value in summary.items()]
    lines += [
        "",
        "## Per-item",
        "",
        "| id | grounded | retrieval | relevant | citations | latency (ms) |",
        "|---|---|---|---|---|---|",
    ]

    def mark(value: bool) -> str:
        return "✓" if value else "✗"

    for s in scores:
        cells = [
            mark(s.grounded_correct),
            "n/a" if s.retrieval_hit is None else mark(s.retrieval_hit),
            mark(s.relevant),
            mark(s.citations_valid),
            str(s.latency_ms),
        ]
        lines.append(f"| {s.id} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def main() -> int:
    items = [GoldenItem.from_dict(d) for d in json.loads(GOLDEN_SET.read_text())]
    scores: list[ItemScore] = []
    with httpx.Client(timeout=120.0) as client:
        for item in items:
            try:
                result = run_query(client, item.question)
            except (httpx.HTTPError, RuntimeError) as exc:
                print(f"ERROR {item.id}: {exc}", file=sys.stderr)
                return 1
            scores.append(score_item(item, result))

    report = render_report(scores)
    RESULTS.write_text(report)
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
