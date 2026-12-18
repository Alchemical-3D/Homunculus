#!/usr/bin/env bash
# Homunculus v2 Universal Git Pre-Push Boundary Gate (Clean-Room Template)
# Governed by: 1. Accuracy & Truth -> 2. Efficiency -> 3. Data Safety -> 4. Speed
set -euo pipefail

CALLER_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || true)"
if [[ -z "$REPO_ROOT" ]]; then
    if [[ "$(basename "$CALLER_DIR")" == "hooks" && "$(basename "$(dirname "$CALLER_DIR")")" == ".git" ]]; then
        REPO_ROOT="$(cd "${CALLER_DIR}/../.." && pwd)"
    else
        REPO_ROOT="$(git -C "$CALLER_DIR" rev-parse --show-toplevel 2>/dev/null || pwd)"
    fi
fi

PYTHON_BIN="$(command -v python3 2>/dev/null || command -v python 2>/dev/null || true)"
if [[ -z "$PYTHON_BIN" ]]; then
    echo "[BLOCKED] Python 3.10+ is required for Homunculus v2 pre-push boundary checks." >&2
    exit 1
fi

V2_ROOT=""
for candidate in \
    "${HOMUNCULUS_INSTALLED_ROOT:-${HOME}/.gemini/config/plugins/homunculus}" \
    "${HOMUNCULUS_ROOT:-}" \
    "${REPO_ROOT}" \
    "${REPO_ROOT}/../Homunculus"
do
    if [[ -n "$candidate" && -f "${candidate}/homunculus/__init__.py" && -f "${candidate}/homunculus/safety/__main__.py" ]]; then
        V2_ROOT="$candidate"
        break
    fi
done

if [[ -z "$V2_ROOT" ]]; then
    echo "[BLOCKED] Could not locate Homunculus v2 runtime (homunculus/safety/__main__.py). Run install.sh / install.ps1." >&2
    exit 1
fi

exec env PYTHONPATH="${V2_ROOT}" "$PYTHON_BIN" -B -m homunculus.safety \
    --repo "$REPO_ROOT" \
    --push-stdin \
    --remote-name "${1:-origin}" \
    --remote-url "${2:-}"
