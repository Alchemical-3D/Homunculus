#!/usr/bin/env bash
# Homunculus v2 Non-Blocking Git Post-Worktree Hook (post-checkout / post-merge / post-rewrite)
# Silently refreshes the disposable SQLite FTS5 cache (.cache/index.db) if a v2 vault is configured.
set -uo pipefail

PYTHON_BIN="$(command -v python3 2>/dev/null || command -v python 2>/dev/null || true)"
[[ -n "$PYTHON_BIN" ]] || exit 0

V2_ROOT=""
for candidate in \
    "${HOMUNCULUS_INSTALLED_ROOT:-}" \
    "${HOME}/.pi/agent/homunculus" \
    "${HOME}/.gemini/config/plugins/homunculus"
do
    if [[ -n "$candidate" && -f "${candidate}/homunculus/__init__.py" ]]; then
        V2_ROOT="$candidate"
        break
    fi
done
[[ -n "$V2_ROOT" ]] || exit 0

REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
PYTHONPATH="${V2_ROOT}" HOMUNCULUS_INSTALLED_ROOT="${V2_ROOT}" "$PYTHON_BIN" -B - "$REPO_ROOT" << 'PY' >/dev/null 2>&1 || true
import sys
from pathlib import Path

from homunculus.memory.index import sync_fts
from homunculus.memory.store import resolve_memory_root

try:
    mem_root = resolve_memory_root(start_dir=Path(sys.argv[1]).resolve())
except ValueError:
    sys.exit(0)
if mem_root.is_dir():
    sync_fts(mem_root)
PY
exit 0
