#!/usr/bin/env bash
# Homunculus v2 Universal Git Pre-Commit Boundary Gate (Clean-Room Template)
# Governed by: 1. Accuracy & Truth -> 2. Efficiency -> 3. Data Safety -> 4. Speed
set -euo pipefail

CALLER_DIR="$(cd "$(dirname "$0")" && pwd)"
if [[ "$(basename "$CALLER_DIR")" == "hooks" && "$(basename "$(dirname "$CALLER_DIR")")" == ".git" ]]; then
    REPO_ROOT="$(cd "${CALLER_DIR}/../.." && pwd)"
elif REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null)"; then
    :
else
    REPO_ROOT="$(git -C "$CALLER_DIR" rev-parse --show-toplevel)"
fi

PYTHON_BIN="$(command -v python3 2>/dev/null || command -v python 2>/dev/null || true)"
if [[ -z "$PYTHON_BIN" ]]; then
    echo "[BLOCKED] Python 3.10+ is required for Homunculus v2 pre-commit boundary checks." >&2
    exit 1
fi

exec "$PYTHON_BIN" -B - "$REPO_ROOT" << 'PY'
import os
import sys
from pathlib import Path

repo = Path(sys.argv[1]).resolve()
candidates = [
    Path(os.environ.get("HOMUNCULUS_INSTALLED_ROOT", "") or (Path.home() / ".gemini" / "config" / "plugins" / "homunculus")).expanduser().resolve(),
    Path(os.environ.get("HOMUNCULUS_ROOT", "")).expanduser().resolve() if os.environ.get("HOMUNCULUS_ROOT") else None,
    repo,
    repo.parent / "Homunculus",
]
v2_root = next((c for c in candidates if c and (c / "homunculus" / "__init__.py").is_file()), None)
if v2_root is None:
    print(f"[BLOCKED] Could not locate Homunculus v2 runtime for {repo.name}. Run install.sh / install.ps1.", file=sys.stderr)
    sys.exit(1)

if str(v2_root) not in sys.path:
    sys.path.insert(0, str(v2_root))

from homunculus.safety import scan_staged

safety_cfg = os.environ.get("HOMUNCULUS_BOUNDARY_CONFIG", "").strip() or None
bnd = scan_staged(repo, safety_config=safety_cfg)
if bnd.get("exit_code", 0) != 0:
    print(f"[BLOCKED] Homunculus v2 pre-commit boundary violation in {repo.name}:", file=sys.stderr)
    for item in bnd.get("findings", []):
        print(f"  - {item}", file=sys.stderr)
    sys.exit(int(bnd.get("exit_code", 1)) or 1)
sys.exit(0)
PY
