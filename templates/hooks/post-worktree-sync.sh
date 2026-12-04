#!/usr/bin/env bash
# Homunculus v2 Non-Blocking Git Post-Worktree Hook (post-checkout / post-merge / post-rewrite)
# Silently refreshes the disposable SQLite FTS5 cache (.cache/memory_fts.db) if a vault is configured.
set -uo pipefail

PYTHON_BIN="$(command -v python3 2>/dev/null || command -v python 2>/dev/null || true)"
[[ -n "$PYTHON_BIN" ]] || exit 0

V2_ROOT="${HOMUNCULUS_INSTALLED_ROOT:-${HOME}/.gemini/config/plugins/homunculus}"
[[ -f "${V2_ROOT}/homunculus/__init__.py" ]] || exit 0

REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
PYTHONPATH="${V2_ROOT}" "$PYTHON_BIN" -B - "$REPO_ROOT" << 'PY' >/dev/null 2>&1 || true
import sys
from pathlib import Path

from homunculus.config import resolve_memory_root
from homunculus.memory.fts_index import MemoryIndex

mem_root = resolve_memory_root(Path(sys.argv[1]).resolve())
if mem_root and mem_root.is_dir():
    MemoryIndex(mem_root).sync()
PY
exit 0
