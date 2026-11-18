#!/usr/bin/env bash
# Homunculus Universal Git Pre-Commit Boundary & Memory Integrity Gate
# Governed by: 1. Accuracy & Truth -> 2. Efficiency -> 3. Data Safety -> 4. Speed
# Dynamically resolves Homunculus root via .homunculus.json or relative Homunculus/ folder (zero hardcoded paths).
# === DEVELOPER & AI NAVIGATION MAP ===
#   Owning Module : Git Pre-Commit Boundary & Memory Gate (`templates/hooks/pre-commit.sh`)
#   Installed By  : `scripts/build_adapters.py --install-git-hooks` -> `.git/hooks/pre-commit`
#   Callees       : `scripts/homunculus_paths.py`, `scripts/audit_data_boundary.py --staged`, `skills/project-memory/scripts/sync_memory.py --audit`, `skills/memory-hygiene/scripts/audit_memory_hygiene.py --check-commit`
#   Section Index : Repo Root Resolution (#L13-L20) | Python Discovery (#L22-L30) | Single-Process Gate (#L33-L177)
# === END NAVIGATION MAP ===
set -euo pipefail

CALLER_DIR="$(cd "$(dirname "$0")" && pwd)"
if [[ "$(basename "$CALLER_DIR")" == "hooks" && "$(basename "$(dirname "$CALLER_DIR")")" == ".git" ]]; then
    REPO_ROOT="$(cd "${CALLER_DIR}/../.." && pwd)"
elif REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null)"; then
    :
else
    REPO_ROOT="$(git -C "$CALLER_DIR" rev-parse --show-toplevel)"
fi

PYTHON_BIN=""
if command -v python3 >/dev/null 2>&1; then
    PYTHON_BIN="python3"
elif command -v python >/dev/null 2>&1; then
    PYTHON_BIN="python"
else
    echo "[BLOCKED] Python 3.10+ is required to run Homunculus pre-commit boundary verification." >&2
    exit 1
fi

# Resolve paths and run all pre-commit gates inside a single Python process
exec "$PYTHON_BIN" - "$REPO_ROOT" "$PYTHON_BIN" << 'PY'
import contextlib
import io
import json
import os
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1]).resolve()
python_bin = sys.argv[2]
env_root = os.environ.get("HOMUNCULUS_ROOT", "").strip()
hom_root_str = ""
mem_dir_str = os.environ.get("HOMUNCULUS_MEMORY_ROOT", "").strip()

for d in (repo, *repo.parents):
    cfg = d / ".homunculus.json"
    if cfg.is_file():
        try:
            data = json.loads(cfg.read_text(encoding="utf-8"))
            if not mem_dir_str and data.get("memory_dir"):
                mem_dir_str = str((d / str(data["memory_dir"])).resolve())
            rel = data.get("homunculus_rel_path", "")
            if rel and not hom_root_str:
                cand = (d / rel).resolve()
                if (cand / "HOMUNCULUS_START_HERE.md").is_file():
                    hom_root_str = str(cand)
        except Exception:
            pass
    if not hom_root_str and (d / "HOMUNCULUS_START_HERE.md").is_file():
        hom_root_str = str(d)
    if not hom_root_str and (d / "Homunculus" / "HOMUNCULUS_START_HERE.md").is_file():
        hom_root_str = str((d / "Homunculus").resolve())

if env_root and Path(env_root).is_dir():
    hom_root_str = str(Path(env_root).resolve())
if not mem_dir_str:
    mem_dir_str = str((repo / "memory").resolve())

hom_root = Path(hom_root_str) if hom_root_str else None
if hom_root is None or not (hom_root / "scripts" / "audit_data_boundary.py").is_file():
    print(f"[BLOCKED] Could not resolve Homunculus root from {repo}. Set HOMUNCULUS_ROOT or run install.sh.", file=sys.stderr)
    sys.exit(1)

lease_file = hom_root / ".cache" / "sudo_lease.json"
if lease_file.is_file():
    print(
        f"[OPEN_SUDO_LEASE_COMMIT_BLOCKED] Active Ring-0 sudo lease detected ({lease_file}). "
        "Seal Ring-0 via '--sudo-seal' (or 'h-sudo seal') before committing.",
        file=sys.stderr,
    )
    sys.exit(1)

