"""Deprecated: analysis reads only trials.jsonl through scripts.analysis."""

from __future__ import annotations

import sys


def main() -> int:
    print(
        "Use: python -m scripts.analysis results/<run-id>/trials.jsonl --out-dir results/<run-id>",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
