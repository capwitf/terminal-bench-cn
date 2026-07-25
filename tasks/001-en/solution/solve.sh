#!/usr/bin/env bash
set -euo pipefail
cd /work
cat >> pyproject.toml <<'EOF'

[project.optional-dependencies]
dev = ["ruff==0.6.9", "black==24.10.0", "pre-commit==4.0.1"]

[tool.ruff]
line-length = 100

[tool.ruff.lint]
select = ["E", "F", "I", "B"]

[tool.black]
line-length = 100
EOF
cat > .pre-commit-config.yaml <<'EOF'
repos:
  - repo: local
    hooks:
      - id: ruff
        name: ruff
        entry: ruff check
        language: system
        types: [python]
      - id: black
        name: black
        entry: black --check
        language: system
        types: [python]
EOF
ruff check --fix src/
black src/
pre-commit run --all-files
