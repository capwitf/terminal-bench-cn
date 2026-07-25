"""Reproducible Harbor orchestration for Terminal-Bench-CN v0.1."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import random
import re
import shutil
import subprocess
import sys
import tomllib
import uuid
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterable, Mapping

ROOT = Path(__file__).resolve().parent.parent
TASKS_DIR = ROOT / "tasks"
RESULTS_DIR = ROOT / "results"
TASK_IDS = ("001", "002", "003", "004", "005")
LANGUAGES = ("zh", "en")
HARBOR_VERSION = "0.19.0"
HARBOR_COMMIT = "0407d891bdf32662185f032a68f0f481ca6629e3"
CODEX_VERSION = "0.139.0"
MODEL = "gpt-5.6-terra"
PROVIDER = "console"
BASE_URL = "https://apihost.cn/v1"

# Structured result files intentionally omit environment variables, credentials,
# raw request headers, cookies, and unredacted model transcripts.
ENVIRONMENT_FIELD_ALLOWLIST = (
    "platform",
    "platform_release",
    "machine",
    "python_version",
    "docker_client_version",
    "docker_server_version",
    "harbor_version",
    "codex_cli_version",
)


@dataclass(frozen=True, order=True)
class ScheduledTrial:
    task_id: str
    language: str
    repetition: int

    @property
    def key(self) -> str:
        return f"{self.task_id}-{self.language}-r{self.repetition}"


def build_schedule(
    task_ids: tuple[str, ...],
    languages: tuple[str, ...],
    *,
    repetitions: int,
    seed: int,
) -> list[ScheduledTrial]:
    """Return a deterministic order; it deliberately does not seed Codex."""
    schedule = [
        ScheduledTrial(task_id, language, repetition)
        for task_id in task_ids
        for language in languages
        for repetition in range(1, repetitions + 1)
    ]
    random.Random(seed).shuffle(schedule)
    return schedule


def task_dir(task_id: str, language: str) -> Path:
    return TASKS_DIR / f"{task_id}-{language}"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return f"sha256:{digest.hexdigest()}"


def package_hash(path: Path) -> str:
    digest = hashlib.sha256()
    for file_path in sorted(file for file in path.rglob("*") if file.is_file()):
        digest.update(file_path.relative_to(path).as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(file_path.read_bytes())
        digest.update(b"\0")
    return f"sha256:{digest.hexdigest()}"


def command_version(command: list[str]) -> str | None:
    try:
        completed = subprocess.run(
            command,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
        )
    except FileNotFoundError:
        return None
    output = completed.stdout.strip()
    return output or None


def docker_versions() -> tuple[str | None, str | None]:
    try:
        completed = subprocess.run(
            ["docker", "version", "--format", "{{json .}}"],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except FileNotFoundError:
        return None, None
    if completed.returncode:
        return None, None
    try:
        payload = json.loads(completed.stdout)
        return payload["Client"]["Version"], payload["Server"]["Version"]
    except (KeyError, TypeError, json.JSONDecodeError):
        return None, None


def environment_record() -> dict[str, str | None]:
    client_version, server_version = docker_versions()
    values: dict[str, str | None] = {
        "platform": platform.system(),
        "platform_release": platform.release(),
        "machine": platform.machine(),
        "python_version": platform.python_version(),
        "docker_client_version": client_version,
        "docker_server_version": server_version,
        "harbor_version": command_version(["harbor", "--version"]),
        "codex_cli_version": command_version(["codex", "--version"]),
    }
    return {key: values[key] for key in ENVIRONMENT_FIELD_ALLOWLIST}


def selected_task_ids(value: str) -> tuple[str, ...]:
    requested = TASK_IDS if value == "all" else tuple(item.strip() for item in value.split(","))
    unknown = sorted(set(requested) - set(TASK_IDS))
    if unknown or not requested:
        raise ValueError(f"Unknown task IDs: {', '.join(unknown) or value}")
    return tuple(sorted(dict.fromkeys(requested)))


def selected_languages(value: str) -> tuple[str, ...]:
    if value == "both":
        return LANGUAGES
    if value in LANGUAGES:
        return (value,)
    raise ValueError("language must be zh, en, or both")


def task_metadata(task: Path) -> dict[str, Any]:
    with (task / "task.toml").open("rb") as handle:
        return tomllib.load(handle)


def run_id_default(seed: int) -> str:
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    return f"v0.1-{timestamp}-s{seed}-{uuid.uuid4().hex[:8]}"


def validate_run_id(value: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", value):
        raise ValueError("run-id may contain only letters, digits, dots, underscores, and hyphens")
    return value


def build_manifest(
    schedule: Iterable[ScheduledTrial],
    *,
    seed: int,
    repetitions: int,
    model: str = MODEL,
    provider: str = PROVIDER,
    base_url: str = BASE_URL,
    image_digests: dict[str, str | None] | None = None,
) -> dict[str, Any]:
    schedule_list = list(schedule)
    task_packages: dict[str, dict[str, Any]] = {}
    for trial in schedule_list:
        directory = task_dir(trial.task_id, trial.language)
        metadata = task_metadata(directory)
        task_packages[f"{trial.task_id}-{trial.language}"] = {
            "logical_task_id": metadata["metadata"]["logical_task_id"],
            "language": metadata["metadata"]["language"],
            "task_version": metadata["metadata"]["task_version"],
            "package_hash": package_hash(directory),
            "dockerfile_hash": sha256_file(directory / "environment" / "Dockerfile"),
            "image_digest": (image_digests or {}).get(trial.task_id),
        }
    return {
        "schema_version": "1.0",
        "benchmark": "terminal-bench-cn",
        "benchmark_version": "0.1",
        "agent": {
            "name": "codex",
            "cli_version": CODEX_VERSION,
            "model": model,
            "provider": provider,
            "base_url": base_url,
        },
        "harbor": {"version": HARBOR_VERSION, "commit": HARBOR_COMMIT},
        "schedule_seed": seed,
        "schedule_seed_scope": "schedule ordering only; Codex rollouts are not deterministic",
        "repetitions": repetitions,
        "n_concurrent": 1,
        "environment": environment_record(),
        "task_packages": task_packages,
        "schedule": [asdict(item) for item in schedule_list],
        "sensitive_field_redlines": [
            "environment_variables",
            "tokens",
            "cookies",
            "authorization_headers",
            "raw_model_transcripts",
        ],
    }


def write_json(path: Path, value: Any) -> None:
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8"
    )


def redact(text: str) -> str:
    redacted = re.sub(r"(?i)(authorization:\s*bearer\s+)[^\s]+", r"\1[REDACTED]", text)
    redacted = re.sub(r"\b(sk-[A-Za-z0-9_-]{12,})\b", "[REDACTED]", redacted)
    redacted = re.sub(r"(?i)(cookie:\s*)[^\r\n]+", r"\1[REDACTED]", redacted)
    return redacted


def run_command(
    command: list[str], log_path: Path, *, environment: Mapping[str, str] | None = None
) -> tuple[int, float]:
    started = datetime.now(UTC)
    completed = subprocess.run(
        command,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
        env=environment,
    )
    duration = (datetime.now(UTC) - started).total_seconds()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(redact(completed.stdout), encoding="utf-8")
    return completed.returncode, round(duration, 3)


def prepare_images(task_ids: Iterable[str]) -> dict[str, str]:
    image_digests: dict[str, str] = {}
    for task_id in task_ids:
        directory = task_dir(task_id, "zh")
        metadata = task_metadata(directory)
        image_name = metadata["environment"]["docker_image"]
        subprocess.run(
            ["docker", "build", "--tag", image_name, str(directory / "environment")], check=True
        )
        inspected = subprocess.run(
            ["docker", "image", "inspect", "--format", "{{.Id}}", image_name],
            text=True,
            stdout=subprocess.PIPE,
            check=True,
        )
        image_digests[task_id] = inspected.stdout.strip()
    return image_digests


def reward_from_result(result: dict[str, Any]) -> int | None:
    """Return the single reward from either Harbor result schema we support.

    Harbor 0.19.0 writes its CLI job aggregate to ``result.json``.  Older
    Terminal-Bench integrations instead stored a per-trial ``verifier_result``
    object.  Keeping both branches makes the trial-record writer explicit
    about the pinned Harbor behavior while preserving backwards-compatible
    parsing for a locally retained historical job.
    """
    rewards = (result.get("verifier_result") or {}).get("rewards") or {}
    if isinstance(rewards, dict):
        value = rewards.get("reward")
        if value is None and rewards:
            value = next(iter(rewards.values()))
        if value in (0, 1, 0.0, 1.0):
            return int(value)

    evals = (result.get("stats") or {}).get("evals") or {}
    if not isinstance(evals, dict) or len(evals) != 1:
        return None
    evaluation = next(iter(evals.values()))
    reward_stats = (evaluation.get("reward_stats") or {}).get("reward") or {}
    if not isinstance(reward_stats, dict) or len(reward_stats) != 1:
        return None
    value = next(iter(reward_stats))
    try:
        numeric_value = float(value)
    except (TypeError, ValueError):
        return None
    return int(numeric_value) if numeric_value in (0.0, 1.0) else None


def result_status(
    result: dict[str, Any], process_returncode: int
) -> tuple[str, str | None, str | None]:
    exception = result.get("exception_info") or {}
    message = " ".join(
        str(exception.get(key, "")) for key in ("exception_type", "exception_message")
    )
    if "timeout" in message.lower():
        return "timeout", "agent_or_verifier_timeout", message or None
    if exception:
        return "error", "harbor_exception", message or None
    stats = result.get("stats") or {}
    if stats.get("n_errored_trials"):
        evals = stats.get("evals") or {}
        exception_names = [
            name
            for evaluation in evals.values()
            for name in (evaluation.get("exception_stats") or {})
        ]
        message = ", ".join(exception_names)
        if "timeout" in message.lower():
            return "timeout", "agent_or_verifier_timeout", message or None
        return "error", "harbor_exception", message or None
    if process_returncode:
        return "error", "harbor_command_failed", None
    return "completed", None, None


def load_harbor_trial_result(jobs_dir: Path, job_name: str) -> dict[str, Any]:
    result_path = jobs_dir / job_name / "result.json"
    if not result_path.exists():
        return {}
    try:
        payload = json.loads(result_path.read_text(encoding="utf-8"))
        results = payload.get("trial_results") or []
        return results[0] if results else payload
    except (OSError, json.JSONDecodeError, IndexError):
        return {}


def codex_auth_is_configured(environment: Mapping[str, str] | None = None) -> bool:
    """Return whether a supported Codex credential source has been selected."""
    source = environment or os.environ
    if source.get("OPENAI_API_KEY") or source.get("CODEX_AUTH_JSON_PATH"):
        return True
    return source.get("CODEX_FORCE_AUTH_JSON", "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def codex_agent_environment(
    environment: Mapping[str, str] | None = None,
) -> dict[str, str]:
    """Build the Harbor subprocess environment without persisting a credential.

    Codex 0.139.0 accepts ``OPENAI_API_KEY`` reliably in the fresh agent
    process.  Harbor's auth.json upload path does not make that key available
    to this CLI version, so an explicitly requested local auth.json is read
    only in this parent process and converted to a child-process environment
    variable.  The value is never written into commands, manifests, records,
    or logs.
    """
    resolved = dict(environment or os.environ)
    api_key = resolved.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        auth_path_text = resolved.get("CODEX_AUTH_JSON_PATH")
        if auth_path_text:
            auth_path = Path(auth_path_text).expanduser()
        elif resolved.get("CODEX_FORCE_AUTH_JSON", "").strip().lower() in {
            "1",
            "true",
            "yes",
            "on",
        }:
            auth_path = Path.home() / ".codex" / "auth.json"
        else:
            raise RuntimeError("Codex authentication is not configured for Harbor")
        try:
            payload = json.loads(auth_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Cannot read Codex authentication file: {auth_path}") from exc
        api_key = payload.get("OPENAI_API_KEY", "") if isinstance(payload, dict) else ""
        if not isinstance(api_key, str) or not api_key.strip():
            raise RuntimeError(f"Codex authentication file has no OPENAI_API_KEY: {auth_path}")
        resolved["OPENAI_API_KEY"] = api_key.strip()

    # Force the Harbor Codex agent down its explicit API-key branch.  This
    # avoids depending on auth.json behavior inside a fresh task container.
    resolved.pop("CODEX_AUTH_JSON_PATH", None)
    resolved.pop("CODEX_FORCE_AUTH_JSON", None)
    return resolved


def artifact_reference(path: Path, root: Path) -> dict[str, str] | None:
    if not path.exists() or not path.is_file():
        return None
    return {"path": path.relative_to(root).as_posix(), "sha256": sha256_file(path)}


def run_experiment(args: argparse.Namespace) -> int:
    task_ids = selected_task_ids(args.tasks)
    languages = selected_languages(args.language)
    schedule = build_schedule(task_ids, languages, repetitions=args.repetitions, seed=args.seed)
    manifest = build_manifest(
        schedule,
        seed=args.seed,
        repetitions=args.repetitions,
        model=args.model,
        provider=args.provider,
        base_url=args.base_url,
    )
    if args.dry_run:
        print(json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=True))
        return 0

    if args.repetitions != 5 and not args.allow_non_v01_repetitions:
        raise ValueError(
            "v0.1 runs require --repetitions 5; pass --allow-non-v01-repetitions for diagnostics"
        )
    docker_server = docker_versions()[1]
    if not docker_server:
        raise RuntimeError("Docker Server is unavailable; run on an Ubuntu Docker host")
    if not shutil.which("harbor"):
        raise RuntimeError("Harbor is unavailable; see docs/EXECUTION_CONTRACT.md")
    if not shutil.which("codex"):
        raise RuntimeError("Codex CLI is unavailable; see docs/EXECUTION_CONTRACT.md")
    installed_harbor = command_version(["harbor", "--version"]) or ""
    if HARBOR_VERSION not in installed_harbor:
        raise RuntimeError(f"Harbor {HARBOR_VERSION} is required, found: {installed_harbor}")
    installed_codex = command_version(["codex", "--version"]) or ""
    if CODEX_VERSION not in installed_codex:
        raise RuntimeError(f"Codex CLI {CODEX_VERSION} is required, found: {installed_codex}")
    if not codex_auth_is_configured():
        raise RuntimeError(
            "Codex authentication is not configured for Harbor; set OPENAI_API_KEY, "
            "CODEX_AUTH_JSON_PATH, or CODEX_FORCE_AUTH_JSON=1"
        )
    harbor_environment = codex_agent_environment()
    harbor_environment["OPENAI_BASE_URL"] = args.base_url

    run_id = validate_run_id(args.run_id or run_id_default(args.seed))
    run_dir = RESULTS_DIR / run_id
    if run_dir.exists():
        raise FileExistsError(f"Refusing to overwrite existing run: {run_dir}")
    run_dir.mkdir(parents=True)
    jobs_dir = run_dir / "harbor-jobs"
    image_digests = prepare_images(task_ids)
    manifest = build_manifest(
        schedule,
        seed=args.seed,
        repetitions=args.repetitions,
        model=args.model,
        provider=args.provider,
        base_url=args.base_url,
        image_digests=image_digests,
    )
    manifest["run_id"] = run_id
    write_json(run_dir / "manifest.json", manifest)

    records: list[dict[str, Any]] = []
    for index, scheduled in enumerate(schedule, start=1):
        job_name = f"{index:02d}-{scheduled.key}"
        task_path = task_dir(scheduled.task_id, scheduled.language)
        command = [
            "harbor",
            "run",
            "--path",
            str(task_path),
            "--agent",
            "codex",
            "--model",
            args.model,
            "--agent-kwarg",
            f"version={CODEX_VERSION}",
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
        returncode, duration = run_command(
            command,
            run_dir / "command-logs" / f"{job_name}.log",
            environment=harbor_environment,
        )
        harbor_result = load_harbor_trial_result(jobs_dir, job_name)
        status, failure_type, timeout_reason = result_status(harbor_result, returncode)
        reward = reward_from_result(harbor_result)
        if reward is None and status == "completed":
            status, failure_type = "error", "missing_reward"
        package = manifest["task_packages"][f"{scheduled.task_id}-{scheduled.language}"]
        result_path = jobs_dir / job_name / "result.json"
        records.append(
            {
                "schema_version": "1.0",
                "trial_id": job_name,
                "logical_task_id": scheduled.task_id,
                "language": scheduled.language,
                "repetition": scheduled.repetition,
                "reward": reward,
                "status": status,
                "duration_sec": duration,
                "timeout_reason": timeout_reason,
                "failure_type": failure_type,
                "harbor_version": HARBOR_VERSION,
                "codex_cli_version": CODEX_VERSION,
                "model": args.model,
                "provider": args.provider,
                "base_url": args.base_url,
                "git_commit": command_version(["git", "rev-parse", "HEAD"]),
                "task_package_hash": package["package_hash"],
                "image_digest": package["image_digest"],
                "schedule_seed": args.seed,
                "log_ref": artifact_reference(
                    run_dir / "command-logs" / f"{job_name}.log", run_dir
                ),
                "harbor_result_ref": artifact_reference(result_path, run_dir),
            }
        )

    trials_path = run_dir / "trials.jsonl"
    with trials_path.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
    from scripts.analysis import analyze_file, write_analysis_outputs

    summary = analyze_file(
        trials_path, task_ids=task_ids, repetitions=args.repetitions, bootstrap_seed=args.seed
    )
    write_analysis_outputs(summary, run_dir)
    return 0


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="tbcn")
    commands = root.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="run or preview an immutable Harbor experiment")
    run.add_argument("--language", choices=("zh", "en", "both"), default="both")
    run.add_argument("--repetitions", type=int, default=5)
    run.add_argument("--seed", type=int, default=20260717)
    run.add_argument("--tasks", default="all", help="comma-separated IDs or all")
    run.add_argument("--dry-run", action="store_true")
    run.add_argument("--run-id")
    run.add_argument("--model", default=MODEL)
    run.add_argument("--provider", default=PROVIDER)
    run.add_argument("--base-url", default=BASE_URL)
    run.add_argument("--allow-non-v01-repetitions", action="store_true")
    return root


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.command == "run":
        try:
            return run_experiment(args)
        except (FileExistsError, RuntimeError, ValueError) as error:
            print(f"tbcn: {error}", file=sys.stderr)
            return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
