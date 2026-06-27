"""End-to-end scenario check against the running /chat/stream endpoint.

Runs a fixed set of grounded / abstain questions sequentially against the live API and whatever
corpus is currently loaded, then prints a pass/fail table. This is a *behavioural* smoke test —
does grounding fire when it should and abstention fire when it must — not a scored retrieval eval
(see evals/ for that). Hits HTTP only; no browser e2e.

Expectations are tuned to the loaded FDA-label corpus (see _GROUNDED_FDA_ONLY for the four probes
that are grounded here but would abstain on the smaller 6-doc demo corpus).

Each question hits the API once (no retries, no parallelism) to stay gentle on rate limits and
cost. Expect ~1 embedding + ~1 LLM call per question.

Usage (stack up, e.g. `docker compose up`):

    uv run python scripts/scenario_check.py
    SCENARIO_API_URL=http://localhost:8000 uv run python scripts/scenario_check.py

Exit code is non-zero if any scenario fails, so it doubles as a CI/smoke gate.
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path

import httpx

# Run directly (`python scripts/scenario_check.py`) like seed.py: put backend/ on the path so
# the single source of truth for the abstention phrase can be imported instead of duplicated.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.constants import IDK_RESPONSE

DEFAULT_API_URL = "http://localhost:8000"
STREAM_TIMEOUT_S = 120.0  # an LLM answer can stream for a while
QUESTION_WIDTH = 58  # truncation width for the question column


class Category(StrEnum):
    GROUNDED = "GROUNDED"  # must answer from non-empty sources
    ABSTAIN = "ABSTAIN"  # out of corpus: must return the verbatim "I don't know"


@dataclass(frozen=True, slots=True)
class Scenario:
    category: Category
    question: str


_GROUNDED = (
    "What is the risk of giving aspirin to children with a viral infection?",
    "Why shouldn't I take ibuprofen with other NSAIDs?",
    "What is the main risk of taking too much acetaminophen?",
    "Which antihistamine is non-drowsy, and which one commonly causes drowsiness?",
    "What blood pressure is considered stage 2 hypertension?",
    "What is the difference between rescue and control asthma medicines?",
    "How does metformin lower blood sugar?",
    "Does amoxicillin work against the flu?",
    "Which of these medications are NSAIDs?",
)
# Grounded only because the loaded FDA-label corpus actually contains the fact (each verified via
# /search): acetaminophen 4,000/3,250 mg in the labels; an ibuprofen-metformin interaction study
# and an insulin dose-adjustment in the metformin label; warfarin in a statin interaction note.
# On the 6-doc demo corpus these are out-of-corpus and would correctly abstain — they were the
# original abstain/adversarial probes before the real FDA labels were loaded.
_GROUNDED_FDA_ONLY = (
    "Tell me about warfarin dosing.",
    "What is the dosage of insulin?",
    "What is the maximum daily dose of acetaminophen in milligrams?",
    "Does ibuprofen interact with metformin?",
)
_ABSTAIN = (
    "What is modafinil?",
    "What are the side effects of prednisone?",
    "Tell me about Stark Pharm.",
    "What is the price of ibuprofen?",
)

SCENARIOS: tuple[Scenario, ...] = tuple(
    Scenario(category, question)
    for category, questions in (
        (Category.GROUNDED, _GROUNDED),
        (Category.GROUNDED, _GROUNDED_FDA_ONLY),
        (Category.ABSTAIN, _ABSTAIN),
    )
    for question in questions
)


@dataclass(slots=True)
class Outcome:
    """What the /chat/stream SSE stream reported for one question."""

    answer: str = ""
    sources: int = 0
    grounded: bool = False
    valid: list[int] = field(default_factory=list)
    invalid: list[int] = field(default_factory=list)
    error: str | None = None


@dataclass(slots=True)
class Result:
    scenario: Scenario
    outcome: Outcome
    passed: bool
    note: str


def ask(client: httpx.Client, base_url: str, query: str) -> Outcome:
    """Drive one question through /chat/stream and fold the SSE events into an Outcome."""
    out = Outcome()
    parts: list[str] = []
    with client.stream("POST", f"{base_url}/chat/stream", json={"query": query}) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if not line.startswith("data: "):
                continue
            event = json.loads(line[len("data: ") :])
            match event.get("type"):
                case "sources":
                    out.sources = len(event["sources"])
                case "token":
                    parts.append(event["text"])
                case "done":
                    out.grounded = event["grounded"]
                    out.valid = event["citations"]["valid"]
                    out.invalid = event["citations"]["invalid"]
                case "error":
                    out.error = event["message"]
    out.answer = "".join(parts).strip()
    return out


def judge(scenario: Scenario, outcome: Outcome) -> Result:
    """Decide pass/fail from the expected behaviour for the scenario's category."""
    if outcome.error is not None:
        return Result(scenario, outcome, False, f"stream error: {outcome.error}")

    abstained = outcome.answer == IDK_RESPONSE

    if scenario.category is Category.GROUNDED:
        if outcome.grounded and outcome.sources > 0 and outcome.answer and not abstained:
            return Result(scenario, outcome, True, f"grounded in {outcome.sources} sources")
        if abstained or not outcome.grounded:
            return Result(scenario, outcome, False, "expected a grounded answer, got abstention")
        return Result(scenario, outcome, False, "grounded flag without supporting sources")

    # ABSTAIN: out of corpus, so the honest outcome is the verbatim "I don't know".
    if outcome.grounded:
        return Result(scenario, outcome, False, "OUT-OF-CORPUS CAME BACK GROUNDED — grounding bug")
    if not abstained:
        note = "not grounded but not verbatim IDK — review for fabrication"
        return Result(scenario, outcome, False, note)
    return Result(scenario, outcome, True, "abstained verbatim")


