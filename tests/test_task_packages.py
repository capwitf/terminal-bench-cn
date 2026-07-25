from pathlib import Path

from scripts.check_tasks import validate_task_packages

ROOT = Path(__file__).resolve().parents[1]


def test_all_authoritative_task_packages_are_harbor_complete_and_paired() -> None:
    assert validate_task_packages(ROOT / "tasks") == []
