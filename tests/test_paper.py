import json

from scripts.check_paper import check


def test_paper_check_rejects_incomplete_results(tmp_path) -> None:
    summary = tmp_path / "summary.json"
    summary.write_text(
        json.dumps(
            {
                "completeness": {
                    "status": "incomplete",
                    "expected_trials": 50,
                    "observed_records": 49,
                }
            }
        ),
        encoding="utf-8",
    )

    errors = check(summary)

    assert "analysis is incomplete" in errors
    assert "analysis does not contain every expected trial" in errors


def test_paper_check_rejects_synthetic_results(tmp_path) -> None:
    summary = tmp_path / "summary.json"
    summary.write_text(
        json.dumps(
            {
                "provenance": {"synthetic_record_count": 50, "publication_eligible": False},
                "completeness": {
                    "status": "complete",
                    "expected_trials": 50,
                    "observed_records": 50,
                },
            }
        ),
        encoding="utf-8",
    )

    errors = check(summary)

    assert "analysis contains synthetic records" in errors
