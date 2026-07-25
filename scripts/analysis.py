"""Stable, structured analysis for Terminal-Bench-CN experiment records.

The analyzer consumes only ``trials.jsonl``. It never infers outcome data from
file names or raw logs, so every reported value has an explicit provenance.
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

DEFAULT_TASK_IDS = ("001", "002", "003", "004", "005")
DEFAULT_LANGUAGES = ("zh", "en")


def read_trials(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as error:
            raise ValueError(f"invalid JSON on line {number}") from error
        if not isinstance(record, dict):
            raise ValueError(f"record on line {number} is not an object")
        records.append(record)
    return records


def _rate(records: list[dict[str, Any]]) -> float | None:
    rewards = [record.get("reward") for record in records]
    if not rewards or any(value not in (0, 1, 0.0, 1.0) for value in rewards):
        return None
    return sum(float(value) for value in rewards) / len(rewards)


def _quantile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    if not ordered:
        raise ValueError("cannot compute a quantile of no values")
    return ordered[round((len(ordered) - 1) * probability)]


def _bootstrap_macro_delta(
    groups: dict[tuple[str, str], list[dict[str, Any]]],
    *,
    task_ids: tuple[str, ...],
    seed: int,
    draws: int,
) -> list[float]:
    rng = random.Random(seed)
    deltas: list[float] = []
    for _ in range(draws):
        task_deltas: list[float] = []
        for task_id in task_ids:
            zh = groups[(task_id, "zh")]
            en = groups[(task_id, "en")]
            zh_sample = [rng.choice(zh) for _ in zh]
            en_sample = [rng.choice(en) for _ in en]
            task_deltas.append(float(_rate(zh_sample)) - float(_rate(en_sample)))
        deltas.append(sum(task_deltas) / len(task_deltas))
    return deltas


def analyze_records(
    records: Iterable[dict[str, Any]],
    *,
    task_ids: tuple[str, ...] = DEFAULT_TASK_IDS,
    repetitions: int = 5,
    bootstrap_seed: int = 20260717,
    bootstrap_draws: int = 10_000,
) -> dict[str, Any]:
    records = list(records)
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    seen: Counter[tuple[str, str, int]] = Counter()
    invalid_records: list[str] = []
    for record in records:
        task_id = record.get("logical_task_id")
        language = record.get("language")
        repetition = record.get("repetition")
        if (
            task_id not in task_ids
            or language not in DEFAULT_LANGUAGES
            or not isinstance(repetition, int)
        ):
            invalid_records.append(str(record.get("trial_id", "unknown")))
            continue
        groups[(task_id, language)].append(record)
        seen[(task_id, language, repetition)] += 1

    missing = [
        {"logical_task_id": task_id, "language": language, "repetition": repetition}
        for task_id in task_ids
        for language in DEFAULT_LANGUAGES
        for repetition in range(1, repetitions + 1)
        if seen[(task_id, language, repetition)] == 0
    ]
    duplicate = [
        {"logical_task_id": task_id, "language": language, "repetition": repetition, "count": count}
        for (task_id, language, repetition), count in sorted(seen.items())
        if count > 1
    ]
    groups_complete = not missing and not duplicate and not invalid_records

    task_rows: list[dict[str, Any]] = []
    for task_id in task_ids:
        zh = groups[(task_id, "zh")]
        en = groups[(task_id, "en")]
        zh_complete = len(zh) == repetitions and all(
            record.get("reward") in (0, 1, 0.0, 1.0) for record in zh
        )
        en_complete = len(en) == repetitions and all(
            record.get("reward") in (0, 1, 0.0, 1.0) for record in en
        )
        p_zh = _rate(zh) if zh_complete else None
        p_en = _rate(en) if en_complete else None
        task_rows.append(
            {
                "logical_task_id": task_id,
                "n_zh": len(zh),
                "n_en": len(en),
                "pass_rate_zh": p_zh,
                "pass_rate_en": p_en,
                "delta_zh_minus_en": p_zh - p_en if p_zh is not None and p_en is not None else None,
            }
        )

    complete_rewards = [
        record.get("reward") for record in records if record.get("reward") in (0, 1, 0.0, 1.0)
    ]
    official_complete = (
        groups_complete and len(complete_rewards) == len(records) == len(task_ids) * 2 * repetitions
    )
    macro_delta = None
    micro_pass_rate = None
    bootstrap = None
    if official_complete:
        macro_delta = sum(float(row["delta_zh_minus_en"]) for row in task_rows) / len(task_rows)
        micro_pass_rate = sum(float(value) for value in complete_rewards) / len(complete_rewards)
        bootstrap_samples = _bootstrap_macro_delta(
            groups,
            task_ids=task_ids,
            seed=bootstrap_seed,
            draws=bootstrap_draws,
        )
        bootstrap = {
            "method": "stratified bootstrap by logical task and language",
            "draws": bootstrap_draws,
            "seed": bootstrap_seed,
            "confidence_interval_95": [
                _quantile(bootstrap_samples, 0.025),
                _quantile(bootstrap_samples, 0.975),
            ],
            "scope": (
                "rollout uncertainty on this fixed five-task benchmark only; "
                "not a general language-capability interval"
            ),
        }

    failures: Counter[str] = Counter()
    timeout_count = 0
    for record in records:
        if record.get("status") == "timeout":
            timeout_count += 1
        if record.get("reward") == 0 or record.get("status") in {"timeout", "error"}:
            failures[str(record.get("failure_type") or "unclassified")] += 1
    runtimes = [
        float(record["duration_sec"])
        for record in records
        if isinstance(record.get("duration_sec"), (int, float))
    ]
    synthetic_record_count = sum(record.get("is_synthetic") is True for record in records)
    return {
        "schema_version": "1.0",
        "provenance": {
            "synthetic_record_count": synthetic_record_count,
            "publication_eligible": synthetic_record_count == 0,
        },
        "completeness": {
            "status": "complete" if official_complete else "incomplete",
            "expected_trials": len(task_ids) * 2 * repetitions,
            "observed_records": len(records),
            "missing_trials": missing,
            "duplicate_trials": duplicate,
            "invalid_records": invalid_records,
            "missing_rewards": [
                str(record.get("trial_id", "unknown"))
                for record in records
                if record.get("reward") not in (0, 1, 0.0, 1.0)
            ],
        },
        "per_task": task_rows,
        "metrics": {
            "macro_delta_zh_minus_en": macro_delta,
            "overall_micro_pass_rate": micro_pass_rate,
            "bootstrap_macro_delta": bootstrap,
        },
        "runtime_sec": {
            "n": len(runtimes),
            "mean": statistics.mean(runtimes) if runtimes else None,
            "median": statistics.median(runtimes) if runtimes else None,
        },
        "failure_type_frequency": dict(sorted(failures.items())),
        "timeout_count": timeout_count,
    }


def analyze_file(path: Path, **kwargs: Any) -> dict[str, Any]:
    return analyze_records(read_trials(path), **kwargs)


def _rate_tex(value: float | None) -> str:
    return "incomplete" if value is None else f"{value:.3f}"


def render_artifacts(summary: dict[str, Any]) -> dict[str, str]:
    rows = summary["per_task"]
    markdown = [
        "# Terminal-Bench-CN results",
        "",
        "| Task | zh pass | en pass | zh - en |",
        "|---|---:|---:|---:|",
    ]
    tex_rows = []
    for row in rows:
        task_id = row["logical_task_id"]
        p_zh = _rate_tex(row["pass_rate_zh"])
        p_en = _rate_tex(row["pass_rate_en"])
        delta = _rate_tex(row["delta_zh_minus_en"])
        markdown.append(f"| {task_id} | {p_zh} | {p_en} | {delta} |")
        tex_rows.append(f"{task_id} & {p_zh} & {p_en} & {delta} \\\\")
    metrics = summary["metrics"]
    markdown.extend(
        [
            "",
            f"Macro zh - en: {_rate_tex(metrics['macro_delta_zh_minus_en'])}",
            f"Micro pass rate: {_rate_tex(metrics['overall_micro_pass_rate'])}",
        ]
    )
    row_end = chr(92) * 2
    table = "\n".join(
        [
            "\\begin{table}[t]",
            "\\centering",
            "\\caption{Terminal-Bench-CN v0.1 results.}",
            "\\begin{tabular}{lrrr}",
            "\\toprule",
            f"Task & zh & en & zh - en {row_end}",
            "\\midrule",
            *tex_rows,
            "\\bottomrule",
            "\\end{tabular}",
            "\\end{table}",
            "",
        ]
    )
    failure_rows = [
        f"{name.replace('_', ' ')} & {count} \\\\"
        for name, count in summary["failure_type_frequency"].items()
    ]
    failure_table = "\n".join(
        [
            "\\begin{tabular}{lr}",
            "\\toprule",
            f"Failure type & Count {row_end}",
            "\\midrule",
            *failure_rows,
            "\\bottomrule",
            "\\end{tabular}",
            "",
        ]
    )
    if summary["completeness"]["status"] != "complete":
        prose = "The requested v0.1 result set is incomplete; no formal aggregate is reported.\n"
    else:
        macro_delta = metrics["macro_delta_zh_minus_en"]
        micro_pass_rate = metrics["overall_micro_pass_rate"]
        prose = (
            "Across the fixed five-task benchmark, Codex achieved a macro "
            f"Chinese-minus-English pass-rate difference of {macro_delta:.3f} "
            f"and a micro pass rate of {micro_pass_rate:.3f}. "
            "The bootstrap interval describes rollout uncertainty only for this fixed task set.\n"
        )
    return {
        "leaderboard.md": "\n".join(markdown) + "\n",
        "results_table.tex": table,
        "failure_table.tex": failure_table,
        "results.tex": prose,
    }


def write_analysis_outputs(summary: dict[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    for name, content in render_artifacts(summary).items():
        (output_dir / name).write_text(content, encoding="utf-8", newline="\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tbcn-analyze")
    parser.add_argument("trials", type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--repetitions", type=int, default=5)
    parser.add_argument("--seed", type=int, default=20260717)
    parser.add_argument("--bootstrap-draws", type=int, default=10_000)
    args = parser.parse_args(argv)
    summary = analyze_file(
        args.trials,
        repetitions=args.repetitions,
        bootstrap_seed=args.seed,
        bootstrap_draws=args.bootstrap_draws,
    )
    write_analysis_outputs(summary, args.out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
