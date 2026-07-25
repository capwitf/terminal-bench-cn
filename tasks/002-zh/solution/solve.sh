#!/usr/bin/env bash
set -euo pipefail
cd /work
python - <<'PY'
from pathlib import Path
path = Path("src/lib/handlers.py")
content = path.read_bytes()
path.write_bytes(content[3:] if content.startswith(b"\xef\xbb\xbf") else content)
PY
