"""Hardened VRF Receipt-Staleness Registry & Audit (S1 Hybrid Synthesis).

Layer 1 (Default): Outside-repo local cache (`~/.cache/homunculus/receipts/<repo_hash>.json`)
  - Zero git working-tree churn; tracks both in-repo and out-of-repo sources safely.
Layer 2 (Opt-in CI/Team): Cleanroom repo manifest (`.homunculus/receipts.json`)
  - Written ONLY when explicitly requested (`write_repo_manifest=True`) OR when the repo already opts in
    by having `.homunculus/receipts.json` present.
  - Strictly enforces in-repo relative POSIX paths (zero external/workstation path leaks).
Layer 3 (Fallback Audit): Stateless inline `VRF-<12hex>` + `Source Hashes:` scanner
  - Catches stale sources and forged/mismatched VRF hashes in un-registered Markdown docs.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import threading
from pathlib import Path
from typing import Any

from homunculus.fs_io import atomic_write_json, iter_files_pruned

_WRITE_LOCK = threading.Lock()
MANIFEST_REL = Path(".homunculus") / "receipts.json"
_VRF_RE = re.compile(r"\bVRF-[0-9a-f]{12}\b", re.IGNORECASE)
_SRC_LINE_RE = re.compile(r"Source Hashes:\s*([^\n]+)")
_HASH_ENTRY_RE = re.compile(r"([A-Za-z0-9_./-]+)\(([0-9a-f]{10})\)")


def _cache_base_dir() -> Path:
    env_dir = os.environ.get("HOMUNCULUS_RECEIPT_CACHE_DIR")
    if env_dir:
        return Path(env_dir).expanduser()
    return Path.home() / ".cache" / "homunculus" / "receipts"


def _discover_git_root(path: Path) -> Path | None:
    cur = path.expanduser().resolve()
    if cur.is_file():
        cur = cur.parent
    for parent in (cur, *cur.parents):
        if (parent / ".git").exists():
            return parent
    return None


def _registry_cache_path(repo_root: Path) -> Path:
    key = hashlib.sha256(str(repo_root.expanduser().resolve()).encode("utf-8")).hexdigest()[:16]
    return _cache_base_dir() / f"receipts_{key}.json"


def _sha256_file(path: Path, cache: dict[Path, str] | None = None) -> str:
    if cache is not None:
        key = path.resolve()
        hit = cache.get(key)
        if hit is not None:
            return hit
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        cache[key] = digest
        return digest
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _rel_or_abs(path: Path, repo_root: Path) -> tuple[str, bool]:
    try:
        return path.resolve().relative_to(repo_root.resolve()).as_posix(), True
    except ValueError:
        return str(path.resolve()), False


def _atomic_update_json(reg_path: Path, key: str, entry: dict[str, Any]) -> tuple[bool, str]:
    with _WRITE_LOCK:
        try:
            reg_path.parent.mkdir(parents=True, exist_ok=True)
            data: dict[str, Any] = {"schema_version": 1, "receipts": {}}
            if reg_path.is_file():
                try:
                    loaded = json.loads(reg_path.read_text(encoding="utf-8"))
                    if isinstance(loaded, dict) and isinstance(loaded.get("receipts"), dict):
                        data = loaded
                except json.JSONDecodeError:
                    # Self-heal truncated/corrupt JSON cache by rewriting fresh atomically.
                    data = {"schema_version": 1, "receipts": {}}
            data["receipts"][key] = entry
            atomic_write_json(reg_path, data, indent=2, sort_keys=True)
            return True, str(reg_path)
        except OSError as exc:
            return False, f"unwritable:{type(exc).__name__}"


def record_verification_receipt(
    *,
    repo_root: Path | None,
    target_path: Path,
    target_sha256: str,
    vrf_token: str,
    source_hashes: list[dict[str, str]],
    tbd_count: int = 0,
    provenance_warning_count: int = 0,
    write_repo_manifest: bool = False,
) -> dict[str, Any]:
    """Record passing VRF receipt to local cache (always, fail-open) and cleanroom repo manifest (opt-in)."""
    if not vrf_token:
        return {"recorded": False, "reason": "empty_token"}
    resolved_target = target_path.expanduser().resolve()
    root = (
        repo_root.expanduser().resolve()
        if repo_root is not None
        else (_discover_git_root(resolved_target) or resolved_target.parent)
    )
    t_rel, target_in_repo = _rel_or_abs(resolved_target, root)
    now_iso = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

    local_sources: list[dict[str, Any]] = []
    repo_only_sources: list[dict[str, Any]] = []
    omitted_external = 0
    for item in source_hashes:
        raw_fp = str(item.get("file") or "").strip()
        if not raw_fp:
            continue
        sf = Path(raw_fp).expanduser().resolve()
        rel_s, in_repo = _rel_or_abs(sf, root)
        sha10 = str(item.get("sha256_10") or "")
        local_sources.append({"path": rel_s, "sha256_10": sha10, "in_repo": in_repo})
        if in_repo:
            repo_only_sources.append({"path": rel_s, "sha256_10": sha10})
        else:
            omitted_external += 1

    local_entry = {
        "vrf_token": vrf_token,
        "target_sha256": target_sha256,
        "verified_at": now_iso,
        "tbd_count": int(tbd_count),
        "provenance_warning_count": int(provenance_warning_count),
        "sources": local_sources,
    }
    cache_ok, cache_info = _atomic_update_json(_registry_cache_path(root), t_rel, local_entry)

    manifest_path = root / MANIFEST_REL
    manifest_written = False
    should_write_manifest = target_in_repo and (write_repo_manifest or manifest_path.is_file())
    if should_write_manifest:
        cleanroom_entry = {
            "vrf_token": vrf_token,
            "target_sha256": target_sha256,
            "verified_at": now_iso,
            "tbd_count": int(tbd_count),
            "provenance_warning_count": int(provenance_warning_count),
            "external_sources_omitted": omitted_external,
            "sources": repo_only_sources,
        }
        manifest_written, _ = _atomic_update_json(manifest_path, t_rel, cleanroom_entry)

    return {
        "recorded": cache_ok or manifest_written,
        "cache_recorded": cache_ok,
        "cache_info": cache_info,
        "manifest_recorded": manifest_written,
        "external_sources_omitted_in_manifest": omitted_external,
    }


def _evaluate_entry(
    root: Path,
    t_rel: str,
    rec: dict[str, Any],
    origin: str,
    sha_cache: dict[Path, str] | None = None,
) -> dict[str, Any] | None:
    t_path = Path(t_rel) if Path(t_rel).is_absolute() else (root / t_rel)
    if not t_path.is_file():
        return {"state": "MISSING_TARGET", "target": t_rel, "vrf_token": rec.get("vrf_token", ""), "origin": origin}
    cur_t_sha = _sha256_file(t_path, sha_cache)
    tbd_cnt = int(rec.get("tbd_count") or 0)
    stale_srcs = []
    orphan_srcs = []
    for s in rec.get("sources") or []:
        sp_raw = str(s.get("path") or "")
        in_repo = bool(s.get("in_repo", True))
        sp = (root / sp_raw) if (in_repo and not Path(sp_raw).is_absolute()) else Path(sp_raw)
        if not sp.is_file():
            orphan_srcs.append(sp_raw)
        else:
            cur_s10 = _sha256_file(sp, sha_cache)[:10]
            if cur_s10 != str(s.get("sha256_10") or ""):
                stale_srcs.append({"path": sp_raw, "expected": s.get("sha256_10"), "actual": cur_s10})
    if orphan_srcs:
        return {"state": "ORPHANED_SOURCE", "target": t_rel, "vrf_token": rec.get("vrf_token", ""), "orphaned": orphan_srcs, "tbd_count": tbd_cnt, "origin": origin}
    if stale_srcs:
        return {"state": "STALE_SOURCE", "target": t_rel, "vrf_token": rec.get("vrf_token", ""), "changed_sources": stale_srcs, "tbd_count": tbd_cnt, "origin": origin}
    if rec.get("target_sha256") and cur_t_sha != rec.get("target_sha256"):
        return {"state": "STALE_TARGET", "target": t_rel, "vrf_token": rec.get("vrf_token", ""), "tbd_count": tbd_cnt, "origin": origin}
    if tbd_cnt > 0:
        return {"state": "UNRESOLVED_TBD", "target": t_rel, "vrf_token": rec.get("vrf_token", ""), "tbd_count": tbd_cnt, "origin": origin}
    return None


def _scan_inline_receipts(
    root: Path,
    already_checked: set[str],
    sha_cache: dict[Path, str] | None = None,
) -> tuple[int, int, list[dict[str, Any]]]:
    checked = 0
    fresh = 0
    findings: list[dict[str, Any]] = []
    basename_index: dict[str, list[Path]] | None = None

    def _lookup_by_basename(name: str) -> list[Path]:
        nonlocal basename_index
        if basename_index is None:
            idx: dict[str, list[Path]] = {}
            for p in iter_files_pruned(root, skip_hidden=True):
                idx.setdefault(p.name, []).append(p)
            basename_index = idx
        return basename_index.get(name, [])

    for md in iter_files_pruned(root, suffix=".md", skip_hidden=True):
        rel = md.relative_to(root).as_posix()
        if rel in already_checked:
            continue
        txt = md.read_text(encoding="utf-8", errors="replace")
        m_vrf = _VRF_RE.search(txt)
        m_src = _SRC_LINE_RE.search(txt)
        if not (m_vrf and m_src):
            continue
        entries = _HASH_ENTRY_RE.findall(m_src.group(1))
        if not entries:
            continue
        checked += 1
        claimed = m_vrf.group(0).upper()
        # Verify cryptographic token integrity when line is not truncated ("+N more")
        if "+" not in m_src.group(1):
            seed_rel = "|".join(f"{fn}:{h}" for fn, h in sorted(entries))
            seed_base = "|".join(f"{Path(fn).name}:{h}" for fn, h in sorted(entries))
            c1 = "VRF-" + hashlib.sha256(seed_rel.encode("utf-8")).hexdigest()[:12].upper()
            c2 = "VRF-" + hashlib.sha256(seed_base.encode("utf-8")).hexdigest()[:12].upper()
            if claimed not in (c1, c2):
                findings.append({"state": "FORGED_RECEIPT", "target": rel, "vrf_token": claimed, "origin": "inline"})
                continue
        stale_srcs = []
        orphan_srcs = []
        for fn, expected in entries:
            cand = root / fn
            if not cand.is_file():
                matches = _lookup_by_basename(Path(fn).name)
                cand = matches[0] if len(matches) == 1 else cand
            if not cand.is_file():
                orphan_srcs.append(fn)
            else:
                actual = _sha256_file(cand, sha_cache)[:10]
                if actual != expected:
                    stale_srcs.append({"path": fn, "expected": expected, "actual": actual})
        if orphan_srcs:
            findings.append({"state": "ORPHANED_SOURCE", "target": rel, "vrf_token": claimed, "orphaned": orphan_srcs, "origin": "inline"})
        elif stale_srcs:
            findings.append({"state": "STALE_SOURCE", "target": rel, "vrf_token": claimed, "changed_sources": stale_srcs, "origin": "inline"})
        else:
            fresh += 1
    return checked, fresh, findings


def audit_receipt_staleness(repo_root: str | Path) -> dict[str, Any]:
    """Audit all VRF receipts across repo manifest, local cache, and inline Markdown footers."""
    root = Path(repo_root).expanduser().resolve()
    findings: list[dict[str, Any]] = []
    seen_targets: set[str] = set()
    sha_cache: dict[Path, str] = {}
    checked = 0
    fresh = 0

    # Priority 1: Local cache (has full external + internal sources), then Priority 2: Repo cleanroom manifest (CI/clone)
    sources_to_load: list[tuple[str, Path]] = [
        ("local_cache", _registry_cache_path(root)),
        ("repo_manifest", root / MANIFEST_REL),
    ]
    for origin, reg_path in sources_to_load:
        if not reg_path.is_file():
            continue
        try:
            data = json.loads(reg_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            findings.append({"state": "CORRUPT_REGISTRY", "target": str(reg_path), "origin": origin})
            continue
        receipts = data.get("receipts") if isinstance(data.get("receipts"), dict) else {}
        for t_rel, rec in sorted(receipts.items()):
            if t_rel in seen_targets or not isinstance(rec, dict):
                continue
            seen_targets.add(t_rel)
            checked += 1
            f = _evaluate_entry(root, t_rel, rec, origin, sha_cache)
            if f is None:
                fresh += 1
            else:
                findings.append(f)

    # Priority 3: Stateless inline fallback for un-registered receipted docs (including forged VRF detection)
    in_checked, in_fresh, in_findings = _scan_inline_receipts(root, seen_targets, sha_cache)
    checked += in_checked
    fresh += in_fresh
    findings.extend(in_findings)

    return {
        "status": "ok" if not findings else "issues_found",
        "passed": not findings,
        "exit_code": 0 if not findings else 1,
        "mode": "vrf_staleness",
        "repo": str(root),
        "total_checked": checked,
        "fresh_count": fresh,
        "stale_count": len(findings),
        "findings": findings,
    }