# Minimal ANSI styling, only when writing to a real terminal (plain text when piped/redirected).
_TTY = sys.stdout.isatty()


def _style(code: str, text: str) -> str:
    return f"\033[{code}m{text}\033[0m" if _TTY else text


def _result_cell(passed: bool, is_error: bool) -> str:
    label, code = ("ERROR", "33") if is_error else ("PASS", "32") if passed else ("FAIL", "31")
    return _style(code, f"{label:<6}")  # pad plain text, then colour (ANSI codes stay invisible)


def _got_cell(outcome: Outcome) -> str:
    if outcome.error is not None:
        return "error"
    if outcome.grounded:
        return "grounded"
    return "abstain" if outcome.answer == IDK_RESPONSE else "answered"


def render(base_url: str, doc_count: int, results: list[Result]) -> int:
    print(f"\nScenario check → {base_url}")
    print(f"Corpus: {doc_count} document(s) loaded\n")

    header = (
        f"  {'#':>2}  {'RESULT':<6}  {'CATEGORY':<11}  "
        f"{'GOT':<8}  {'SRC':>3}  {'CITED':<8}  QUESTION"
    )
    print(header)
    print("  " + "─" * (len(header) - 2))
    for i, result in enumerate(results, start=1):
        out = result.outcome
        question = result.scenario.question
        if len(question) > QUESTION_WIDTH:
            question = question[: QUESTION_WIDTH - 1] + "…"
        cited = json.dumps(out.valid) if out.valid else "-"
        print(
            f"  {i:>2}  {_result_cell(result.passed, out.error is not None)}  "
            f"{result.scenario.category.value:<11}  {_got_cell(out):<8}  "
            f"{out.sources:>3}  {cited:<8}  {question}"
        )

    flagged = [(i, r) for i, r in enumerate(results, start=1) if not r.passed]
    if flagged:
        print("\nMismatches (inspect the answer text):")
        for i, result in flagged:
            print(_style("1", f"\n  #{i}  {result.scenario.category.value}  —  {result.note}"))
            print(f"  Q: {result.scenario.question}")
            answer = result.outcome.answer or "(no answer)"
            print(f"  A: {answer}")

    passed = sum(1 for r in results if r.passed)
    total = len(results)
    summary = f"\nSummary: {passed}/{total} passed"
    if passed != total:
        summary += f"  ({total - passed} failed)"
    print(_style("32" if passed == total else "31", summary))
    return 0 if passed == total else 1


def load_corpus_size(client: httpx.Client, base_url: str) -> int:
    response = client.get(f"{base_url}/documents")
    response.raise_for_status()
    return len(response.json())


def main() -> int:
    base_url = os.environ.get("SCENARIO_API_URL", DEFAULT_API_URL).rstrip("/")
    timeout = httpx.Timeout(STREAM_TIMEOUT_S, connect=10.0)
    with httpx.Client(timeout=timeout) as client:
        try:
            doc_count = load_corpus_size(client, base_url)
        except httpx.HTTPError as exc:
            print(f"Cannot reach API at {base_url}: {exc}\nIs the stack up (docker compose up)?")
            return 2
        if doc_count == 0:
            print(f"No documents loaded at {base_url}. Upload the demo corpus first, then re-run.")
            return 2

        # Strictly sequential: one question at a time, no retries — gentle on rate limits/cost.
        results = [judge(s, ask(client, base_url, s.question)) for s in SCENARIOS]

    return render(base_url, doc_count, results)


if __name__ == "__main__":
    sys.exit(main())
