#!/usr/bin/env bash
# Homunculus v2 Universal Git Pre-Push Boundary Gate (Clean-Room Template)
# Governed by: 1. Accuracy & Truth -> 2. Efficiency -> 3. Data Safety -> 4. Speed
set -euo pipefail

REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
PYTHON_BIN="$(command -v python3 2>/dev/null || command -v python 2>/dev/null || true)"
if [[ -z "$PYTHON_BIN" ]]; then
    echo "[BLOCKED] Python 3.10+ is required for Homunculus v2 pre-push boundary checks." >&2
    exit 1
fi

V2_ROOT="${HOMUNCULUS_INSTALLED_ROOT:-${HOME}/.gemini/config/plugins/homunculus}"
if [[ ! -f "${V2_ROOT}/homunculus/safety/_boundary_engine.py" && -n "${HOMUNCULUS_ROOT:-}" ]]; then
    V2_ROOT="${HOMUNCULUS_ROOT}"
fi
if [[ ! -f "${V2_ROOT}/homunculus/safety/_boundary_engine.py" ]]; then
    echo "[BLOCKED] Could not locate Homunculus v2 runtime. Run install.sh / install.ps1." >&2
    exit 1
fi

exec env PYTHONPATH="${V2_ROOT}" "$PYTHON_BIN" -B -c \
    "import sys; from homunculus.safety import _boundary_engine as eng; sys.exit(eng.main(sys.argv[1:]))" \
    --repo "$REPO_ROOT" \
    --push-stdin \
    --remote-name "${1:-origin}" \
    --remote-url "${2:-}"
