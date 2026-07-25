from scripts.analysis import analyze_records, write_analysis_outputs


def _records(*, failed_zh: bool = False, timeout: bool = False) -> list[dict]:
    records = []
    for task_id in ("001", "002", "003", "004", "005"):
        for language in ("zh", "en"):
            for repetition in range(1, 6):
                status = (
                    "timeout"
                    if timeout and task_id == "001" and language == "zh" and repetition == 1
                    else "completed"
                )
                reward = (
                    None
                    if status == "timeout"
                    else int(not (failed_zh and task_id == "001" and language == "zh"))
                )
                records.append(
                    {
                        "trial_id": f"{task_id}-{language}-{repetition}",
                        "logical_task_id": task_id,
                        "language": language,
                        "repetition": repetition,
                        "reward": reward,
                        "status": status,
                        "duration_sec": 1.5,
                        "failure_type": (
                            "unclassified"
                            if reward == 0
                            else ("agent_or_verifier_timeout" if status == "timeout" else None)
                        ),
                    }
                )
    return records


def test_full_success_summary_is_complete_and_byte_stable() -> None:
    first = analyze_records(_records(), bootstrap_draws=100, bootstrap_seed=7)
    second = analyze_records(_records(), bootstrap_draws=100, bootstrap_seed=7)

    assert first == second
    assert first["completeness"]["status"] == "complete"
    assert first["metrics"]["macro_delta_zh_minus_en"] == 0
    assert first["metrics"]["overall_micro_pass_rate"] == 1


def test_single_language_failure_and_timeout_are_reported() -> None:
    failed = analyze_records(_records(failed_zh=True), bootstrap_draws=20)
    timed_out = analyze_records(_records(timeout=True), bootstrap_draws=20)

    assert failed["per_task"][0]["delta_zh_minus_en"] == -1
    assert failed["failure_type_frequency"]["unclassified"] == 5
    assert timed_out["completeness"]["status"] == "incomplete"
    assert timed_out["timeout_count"] == 1


def test_missing_trial_is_incomplete_without_imputing_zero() -> None:
    records = _records()
    records.pop()

    summary = analyze_records(records, bootstrap_draws=20)

    assert summary["completeness"]["status"] == "incomplete"
    assert len(summary["completeness"]["missing_trials"]) == 1
    assert summary["metrics"]["overall_micro_pass_rate"] is None


def test_synthetic_input_is_explicitly_marked_in_the_summary() -> None:
    records = _records()
    records[0]["is_synthetic"] = True

    summary = analyze_records(records, bootstrap_draws=20)

    assert summary["provenance"]["synthetic_record_count"] == 1


def test_output_files_are_byte_stable_for_the_same_input(tmp_path) -> None:
    summary = analyze_records(_records(), bootstrap_draws=20, bootstrap_seed=11)
    first = tmp_path / "first"
    second = tmp_path / "second"

    write_analysis_outputs(summary, first)
    write_analysis_outputs(summary, second)

    assert {path.name: path.read_bytes() for path in first.iterdir()} == {
        path.name: path.read_bytes() for path in second.iterdir()
    }
