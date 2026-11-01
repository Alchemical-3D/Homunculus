#!/usr/bin/env bash
# Homunculus Optional Setup Wrapper for Linux (Tier 1) and macOS (Tier 2).
# Note: Homunculus also supports 100% Zero-Install Drop-In mode via HOMUNCULUS_START_HERE.md
# for locked-down workstations where running setup scripts is not permitted.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_DIR="$(pwd)"
MEMORY_MODE="headless"
DRY_RUN=0
CHECK_ONLY=0

usage() {
  cat <<'EOF'
Usage: bash ./install.sh [OPTIONS]

Optional non-root workspace initializer for Homunculus (Linux & macOS).
If script execution is restricted on your workstation, skip this script and point
your AI assistant directly to HOMUNCULUS_START_HERE.md (Zero-Install Drop-In Mode).

Options:
  --workspace <dir>               Target project workspace directory (default: current directory)
  --memory-mode <headless|obsidian> Memory architecture mode (default: headless)
  --dry-run                       Print planned actions without writing files
  --check                         Verify portability and runtime readiness only
  -h, --help                      Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --workspace)
      WORKSPACE_DIR="$2"
      shift 2
      ;;
    --memory-mode)
      MEMORY_MODE="$2"
      shift 2
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    --check)
      CHECK_ONLY=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "[FAIL] Unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

PYTHON_BIN=""
if command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="python3"
elif command -v python >/dev/null 2>&1; then
  PYTHON_BIN="python"
else
  echo "[WARN] Python 3.10+ not found on PATH. Use Zero-Install Drop-In Mode via HOMUNCULUS_START_HERE.md." >&2
  exit 2
fi

if [[ "${CHECK_ONLY}" -eq 1 ]]; then
  "${PYTHON_BIN}" "${SCRIPT_DIR}/scripts/audit_portability.py" --repo "${SCRIPT_DIR}"
  "${PYTHON_BIN}" "${SCRIPT_DIR}/scripts/homunculus_paths.py" --homunculus-root "${SCRIPT_DIR}" --workspace "${WORKSPACE_DIR}" --check
  exit 0
fi

if [[ "${DRY_RUN}" -eq 1 ]]; then
  echo "[DRY-RUN] Would initialize Homunculus in workspace: ${WORKSPACE_DIR} (memory_mode=${MEMORY_MODE})"
  "${PYTHON_BIN}" "${SCRIPT_DIR}/scripts/homunculus_paths.py" --homunculus-root "${SCRIPT_DIR}" --workspace "${WORKSPACE_DIR}" --check
  exit 0
fi

mkdir -p "${WORKSPACE_DIR}"
"${PYTHON_BIN}" "${SCRIPT_DIR}/scripts/audit_portability.py" --repo "${SCRIPT_DIR}"
"${PYTHON_BIN}" "${SCRIPT_DIR}/scripts/homunculus_paths.py" \
  --homunculus-root "${SCRIPT_DIR}" \
  --workspace "${WORKSPACE_DIR}" \
  --init-config \
  --memory-mode "${MEMORY_MODE}" \
  --check
