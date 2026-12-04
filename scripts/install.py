#!/usr/bin/env python3
"""Cross-OS pure-stdlib installer for Homunculus v2.

Installs Homunculus as a self-contained, read-only (0444) plugin/package copy
while leaving the Git source repository and <memory_root>/ 100% writable.
Supports Antigravity, Claude Code, Cursor, and Generic (AGENTS.md) layouts.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from homunculus import PACKAGE_NAME, __version__
from homunculus.config import MANIFEST_FILENAME, PACK_SKILLS, parse_packs


def _default_plugin_dir(client: str, *, home: Path | None = None) -> Path:
    base_home = (home or Path.home()).expanduser().resolve()
    if client == "antigravity":
        return base_home / ".gemini" / "config" / "plugins" / PACKAGE_NAME
    if client == "claude":
        return base_home / ".claude" / "plugins" / PACKAGE_NAME
    if client == "cursor":
        return base_home / ".cursor" / PACKAGE_NAME
    return base_home / ".local" / "share" / PACKAGE_NAME


def _probe_repo_git(repo_root: Path) -> dict[str, Any]:
    """Read-only git provenance check (works cleanly on both git clones and release archives)."""
    if not (repo_root / ".git").exists():
        return {
            "install_method": "archive",
            "git_sha": None,
            "git_branch": None,
            "worktree_dirty": False,
            "dirty_files": [],
        }

    def _run_git(*args: str) -> str | None:
        try:
            proc = subprocess.run(
                ["git", "-C", str(repo_root), *args],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            if proc.returncode == 0:
                return proc.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            pass
        return None

    sha = _run_git("rev-parse", "--short=12", "HEAD")
    branch = _run_git("rev-parse", "--abbrev-ref", "HEAD")
    status_raw = _run_git("status", "--porcelain")
    dirty_files = [line.strip() for line in (status_raw or "").splitlines() if line.strip()]
    return {
        "install_method": "git" if sha else "archive",
        "git_sha": sha,
        "git_branch": branch,
        "worktree_dirty": bool(dirty_files),
        "dirty_files": dirty_files,
    }


def _is_homunculus_owned_dir(path: Path) -> bool:
    """Return True only when path contains a genuine Homunculus manifest or plugin.json."""
    if not path.is_dir() or path.is_symlink():
        return False
    mp = path / MANIFEST_FILENAME
    if mp.is_file() and not mp.is_symlink():
        try:
            data = json.loads(mp.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("package") == PACKAGE_NAME:
                return True
        except (OSError, json.JSONDecodeError):
            pass
    pj = path / "plugin.json"
    if pj.is_file() and not pj.is_symlink():
        try:
            data = json.loads(pj.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("name") == PACKAGE_NAME:
                return True
        except (OSError, json.JSONDecodeError):
            pass
    return False


def _make_writable_recursive(path: Path) -> None:
    """Clear read-only bits recursively (Linux/macOS/Windows NTFS safe)."""
    if not path.exists():
        return
    for root, dirs, files in os.walk(path):
        root_p = Path(root)
        for item in (root_p, *(root_p / d for d in dirs)):
            try:
                os.chmod(item, item.stat().st_mode | stat.S_IWUSR | stat.S_IRUSR | stat.S_IXUSR)
            except OSError:
                pass
        for name in files:
            fp = root_p / name
            try:
                os.chmod(fp, fp.stat().st_mode | stat.S_IWUSR | stat.S_IRUSR)
            except OSError:
                pass


def _rmtree_safe(path: Path) -> None:
    if not path.exists() and not path.is_symlink():
        return
    if path.is_symlink() or path.is_file():
        try:
            os.chmod(path, stat.S_IWUSR | stat.S_IRUSR)
        except OSError:
            pass
        path.unlink()
        return
    _make_writable_recursive(path)
    shutil.rmtree(path)


def _lock_readonly_recursive(path: Path) -> None:
    """Apply 0444 (or 0555 for executable scripts) to installed runtime files only."""
    for root, _dirs, files in os.walk(path):
        root_p = Path(root)
        for name in files:
            fp = root_p / name
            if fp.is_symlink():
                continue
            try:
                mode = fp.stat().st_mode
                is_exec = bool(mode & stat.S_IXUSR)
                target_mode = (
                    stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
                    if is_exec
                    else stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH
                )
                os.chmod(fp, target_mode)
            except OSError:
                pass


def _dir_content_digest(path: Path) -> str:
    """Compute a deterministic digest of all files in path (ignoring manifest timestamp)."""
    if not path.is_dir():
        return ""
    h = hashlib.sha256()
    for fp in sorted(path.rglob("*")):
        if not fp.is_file() or fp.is_symlink():
            continue
        rel = fp.relative_to(path).as_posix()
        if rel == MANIFEST_FILENAME or "__pycache__" in rel:
            continue
        h.update(rel.encode("utf-8"))
        h.update(b"\x00")
        h.update(fp.read_bytes())
        h.update(b"\x00")
    return h.hexdigest()


def _render_template(src: Path, replacements: dict[str, str]) -> str:
    text = src.read_text(encoding="utf-8")
    for key, val in replacements.items():
        text = text.replace(key, val)
    return text


def _find_skill_source(skill_name: str, pack_name: str) -> Path | None:
    candidates = [
        REPO_ROOT / "skills" / "core" / skill_name,
        REPO_ROOT / "skills" / "packs" / pack_name / skill_name,
        REPO_ROOT / "skills" / skill_name,
        REPO_ROOT / "addons" / skill_name,
    ]
    for cand in candidates:
        if cand.is_dir() and (cand / "SKILL.md").is_file():
            return cand
    return None


def _copy_tree_clean(src: Path, dst: Path) -> None:
    def _ignore(_dir: str, names: list[str]) -> set[str]:
        return {n for n in names if n in ("__pycache__", ".pytest_cache", ".DS_Store") or n.endswith(".pyc")}

    shutil.copytree(src, dst, ignore=_ignore)


def clean_legacy_antigravity_symlinks(config_root: Path | None = None, *, dry_run: bool = False) -> list[str]:
    """Remove only legacy v0.3.8 ~/.gemini/config/{rules,skills} symlinks pointing to Homunculus."""
    cfg = (config_root or (Path.home() / ".gemini" / "config")).expanduser().resolve()
    removed: list[str] = []
    for sub in ("rules", "skills"):
        d = cfg / sub
        if not d.is_dir():
            continue
        for entry in sorted(d.iterdir()):
            if not entry.is_symlink():
                continue
            try:
                target_str = str(entry.resolve())
                raw_link = os.readlink(entry)
            except OSError:
                continue
            if "Homunculus" in target_str or "Homunculus" in raw_link:
                removed.append(str(entry))
                if not dry_run:
                    entry.unlink()
    return removed


def _render_cursor_mdc(rule_text: str) -> str:
    return (
        "---\n"
        "description: Homunculus v2 — Co-Engineering, Verifiable Accuracy & Data Safety\n"
        "alwaysApply: true\n"
        "---\n\n"
        + rule_text
    )


def install_homunculus(
    client: str,
    packs: list[str],
    target_dir: Path | None = None,
    workspace_dir: Path | None = None,
    python_bin: str | None = None,
    dev_mode: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Install or upgrade Homunculus cleanly into target_dir."""
    dest = (target_dir or _default_plugin_dir(client)).expanduser().resolve()
    py_bin = python_bin or sys.executable or "python3"

    selected_skills: list[tuple[str, str, Path]] = []
    missing_skills: list[str] = []
    for pack in packs:
        for skill_name in PACK_SKILLS.get(pack, ()):
            src = _find_skill_source(skill_name, pack)
            if src is not None:
                selected_skills.append((pack, skill_name, src))
            else:
                missing_skills.append(skill_name)

    plan: dict[str, Any] = {
        "action": "install",
        "client": client,
        "target_dir": str(dest),
        "packs": packs,
        "skills": [s[1] for s in selected_skills],
        "missing_skills": missing_skills,
        "dev_mode": dev_mode,
        "read_only": not dev_mode,
        "python_bin": py_bin,
        "dry_run": dry_run,
        "skipped_unchanged": False,
        "exported_adapters": [],
    }
    if dry_run:
        return plan

    dest.parent.mkdir(parents=True, exist_ok=True)
    stage_dir = dest.parent / f".{dest.name}.staging.{os.getpid()}"
    _rmtree_safe(stage_dir)
    stage_dir.mkdir(parents=True, exist_ok=True)

    try:
        # 1. Copy homunculus Python package.
        _copy_tree_clean(REPO_ROOT / "homunculus", stage_dir / "homunculus")

        # 2. Render plugin manifests & hooks.
        plugin_src = REPO_ROOT / "plugin"
        replacements = {
            "{{HOMUNCULUS_INSTALLED_ROOT}}": str(dest),
            "{{PYTHON_BIN}}": py_bin,
        }
        shutil.copy2(plugin_src / "plugin.json", stage_dir / "plugin.json")
        hooks_tpl = (
            plugin_src / "claude_hooks.json.template"
            if client == "claude"
            else plugin_src / "hooks.json.template"
        )
        (stage_dir / "hooks.json").write_text(_render_template(hooks_tpl, replacements), encoding="utf-8")
        (stage_dir / "mcp_config.json").write_text(
            _render_template(plugin_src / "mcp_config.json.template", replacements),
            encoding="utf-8",
        )

        # 3. Copy lean always-on rule (and client-specific adapter files).
        rule_text = (plugin_src / "rules" / "homunculus.md").read_text(encoding="utf-8")
        rules_dst = stage_dir / "rules"
        rules_dst.mkdir(parents=True, exist_ok=True)
        (rules_dst / "homunculus.md").write_text(rule_text, encoding="utf-8")
        if client == "cursor":
            (rules_dst / "homunculus.mdc").write_text(_render_cursor_mdc(rule_text), encoding="utf-8")
        elif client == "generic":
            (stage_dir / "AGENTS.md").write_text(rule_text, encoding="utf-8")

        # 4. Copy selected skill packs.
        skills_dst = stage_dir / "skills"
        skills_dst.mkdir(parents=True, exist_ok=True)
        for _pack, skill_name, skill_src in selected_skills:
            _copy_tree_clean(skill_src, skills_dst / skill_name)

        # 5. Diff-aware check (LL-HOST-01): skip destructive dir swap if installed tree is already identical.
        if dest.is_dir() and _dir_content_digest(dest) == _dir_content_digest(stage_dir):
            prev_manifest = dest / MANIFEST_FILENAME
            prev_dev = False
            if prev_manifest.is_file():
                try:
                    prev_dev = bool(json.loads(prev_manifest.read_text(encoding="utf-8")).get("dev_mode", False))
                except (OSError, json.JSONDecodeError):
                    pass
            if prev_dev == dev_mode:
                _rmtree_safe(stage_dir)
                plan["skipped_unchanged"] = True
                return plan

        # 6. Write install manifest with provenance metadata.
        git_info = _probe_repo_git(REPO_ROOT)
        manifest = {
            "package": PACKAGE_NAME,
            "version": __version__,
            "client": client,
            "installed_root": str(dest),
            "source_repo": str(REPO_ROOT),
            "python_bin": py_bin,
            "git_sha": git_info["git_sha"],
            "packs": packs,
            "skills": [s[1] for s in selected_skills],
            "dev_mode": dev_mode,
            "read_only": not dev_mode,
            "installed_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        (stage_dir / MANIFEST_FILENAME).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

        # 7. Atomic swap into dest and lock installed copy 0444 (unless --dev).
        if dest.exists() or dest.is_symlink():
            _rmtree_safe(dest)
        stage_dir.rename(dest)
        if not dev_mode:
            _lock_readonly_recursive(dest)

        # 8. Optional workspace adapter export for Cursor / Generic clients.
        if workspace_dir:
            ws = workspace_dir.expanduser().resolve()
            if client == "cursor":
                mdc_path = ws / ".cursor" / "rules" / "homunculus.mdc"
                mdc_path.parent.mkdir(parents=True, exist_ok=True)
                mdc_path.write_text(_render_cursor_mdc(rule_text), encoding="utf-8")
                plan["exported_adapters"].append(str(mdc_path))
            elif client == "generic":
                agents_path = ws / "AGENTS.md"
                agents_path.write_text(rule_text, encoding="utf-8")
                plan["exported_adapters"].append(str(agents_path))
    except Exception:
        _rmtree_safe(stage_dir)
        raise

    return plan


def uninstall_homunculus(client: str, target_dir: Path | None = None, dry_run: bool = False) -> dict[str, Any]:
    dest = (target_dir or _default_plugin_dir(client)).expanduser().resolve()
    existed = dest.exists() or dest.is_symlink()
    if not dry_run and existed:
        _rmtree_safe(dest)
    return {
        "action": "uninstall",
        "client": client,
        "target_dir": str(dest),
        "removed": existed and not dry_run,
        "dry_run": dry_run,
    }


def inspect_installs(
    *,
    repo_root: Path = REPO_ROOT,
    home: Path | None = None,
) -> dict[str, Any]:
    """Read-only JSON inventory of repo provenance and all Homunculus-owned client installs."""
    git_info = _probe_repo_git(repo_root)
    installed: list[dict[str, Any]] = []

    for client in ("antigravity", "claude", "cursor", "generic"):
        dst = _default_plugin_dir(client, home=home)
        if not _is_homunculus_owned_dir(dst):
            continue
        mdata: dict[str, Any] = {}
        mp = dst / MANIFEST_FILENAME
        if mp.is_file() and not mp.is_symlink():
            try:
                raw_m = json.loads(mp.read_text(encoding="utf-8"))
                if isinstance(raw_m, dict):
                    mdata = raw_m
            except (OSError, json.JSONDecodeError):
                mdata = {}
        pj_ver = "unknown"
        pj = dst / "plugin.json"
        if pj.is_file() and not pj.is_symlink():
            try:
                raw_pj = json.loads(pj.read_text(encoding="utf-8"))
                if isinstance(raw_pj, dict) and raw_pj.get("version"):
                    pj_ver = str(raw_pj["version"])
            except (OSError, json.JSONDecodeError):
                pass

        inst_ver = pj_ver if pj_ver != "unknown" else str(mdata.get("version") or "unknown")
        inst_sha = mdata.get("git_sha")
        inst_packs = mdata.get("packs") if isinstance(mdata.get("packs"), list) else ["core"]
        in_sync = (inst_ver == __version__) and (git_info["git_sha"] is None or inst_sha == git_info["git_sha"])
        installed.append(
            {
                "client": client,
                "target": dst.resolve(strict=False).as_posix(),
                "installed_version": inst_ver,
                "installed_packs": [str(p) for p in inst_packs],
                "installed_dev_mode": bool(mdata.get("dev_mode", False)),
                "installed_read_only": bool(mdata.get("read_only", True)),
                "installed_source_repo": mdata.get("source_repo"),
                "installed_python_bin": mdata.get("python_bin"),
                "installed_git_sha": inst_sha,
                "in_sync": in_sync,
            }
        )

    return {
        "repo_root": repo_root.resolve(strict=False).as_posix(),
        "repo_version": __version__,
        "install_method": git_info["install_method"],
        "git_sha": git_info["git_sha"],
        "git_branch": git_info["git_branch"],
        "worktree_dirty": git_info["worktree_dirty"],
        "dirty_files": git_info["dirty_files"],
        "installed_clients": installed,
    }


def _resolve_client_python(recorded: str | None, override: str | None) -> str:
    if override and Path(override).exists():
        return override
    if recorded and Path(recorded).exists():
        return recorded
    return sys.executable or "python3"


def sync_installed_homunculus(
    *,
    repo_root: Path = REPO_ROOT,
    python_bin: str | None = None,
    dry_run: bool = False,
    home: Path | None = None,
) -> dict[str, Any]:
    """Re-sync every detected Homunculus-owned client install, preserving recorded packs & Python path."""
    info = inspect_installs(repo_root=repo_root, home=home)
    clients = info["installed_clients"]
    if not clients:
        return {
            "action": "sync_installed",
            "status": "no_installed_clients",
            "repo_version": info["repo_version"],
            "dry_run": dry_run,
            "results": [],
        }

    results: list[dict[str, Any]] = []
    for entry in clients:
        eff_py = _resolve_client_python(entry.get("installed_python_bin"), python_bin)
        packs = parse_packs(",".join(entry.get("installed_packs") or ["core"]))
        res = install_homunculus(
            client=entry["client"],
            packs=packs,
            target_dir=Path(entry["target"]),
            python_bin=eff_py,
            dev_mode=bool(entry.get("installed_dev_mode", False)),
            dry_run=dry_run,
        )
        results.append(res)
    return {
        "action": "sync_installed",
        "status": "dry_run" if dry_run else "synced",
        "repo_version": info["repo_version"],
        "dry_run": dry_run,
        "results": results,
    }


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Install, inspect, upgrade, or uninstall Homunculus.")
    p.add_argument(
        "--client",
        choices=("antigravity", "claude", "cursor", "generic"),
        default="antigravity",
        help="Target AI client plugin/config layout (default: antigravity)",
    )
    p.add_argument(
        "--packs",
        default="core",
        help="Comma-separated packs to install: core,studio,hardware,learning,voice or all (default: core)",
    )
    p.add_argument("--target", type=Path, default=None, help="Explicit install directory override")
    p.add_argument("--workspace", type=Path, default=None, help="Optional workspace for Cursor .mdc / generic AGENTS.md export")
    p.add_argument("--python", dest="python_bin", default=None, help="Python 3.10+ interpreter path")
    p.add_argument("--dev", action="store_true", help="Maintainer dev mode (skip 0444 lock & CoreGuard)")
    p.add_argument("--upgrade", action="store_true", help="Upgrade an existing installation cleanly")
    p.add_argument("--uninstall", action="store_true", help="Remove an existing Homunculus installation")
    p.add_argument(
        "--inspect",
        action="store_true",
        help="Read-only JSON inventory of repo provenance and installed Homunculus clients",
    )
    p.add_argument(
        "--sync-installed",
        action="store_true",
        help="Re-sync all currently installed Homunculus clients in-place (preserves recorded packs)",
    )
    p.add_argument(
        "--clean-legacy-symlinks",
        action="store_true",
        help="Remove legacy v0.3.8 ~/.gemini/config/{rules,skills} symlinks pointing into Homunculus",
    )
    p.add_argument("--dry-run", action="store_true", help="Print planned actions without writing files")
    p.add_argument("--check", action="store_true", help="Check Python version and package readiness only")
    p.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if sys.version_info < (3, 10):
        print("[FAIL] Homunculus requires Python 3.10+.", file=sys.stderr)
        return 2

    if args.inspect and (args.uninstall or args.sync_installed):
        print("[ERROR] --inspect cannot be combined with --uninstall or --sync-installed.", file=sys.stderr)
        return 2
    if args.uninstall and args.sync_installed:
        print("[ERROR] --uninstall cannot be combined with --sync-installed.", file=sys.stderr)
        return 2

    if args.check:
        info = {
            "status": "ok",
            "version": __version__,
            "python": sys.version.split()[0],
            "repo_root": str(REPO_ROOT),
        }
        print(json.dumps(info, indent=2) if args.as_json else f"[OK] Homunculus r{__version__} ready (Python {info['python']})")
        return 0

    if args.inspect:
        print(json.dumps(inspect_installs(repo_root=REPO_ROOT), indent=2))
        return 0

    if args.sync_installed:
        res = sync_installed_homunculus(repo_root=REPO_ROOT, python_bin=args.python_bin, dry_run=args.dry_run)
        if args.as_json:
            print(json.dumps(res, indent=2))
        else:
            if res["status"] == "no_installed_clients":
                print(f"[INFO] No installed Homunculus clients detected (repo r{__version__}).")
            else:
                mode = "DRY-RUN" if args.dry_run else "OK"
                for item in res["results"]:
                    state = "up to date (no inode swap)" if item.get("skipped_unchanged") else "synced"
                    print(
                        f"[{mode}] {item['client']} -> {item['target_dir']} "
                        f"(r{__version__}, packs={','.join(item['packs'])}, read_only={item['read_only']}, {state})"
                    )
        return 0

    legacy_removed: list[str] = []
    if args.clean_legacy_symlinks:
        legacy_removed = clean_legacy_antigravity_symlinks(dry_run=args.dry_run)

    if args.uninstall:
        res = uninstall_homunculus(args.client, target_dir=args.target, dry_run=args.dry_run)
    else:
        packs = parse_packs(args.packs)
        res = install_homunculus(
            client=args.client,
            packs=packs,
            target_dir=args.target,
            workspace_dir=args.workspace,
            python_bin=args.python_bin,
            dev_mode=args.dev,
            dry_run=args.dry_run,
        )

    if legacy_removed:
        res["legacy_symlinks_removed"] = legacy_removed

    if args.as_json:
        print(json.dumps(res, indent=2))
    else:
        if res["action"] == "uninstall":
            print(f"[OK] Uninstalled Homunculus from {res['target_dir']} (removed={res['removed']})")
        elif res.get("skipped_unchanged"):
            print(f"[OK] Homunculus r{__version__} already up to date at {res['target_dir']} (no inode swap)")
        else:
            mode = "DRY-RUN" if res["dry_run"] else "OK"
            print(
                f"[{mode}] Installed Homunculus r{__version__} -> {res['target_dir']} "
                f"(client={res['client']}, packs={','.join(res['packs'])}, read_only={res['read_only']})"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
