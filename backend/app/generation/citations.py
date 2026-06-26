"""Post-generation citation validation.

Confirms every [n] marker in the answer points at a real supplied source. Catches the
failure mode where the model invents a citation number that isn't in the context.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_CITATION = re.compile(r"\[(\d+)\]")


@dataclass(frozen=True, slots=True)
class CitationValidation:
    cited: list[int]
    valid: list[int]
    invalid: list[int]  # cited numbers outside 1..source_count (hallucinated)
    grounded: bool  # at least one valid citation and no invalid ones


def validate_citations(answer: str, source_count: int) -> CitationValidation:
    cited = sorted({int(m) for m in _CITATION.findall(answer)})
    valid = [c for c in cited if 1 <= c <= source_count]
    invalid = [c for c in cited if c < 1 or c > source_count]
    return CitationValidation(
        cited=cited,
        valid=valid,
        invalid=invalid,
        grounded=bool(valid) and not invalid,
    )
