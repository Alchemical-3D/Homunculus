#!/usr/bin/env bash
set -euo pipefail

# Homunculus Cross-Platform POSIX Installer Shim (Linux / macOS)
# Pure Python 3.10+ stdlib — 0 pip installs, 0 venvs.
# Usage: bash install.sh [--client pi|antigravity|cursor|generic] [--packs core|memory|studio|hardware|all] [--memory-root <dir>] [--inspect] [--sync-installed] [--upgrade] [--uninstall] [--dry-run] [--check]

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
PYTHON_BIN="${HOMUNCULUS_PYTHON:-$(command -v python3 || true)}"

if [[ -z "${PYTHON_BIN}" ]]; then
  echo "[ERROR] python3 (>=3.10) not found on PATH. Set HOMUNCULUS_PYTHON or install Python 3.10+." >&2
  exit 1
fi

HAS_PYTHON_FLAG=0
PRESERVE_RECORDED_PYTHON=0
for arg in "$@"; do
  case "${arg}" in
    --python|--python=*) HAS_PYTHON_FLAG=1 ;;
    --sync-installed|--inspect) PRESERVE_RECORDED_PYTHON=1 ;;
  esac
done

if [[ "${HAS_PYTHON_FLAG}" -eq 1 || ( "${PRESERVE_RECORDED_PYTHON}" -eq 1 && -z "${HOMUNCULUS_PYTHON:-}" ) ]]; then
  exec "${PYTHON_BIN}" -B "${REPO_ROOT}/scripts/install.py" "$@"
fi

exec "${PYTHON_BIN}" -B "${REPO_ROOT}/scripts/install.py" --python "${PYTHON_BIN}" "$@"
