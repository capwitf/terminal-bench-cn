"""Run Harbor Oracle and intentionally broken-state checks for every task."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from scripts.tbcn import (
    TASK_IDS,
    load_harbor_trial_result,
    prepare_images,
    reward_from_result,
    task_dir,
)


def _run_one(task: Path, agent: str, jobs_dir: Path, job_name: str) -> int | None:
    command = [
        "harbor",
        "run",
        "--path",
        str(task),
        "--agent",
        agent,
        "--n-attempts",
        "1",
        "--n-concurrent",
        "1",
        "--jobs-dir",
        str(jobs_dir),
        "--job-name",
        job_name,
        "--yes",
    ]
    completed = subprocess.run(
        command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False
    )
    (jobs_dir / f"{job_name}.console.log").write_text(completed.stdout, encoding="utf-8")
    return reward_from_result(load_harbor_trial_result(jobs_dir, job_name))


def verify_all(*, keep_jobs: bool = False) -> None:
    if not shutil.which("harbor"):
        raise RuntimeError("Harbor is not installed")
    if not shutil.which("docker"):
        raise RuntimeError("Docker is not installed")
    temporary = tempfile.TemporaryDirectory(prefix="tbcn-harbor-verify-")
    jobs_dir = Path(temporary.name) / "jobs"
    try:
        prepare_images(TASK_IDS)
        failures: list[str] = []
        for task_id in TASK_IDS:
            for language in ("zh", "en"):
                task = task_dir(task_id, language)
                oracle_reward = _run_one(task, "oracle", jobs_dir, f"oracle-{task_id}-{language}")
                if oracle_reward != 1:
                    failures.append(
                        f"{task_id}-{language}: Oracle reward was {oracle_reward!r}, expected 1"
                    )
                broken_reward = _run_one(task, "nop", jobs_dir, f"broken-{task_id}-{language}")
                if broken_reward != 0:
                    failures.append(
                        f"{task_id}-{language}: broken-state reward was "
                        f"{broken_reward!r}, expected 0"
                    )
        if failures:
            raise RuntimeError("\n".join(failures))
        print(json.dumps({"oracle_passed": 10, "broken_samples_failed": 10}, sort_keys=True))
    finally:
        if keep_jobs:
            destination = Path("build") / "harbor-verify-jobs"
            destination.parent.mkdir(exist_ok=True)
            if destination.exists():
                raise FileExistsError(f"refusing to overwrite {destination}")
            # ``/tmp`` is a Linux filesystem on WSL while this project may
            # reside on a Windows mount.  shutil.move handles that supported
            # cross-device case without weakening the no-overwrite guard.
            shutil.move(temporary.name, destination)
            temporary.cleanup = lambda: None
        temporary.cleanup()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--keep-jobs", action="store_true")
    args = parser.parse_args(argv)
    try:
        verify_all(keep_jobs=args.keep_jobs)
    except (FileExistsError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"harbor verification failed: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
