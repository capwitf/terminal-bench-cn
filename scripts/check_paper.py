"""Reject paper builds that would report incomplete or placeholder results."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLACEHOLDERS = re.compile(r"\b(?:XX|YY|ZZ)\b|<RUN_RESULTS_REQUIRED>")


def check(summary_path: Path) -> list[str]:
    errors: list[str] = []
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    if summary.get("completeness", {}).get("status") != "complete":
        errors.append("analysis is incomplete")
    expected = summary.get("completeness", {}).get("expected_trials")
    observed = summary.get("completeness", {}).get("observed_records")
    if expected != observed:
        errors.append("analysis does not contain every expected trial")
    provenance = summary.get("provenance", {})
    synthetic_count = provenance.get("synthetic_record_count", 0)
    if provenance.get("publication_eligible") is False or (
        isinstance(synthetic_count, int) and synthetic_count > 0
    ):
        errors.append("analysis contains synthetic records")
    for path in (ROOT / "paper").rglob("*.tex"):
        if PLACEHOLDERS.search(path.read_text(encoding="utf-8")):
            errors.append(f"placeholder found in {path.relative_to(ROOT)}")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("summary", type=Path)
    args = parser.parse_args(argv)
    errors = check(args.summary)
    if errors:
        print("\n".join(f"ERROR: {error}" for error in errors))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
