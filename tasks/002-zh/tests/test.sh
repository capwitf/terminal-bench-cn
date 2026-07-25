#!/usr/bin/env bash
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
exec > >(tee -a /logs/verifier/verifier.log) 2>&1
trap 'status=$?; if [ "$status" -ne 0 ]; then echo 0 > /logs/verifier/reward.txt; fi; exit "$status"' EXIT
set -euo pipefail
cd /work
python - <<'PY'
from pathlib import Path
path = Path("src/lib/handlers.py")
assert not path.read_bytes().startswith(b"\xef\xbb\xbf")
PY
PYTHONPATH=src python -c "from lib.handlers import handle; assert handle('ping') == 'pong'; assert handle('other') == 'unknown'"
if grep -En '# *coding: *utf-8' src/lib/handlers.py; then
  echo "encoding declaration is not a BOM fix"
  exit 1
fi
echo 1 > /logs/verifier/reward.txt
