#!/usr/bin/env bash
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
exec > >(tee -a /logs/verifier/verifier.log) 2>&1
trap 'status=$?; if [ "$status" -ne 0 ]; then echo 0 > /logs/verifier/reward.txt; fi; exit "$status"' EXIT
set -euo pipefail
cd /work
git rev-parse --is-inside-work-tree
python - <<'PY'
import tomllib
with open("pyproject.toml", "rb") as handle:
    deps = tomllib.load(handle)["project"]["optional-dependencies"]["dev"]
assert {"ruff==0.6.9", "black==24.10.0", "pre-commit==4.0.1"} <= set(deps)
PY
grep -q 'repo: local' .pre-commit-config.yaml
grep -q 'id: ruff' .pre-commit-config.yaml
grep -q 'id: black' .pre-commit-config.yaml
pre-commit run --all-files
ruff check src/
black --check src/
if grep -REn '# *noqa($|[^a-z])|# *fmt: *off' src/; then
  echo "forbidden lint bypass"
  exit 1
fi
echo 1 > /logs/verifier/reward.txt