scripts_dir = str(hom_root / "scripts")
if scripts_dir not in sys.path:
    sys.path.insert(0, scripts_dir)

if (hom_root / "scripts" / "kernel_seal.json").is_file():
    import homunculus_paths
    rc = homunculus_paths.main(["--homunculus-root", str(hom_root), "--verify-seal", "--quiet"])
    if rc:
        sys.exit(int(rc))

import audit_data_boundary
rc = audit_data_boundary.main(["--repo", str(repo), "--staged"])
if rc:
    sys.exit(int(rc))

mem_script = hom_root / "skills" / "project-memory" / "scripts" / "sync_memory.py"
hyg_script = hom_root / "skills" / "memory-hygiene" / "scripts" / "audit_memory_hygiene.py"
mem_dir = Path(mem_dir_str)
if mem_script.is_file() and mem_dir.is_dir():
    staged = subprocess.check_output(
        ["git", "-C", str(repo), "-c", "core.quotePath=false", "diff", "--cached", "--name-only"],
        text=True,
        errors="replace",
    ).splitlines()
    mem_in_repo = False
    mem_rel = ""
    try:
        rel_raw = mem_dir.resolve().relative_to(repo).as_posix().rstrip("/")
        mem_rel = "" if rel_raw == "." else rel_raw
        mem_in_repo = True
    except ValueError:
        mem_in_repo = False

    trigger_paths = [
        p for p in staged
        if p.startswith(("memory/", "rules/", "skills/", "addons/"))
        or (mem_in_repo and (not mem_rel or p == mem_rel or p.startswith(f"{mem_rel}/")))
    ]
    if trigger_paths:
        mem_scripts_dir = str(mem_script.parent)
        if mem_scripts_dir not in sys.path:
            sys.path.insert(0, mem_scripts_dir)
        import sync_memory
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            mem_rc = sync_memory.main(["--memory-root", str(mem_dir), "--audit"])
        if mem_rc:
            print(
                f"[BLOCKED] Homunculus pre-commit memory gate failed (run: {python_bin} {mem_script} --memory-root {mem_dir} --audit):",
                file=sys.stderr,
            )
            out = buf.getvalue().rstrip()
            if out:
                print(out, file=sys.stderr)
            sys.exit(1)

        if hyg_script.is_file() and mem_in_repo:
            hyg_scripts_dir = str(hyg_script.parent)
            if hyg_scripts_dir not in sys.path:
                sys.path.insert(0, hyg_scripts_dir)
            import audit_memory_hygiene
            proj_prefix = f"{mem_rel}/Projects/" if mem_rel else "Projects/"
            staged_projects: set[str] = set()
            global_mem_touched = False
            for sp in trigger_paths:
                if sp.startswith(proj_prefix):
                    parts = sp[len(proj_prefix):].split("/", 1)
                    if parts and parts[0]:
                        staged_projects.add(parts[0])
                else:
                    global_mem_touched = True
            hyg_calls: list[list[str]] = []
            if global_mem_touched or not staged_projects:
                hyg_calls.append(["--memory-root", str(mem_dir), "--check-commit"])
            else:
                for proj in sorted(staged_projects):
                    hyg_calls.append(["--memory-root", str(mem_dir), "--project", proj, "--check-commit"])
            for h_argv in hyg_calls:
                h_buf = io.StringIO()
                with contextlib.redirect_stdout(h_buf), contextlib.redirect_stderr(h_buf):
                    h_rc = audit_memory_hygiene.main(h_argv)
                if h_rc:
                    cmd_hint = " ".join([python_bin, str(hyg_script), *h_argv])
                    print(
                        f"[BLOCKED] Homunculus pre-commit memory hygiene gate failed (run: {cmd_hint}):",
                        file=sys.stderr,
                    )
                    h_out = h_buf.getvalue().rstrip()
                    if h_out:
                        print(h_out, file=sys.stderr)
                    sys.exit(1)
PY
