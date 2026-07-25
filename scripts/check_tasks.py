"""Static checks for the authoritative Terminal-Bench-CN Harbor task packages."""

from __future__ import annotations

import argparse
import hashlib
import re
import tomllib
from pathlib import Path
from typing import Any

TASK_IDS = ("001", "002", "003", "004", "005")
LANGUAGES = ("zh", "en")
REQUIRED_FILES = (
    "task.toml",
    "instruction.md",
    "environment/Dockerfile",
    "tests/test.sh",
    "solution/solve.sh",
)


def file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for child in sorted(item for item in path.rglob("*") if item.is_file()):
        digest.update(child.relative_to(path).as_posix().encode())
        digest.update(b"\0")
        digest.update(child.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def _normalised_toml(path: Path) -> dict[str, Any]:
    with path.open("rb") as handle:
        payload = tomllib.load(handle)
    payload["task"] = dict(payload["task"])
    payload["task"].pop("name", None)
    payload["metadata"] = dict(payload["metadata"])
    payload["metadata"].pop("language", None)
    return payload


def _required_task_names() -> set[str]:
    return {f"{task_id}-{language}" for task_id in TASK_IDS for language in LANGUAGES}


def validate_task_packages(tasks_dir: Path) -> list[str]:
    errors: list[str] = []
    expected_names = _required_task_names()
    discovered_names = {
        path.name for path in tasks_dir.iterdir() if path.is_dir() and "-" in path.name
    }
    missing = sorted(expected_names - discovered_names)
    unexpected = sorted(discovered_names - expected_names)
    if missing:
        errors.append(f"missing authoritative task directories: {', '.join(missing)}")
    if unexpected:
        errors.append(f"unexpected language-qualified task directories: {', '.join(unexpected)}")

    for task_id in TASK_IDS:
        packages: dict[str, Path] = {}
        for language in LANGUAGES:
            package = tasks_dir / f"{task_id}-{language}"
            packages[language] = package
            for relative in REQUIRED_FILES:
                if not (package / relative).is_file():
                    errors.append(f"{package.name}: missing {relative}")
            if not (package / "task.toml").is_file():
                continue
            try:
                with (package / "task.toml").open("rb") as handle:
                    config = tomllib.load(handle)
            except tomllib.TOMLDecodeError as error:
                errors.append(f"{package.name}: invalid task.toml: {error}")
                continue
            for section in ("task", "metadata", "agent", "verifier", "environment"):
                if section not in config:
                    errors.append(f"{package.name}: missing [{section}]")
            metadata = config.get("metadata", {})
            if metadata.get("logical_task_id") != task_id:
                errors.append(f"{package.name}: logical_task_id must be {task_id}")
            if metadata.get("language") != language:
                errors.append(f"{package.name}: language metadata must be {language}")
            if metadata.get("task_version") != "0.1":
                errors.append(f"{package.name}: task_version must be 0.1")
            environment = config.get("environment", {})
            if environment.get("network_mode") != "no-network":
                errors.append(f"{package.name}: environment baseline must be no-network")
            agent = config.get("agent", {})
            if agent.get("network_mode") != "allowlist" or agent.get("allowed_hosts") != [
                "api.openai.com",
                "chatgpt.com",
            ]:
                errors.append(f"{package.name}: Codex agent must allowlist only OpenAI model hosts")
            if not environment.get("docker_image"):
                errors.append(f"{package.name}: environment.docker_image is required")
            dockerfile = package / "environment" / "Dockerfile"
            if dockerfile.exists():
                for line in dockerfile.read_text(encoding="utf-8").splitlines():
                    if line.startswith("FROM ") and "@sha256:" not in line:
                        errors.append(f"{package.name}: every base image must use a digest")
                if re.search(r"(?m)^RUN .*<<", dockerfile.read_text(encoding="utf-8")):
                    errors.append(
                        f"{package.name}: Dockerfile shell heredocs are not portable build syntax"
                    )
            if (
                task_id == "003"
                and not (package / "environment" / "seed" / "package-lock.json").is_file()
            ):
                errors.append(
                    f"{package.name}: ESLint environment requires a committed package-lock.json"
                )
            if (
                task_id == "005"
                and not (package / "environment" / "seed" / "pnpm-lock.yaml").is_file()
            ):
                errors.append(
                    f"{package.name}: pnpm environment requires a committed pnpm-lock.yaml"
                )
            test_script = package / "tests" / "test.sh"
            if test_script.exists():
                test_text = test_script.read_text(encoding="utf-8")
                if (
                    "mkdir -p /logs/verifier" not in test_text
                    or "echo 0 > /logs/verifier/reward.txt" not in test_text
                ):
                    errors.append(f"{package.name}: verifier must initialise reward.txt to 0")
                if "echo 1 > /logs/verifier/reward.txt" not in test_text:
                    errors.append(f"{package.name}: verifier must write reward 1 only on success")

        if not all(
            (packages[language] / relative).is_file()
            for language in LANGUAGES
            for relative in REQUIRED_FILES
        ):
            continue
        if _normalised_toml(packages["zh"] / "task.toml") != _normalised_toml(
            packages["en"] / "task.toml"
        ):
            errors.append(f"{task_id}: task.toml differs outside task name and language metadata")
        for component in ("environment", "tests", "solution"):
            if tree_digest(packages["zh"] / component) != tree_digest(packages["en"] / component):
                errors.append(f"{task_id}: {component} differs between zh and en")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tbcn-check-tasks")
    parser.add_argument("tasks_dir", nargs="?", type=Path, default=Path("tasks"))
    args = parser.parse_args(argv)
    errors = validate_task_packages(args.tasks_dir)
    if errors:
        print("\n".join(f"ERROR: {error}" for error in errors))
        return 1
    print("10 authoritative Harbor task packages are structurally and bilingually consistent")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
