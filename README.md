# Terminal-Bench-CN

Terminal-Bench-CN v0.1 is a five-task bilingual coding-agent benchmark built as 10 Harbor 0.19.0 task packages. Each logical task has one Chinese and one English instruction over the same image, verifier, oracle solution, timeout, resources, and network policy.

The authoritative packages are:

| Logical task | Chinese | English | Domain |
|---|---|---|---|
| 001 | tasks/001-zh | tasks/001-en | offline Python tooling |
| 002 | tasks/002-zh | tasks/002-en | UTF-8 BOM repair |
| 003 | tasks/003-zh | tasks/003-en | ESLint 9 flat config |
| 004 | tasks/004-zh | tasks/004-en | Django soft deletion |
| 005 | tasks/005-zh | tasks/005-en | pnpm workspace and Turbo |

The execution contract, pinned Harbor commit, exact CLI/model values, Docker host requirements, data redaction rules, and commands are in docs/EXECUTION_CONTRACT.md. The old tasks/001 through tasks/005 layout and harbor_tasks staging directory are retired and never used by tbcn or CI.

## Local checks

Install with Python 3.12:

  uv sync --locked --extra dev

Validate structure and paired invariants:

  python -m scripts.check_tasks tasks

Preview the deterministic 50-cell schedule without Harbor or model calls:

  python -m scripts.tbcn run --dry-run --language both --repetitions 5 --seed 20260717

On an Ubuntu Docker host, run the no-model Harbor checks:

  python -m scripts.harbor_verify

Run the v0.1 evaluation after Codex login and host preflight:

  tbcn run --language both --repetitions 5 --seed 20260717 --run-id v0.1-first-50

Every real run creates a non-overwritable results/<run-id>/ directory. The analysis command consumes only its trials.jsonl:

  python -m scripts.analysis results/<run-id>/trials.jsonl --out-dir results/<run-id>

The analyzer reports per-language task pass rates, macro Chinese-minus-English difference, micro pass rate, runtime and failure counts, and a stratified bootstrap interval scoped only to this fixed five-task benchmark.

## License

Apache-2.0. Task instructions and task packages are released with the repository.
