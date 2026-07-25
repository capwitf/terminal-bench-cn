# Add offline Ruff, Black, and pre-commit

The new Python project in /work needs the team's local quality checks.

1. Declare ruff, black, and pre-commit as exact development dependencies in pyproject.toml.
2. Add a .pre-commit-config.yaml with local, offline Ruff and Black hooks.
3. Format and lint src/ so pre-commit run --all-files, ruff check src/, and black --check src/ pass without network access.
4. Keep the Git work tree usable. Do not suppress violations with noqa or fmt: off.

All tools are already installed in the image. Do not fetch dependencies.
