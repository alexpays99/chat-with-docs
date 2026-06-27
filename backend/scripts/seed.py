"""Upload public medical documents to a running API.

Drop public, non-PHI files (FDA labels, PubMed/ClinicalTrials open-access summaries) as
.pdf/.txt/.md into scripts/seed_data/, then run with the stack up:

    API_URL=http://localhost:8000 uv run python scripts/seed.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import httpx

API_URL = os.environ.get("API_URL", "http://localhost:8000")
SEED_DIR = Path(os.environ.get("SEED_DIR", Path(__file__).parent / "seed_data"))
SUPPORTED = {".pdf", ".txt", ".md", ".markdown"}


def main() -> int:
    files = sorted(p for p in SEED_DIR.glob("*") if p.suffix.lower() in SUPPORTED)
    if not files:
        print(f"No seed files in {SEED_DIR}. Add public, non-PHI .pdf/.txt/.md files.")
        return 1

    for path in files:
        with path.open("rb") as handle:
            response = httpx.post(
                f"{API_URL}/documents", files={"file": (path.name, handle)}, timeout=120.0
            )
        if response.is_success:
            body = response.json()
            print(f"OK  {path.name} -> {body['chunk_count']} chunks")
        else:
            print(f"ERR {path.name} -> {response.status_code} {response.text}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
