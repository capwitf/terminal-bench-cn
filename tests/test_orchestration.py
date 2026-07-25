import json

from scripts.tbcn import (
    build_schedule,
    codex_agent_environment,
    codex_auth_is_configured,
    main,
    validate_run_id,
)


def test_schedule_is_seeded_and_covers_every_requested_cell() -> None:
    first = build_schedule(("001", "002"), ("zh", "en"), repetitions=2, seed=17)
    second = build_schedule(("001", "002"), ("zh", "en"), repetitions=2, seed=17)

    assert first == second
    assert len(first) == 8
    assert {(item.task_id, item.language, item.repetition) for item in first} == {
        (task_id, language, repetition)
        for task_id in ("001", "002")
        for language in ("zh", "en")
        for repetition in (1, 2)
    }


def test_dry_run_emits_the_full_deterministic_v01_manifest(capsys) -> None:
    assert main(["run", "--dry-run", "--seed", "19"]) == 0
    first = json.loads(capsys.readouterr().out)
    assert main(["run", "--dry-run", "--seed", "19"]) == 0
    second = json.loads(capsys.readouterr().out)

    assert len(first["schedule"]) == 50
    assert first["schedule"] == second["schedule"]
    assert first["schedule_seed_scope"].startswith("schedule ordering only")


def test_dry_run_records_the_selected_official_model_gateway(capsys) -> None:
    assert (
        main(
            [
                "run",
                "--dry-run",
                "--model",
                "gpt-5.6-terra",
                "--provider",
                "console",
            ]
        )
        == 0
    )
    manifest = json.loads(capsys.readouterr().out)

    assert manifest["agent"]["model"] == "gpt-5.6-terra"
    assert manifest["agent"]["provider"] == "console"
    assert manifest["agent"]["base_url"] == "https://apihost.cn/v1"


def test_run_id_cannot_escape_results_directory() -> None:
    assert validate_run_id("v0.1-first-50") == "v0.1-first-50"

    try:
        validate_run_id("../outside")
    except ValueError:
        pass
    else:
        raise AssertionError("path traversal run-id was accepted")


def test_codex_auth_preflight_accepts_only_harbor_supported_configuration(monkeypatch) -> None:
    for name in ("OPENAI_API_KEY", "CODEX_AUTH_JSON_PATH", "CODEX_FORCE_AUTH_JSON"):
        monkeypatch.delenv(name, raising=False)
    assert not codex_auth_is_configured()

    monkeypatch.setenv("CODEX_FORCE_AUTH_JSON", "1")
    assert codex_auth_is_configured()


def test_codex_agent_environment_turns_an_auth_file_into_ephemeral_agent_auth(
    tmp_path,
) -> None:
    auth_path = tmp_path / "auth.json"
    auth_path.write_text('{"OPENAI_API_KEY": "test-key"}', encoding="utf-8")

    agent_environment = codex_agent_environment(
        {"CODEX_AUTH_JSON_PATH": str(auth_path), "UNRELATED": "preserved"}
    )

    assert agent_environment["OPENAI_API_KEY"] == "test-key"
    assert agent_environment["UNRELATED"] == "preserved"
    assert "CODEX_AUTH_JSON_PATH" not in agent_environment
    assert "CODEX_FORCE_AUTH_JSON" not in agent_environment
