"""Quarantined TTL staging queue and deterministic zero-LLM harvesters for Homunculus Memory Pack."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any

from homunculus.config import safe_cwd
from homunculus.fs_io import is_symlink_or_junction, is_within
from homunculus.memory.embeddings import (
    DOC_PREFIX,
    EmbedConfig,
    cosine_similarity,
    embed_single,
    embed_texts,
)
from homunculus.memory.index import index_db_path, open_index_db
from homunculus.memory.store import (
    GLOBAL_PROJECT_KEY,
    PROJECT_RE,
    VALID_NOTE_TYPES,
    ensure_safe_vault_path,
    load_project_meta,
    normalize_str_list,
    scan_memory_secrets,
)
from homunculus.text_utils import decode_file_text, is_blocked_credential_filename

DEFAULT_STAGING_TTL_DAYS = 14
MAX_STAGED_PER_PROJECT = 20
MAX_STAGED_TITLE_CHARS = 120
MAX_STAGED_BODY_CHARS = 600
STAGING_DEDUP_THRESHOLD = 0.80
COLD_HOOK_SQLITE_BUSY_MS = 500
MAX_LEDGER_BYTES = 512 * 1024

STAGED_ID_RE = re.compile(r"^STG-[0-9a-f]{8}$")
VRF_RECEIPT_TOKEN_RE = re.compile(r"\bVRF-[0-9a-fA-F]{8,32}\b")
COMMIT_ONELINE_RE = re.compile(r"^([0-9a-fA-F]{7,40})\s+(.+?)\s*$")
FIX_COMMIT_RE = re.compile(r"(?i)^(?:fix|bugfix|hotfix)(?:\([^)]+\))?!?:\s*(.+)$")
REVERT_COMMIT_RE = re.compile(r"(?i)^revert(?:\([^)]+\))?[:\s]+(.+)$")
BREAKING_COMMIT_RE = re.compile(r"(?i)(?:\bBREAKING(?:\s+CHANGE)?\b|^[a-z]+(?:\([^)]+\))?!:\s*.+)")
HEADING_LINE_RE = re.compile(r"^#{1,6}\s+(.+?)\s*$")
BULLET_LINE_RE = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+(.+?)\s*$")
EXPLICIT_PREFIX_RE = re.compile(
    r"(?i)^(?:\*\*|`)?(dead[\s-]*end|trap|decision|invariant|lesson|verified|receipt)(?:\*\*|`)?\s*[:—-]\s*(.+)$"
)
BACKTICK_PATH_RE = re.compile(r"`([A-Za-z0-9_./\\-]+\.[A-Za-z0-9]{1,10})(?:#L\d+(?:-L\d+)?)?`")
PLACEHOLDER_BULLETS = frozenset({"none", "(none)", "n/a", "tbd", "todo", "-"})


def _generate_staged_id() -> str:
    return f"STG-{uuid.uuid4().hex[:8]}"


def _normalize_title_key(title: str) -> str:
    return " ".join(str(title or "").lower().split())


def resolve_project_by_repo_path(vault_root: Path, cwd: Path | None = None) -> str | None:
    """Strictly match cwd against initialized projects/*/_project.md repo_path (NOOP on mismatch)."""
    eff_cwd = cwd if cwd is not None else safe_cwd()
    if eff_cwd is None:
        return None
    try:
        cwd_res = Path(eff_cwd).expanduser().resolve()
    except OSError:
        return None
    if not cwd_res.exists():
        return None

    try:
        projects_dir = ensure_safe_vault_path(vault_root, vault_root / "projects")
    except ValueError:
        return None
    if not projects_dir.is_dir() or is_symlink_or_junction(projects_dir):
        return None

    best_match: tuple[int, str] | None = None
    try:
        entries = sorted(projects_dir.iterdir())
    except OSError:
        return None

    for proj_dir in entries:
        if is_symlink_or_junction(proj_dir) or not proj_dir.is_dir():
            continue
        if not PROJECT_RE.match(proj_dir.name):
            continue
        meta_file = proj_dir / "_project.md"
        if not meta_file.is_file() or is_symlink_or_junction(meta_file):
            continue
        try:
            meta = load_project_meta(vault_root, proj_dir.name)
        except ValueError:
            continue
        if not meta.repo_path:
            continue
        try:
            repo_raw = Path(meta.repo_path).expanduser()
            if is_symlink_or_junction(repo_raw):
                continue
            repo_res = repo_raw.resolve()
        except OSError:
            continue
        if cwd_res == repo_res or is_within(cwd_res, repo_res):
            depth_score = len(repo_res.parts)
            if best_match is None or depth_score > best_match[0]:
                best_match = (depth_score, meta.project)

    return best_match[1] if best_match is not None else None


def stage_candidate(
    vault_root: Path,
    *,
    project: str,
    provenance_key: str,
    origin: str,
    title: str,
    body: str,
    note_type: str = "trap",
    files: list[str] | tuple[str, ...] | None = None,
    tags: list[str] | tuple[str, ...] | None = None,
    ttl_days: int = DEFAULT_STAGING_TTL_DAYS,
    busy_timeout_ms: int = 5000,
    embed_cfg: EmbedConfig | None = None,
    now_ts: float | None = None,
) -> dict[str, Any]:
    """Insert or deduplicate a quarantined staging candidate inside .cache/index.db.

    Guarantees:
    - Never writes vault Markdown files.
    - Secret-bearing payloads are dropped silently (fail-closed, zero crash).
    - Identical (project, provenance_key) is a strict NOOP (never amplifies proof_count).
    - Distinct provenance matching >= 0.80 Nomic (or exact normalized title) increments proof_count.
    - Enforces TTL (default 14d), max 20 rows/project, title <= 120 chars, body <= 600 chars.
    """
    meta = load_project_meta(vault_root, project)
    if meta.project == GLOBAL_PROJECT_KEY:
        return {"status": "noop_global", "staged": False}
    raw_prov = str(provenance_key or "").strip()
    raw_origin = str(origin or "").strip()
    raw_title = " ".join(str(title or "").split()).strip()
    raw_body = str(body or "").replace("\r\n", "\n").strip()
    clean_origin = raw_origin[:64] or "manual"
    if not raw_prov or not raw_title or not raw_body:
        return {"status": "skipped", "staged": False, "reason": "empty_fields"}

    norm_type = str(note_type or "trap").strip().lower()
    if norm_type not in VALID_NOTE_TYPES:
        norm_type = "trap"
    norm_files = normalize_str_list(files)
    norm_tags = normalize_str_list(tags)

    # Hard secret firewall BEFORE any truncation (prevents slicing a secret across the 64/120/600 boundary).
    if (
        scan_memory_secrets(raw_title, label="staging.title")
        or scan_memory_secrets(raw_body, label="staging.body", files=norm_files)
        or scan_memory_secrets(raw_prov, label="staging.provenance")
        or scan_memory_secrets(raw_origin, label="staging.origin")
        or (norm_tags and scan_memory_secrets("\n".join(norm_tags), label="staging.tags"))
    ):
        return {"status": "dropped_secret", "staged": False}

    clean_prov = raw_prov[:160]
    clean_title = raw_title[:MAX_STAGED_TITLE_CHARS].strip()
    clean_body = raw_body[:MAX_STAGED_BODY_CHARS].strip()

    ts = float(now_ts) if now_ts is not None else time.time()
    expires = ts + max(1, int(ttl_days)) * 86400.0

    conn = open_index_db(vault_root, busy_timeout_ms=busy_timeout_ms)
    try:
        # 1. Purge expired rows first.
        conn.execute("DELETE FROM staged_candidates WHERE expires_ts < ?", (ts,))

        # 2. Anti-amplification lock: exact (project, entity, provenance_key) OR previously merged key -> NOOP.
        existing = conn.execute(
            """
            SELECT id, entity, provenance_key, provenance_keys_json, title, body,
                   files_json, tags_json, proof_count, created_ts, expires_ts
            FROM staged_candidates
            WHERE project = ? AND entity = ?
            ORDER BY proof_count DESC, created_ts DESC
            """,
            (meta.project, meta.entity),
        ).fetchall()

        for row in existing:
            known_pkeys: set[str] = {str(row["provenance_key"])}
            try:
                parsed_pkeys = json.loads(row["provenance_keys_json"] or "[]")
                if isinstance(parsed_pkeys, list):
                    known_pkeys.update(str(k) for k in parsed_pkeys if str(k))
            except json.JSONDecodeError:
                pass
            if clean_prov in known_pkeys:
                conn.commit()
                return {
                    "status": "noop_duplicate_provenance",
                    "staged": False,
                    "id": str(row["id"]),
                    "proof_count": int(row["proof_count"]),
                }

        # 3. Check distinct-provenance semantic (>= 0.80 Nomic) or exact normalized title merge.

        match_row: sqlite3.Row | None = None
        norm_cand_title = _normalize_title_key(clean_title)
        for row in existing:
            if _normalize_title_key(str(row["title"])) == norm_cand_title:
                match_row = row
                break

        if match_row is None and existing and embed_cfg is not None and embed_cfg.enabled:
            cand_vec = embed_single(f"{clean_title}\n{clean_body}", embed_cfg, prefix=DOC_PREFIX)
            if cand_vec is not None:
                row_texts = [f"{r['title']}\n{r['body']}" for r in existing]
                row_vecs = embed_texts(row_texts, embed_cfg, prefix=DOC_PREFIX)
                best_sim = 0.0
                for row, rvec in zip(existing, row_vecs):
                    if rvec is None:
                        continue
                    sim = cosine_similarity(cand_vec, rvec)
                    if sim >= STAGING_DEDUP_THRESHOLD and sim > best_sim:
                        best_sim = sim
                        match_row = row

        if match_row is not None:
            new_proof = int(match_row["proof_count"]) + 1
            new_exp = max(float(match_row["expires_ts"]), expires)
            old_files = json.loads(match_row["files_json"] or "[]")
            old_tags = json.loads(match_row["tags_json"] or "[]")
            try:
                old_pkeys = json.loads(match_row["provenance_keys_json"] or "[]")
                if not isinstance(old_pkeys, list):
                    old_pkeys = []
            except json.JSONDecodeError:
                old_pkeys = []
            merged_pkeys = list(normalize_str_list([str(match_row["provenance_key"]), *old_pkeys, clean_prov]))
            merged_files = list(normalize_str_list([*old_files, *norm_files]))
            merged_tags = list(normalize_str_list([*old_tags, *norm_tags]))
            conn.execute(
                """
                UPDATE staged_candidates
                SET proof_count = ?, expires_ts = ?, provenance_keys_json = ?, files_json = ?, tags_json = ?
                WHERE id = ?
                """,
                (
                    new_proof,
                    new_exp,
                    json.dumps(merged_pkeys, ensure_ascii=False),
                    json.dumps(merged_files, ensure_ascii=False),
                    json.dumps(merged_tags, ensure_ascii=False),
                    str(match_row["id"]),
                ),
            )
            conn.commit()
            return {
                "status": "merged",
                "staged": True,
                "id": str(match_row["id"]),
                "proof_count": new_proof,
            }

        sid = _generate_staged_id()
        try:
            conn.execute(
                """
                INSERT INTO staged_candidates(
                    id, project, entity, provenance_key, provenance_keys_json, origin,
                    title, body, note_type, files_json, tags_json, proof_count,
                    created_ts, expires_ts
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
                """,
                (
                    sid,
                    meta.project,
                    meta.entity,
                    clean_prov,
                    json.dumps([clean_prov], ensure_ascii=False),
                    clean_origin,
                    clean_title,
                    clean_body,
                    norm_type,
                    json.dumps(list(norm_files), ensure_ascii=False),
                    json.dumps(list(norm_tags), ensure_ascii=False),
                    ts,
                    expires,
                ),
            )
        except sqlite3.IntegrityError:
            dup_row = conn.execute(
                "SELECT id, proof_count FROM staged_candidates WHERE project = ? AND entity = ? AND provenance_key = ?",
                (meta.project, meta.entity, clean_prov),
            ).fetchone()
            return {
                "status": "noop_duplicate_provenance",
                "staged": False,
                "id": str(dup_row["id"]) if dup_row is not None else "",
                "proof_count": int(dup_row["proof_count"]) if dup_row is not None else 1,
            }

        # 4. Enforce max 20 rows/project cap (entity-scoped): evict oldest lowest-proof_count rows on overflow.
        count_row = conn.execute(
            "SELECT COUNT(*) FROM staged_candidates WHERE project = ? AND entity = ?",
            (meta.project, meta.entity),
        ).fetchone()
        total = int(count_row[0]) if count_row is not None else 0
        if total > MAX_STAGED_PER_PROJECT:
            overflow = total - MAX_STAGED_PER_PROJECT
            evict_rows = conn.execute(
                """
                SELECT id FROM staged_candidates
                WHERE project = ? AND entity = ?
                ORDER BY proof_count ASC, CASE WHEN origin = 'git_commit' THEN 0 ELSE 1 END ASC, created_ts ASC, id ASC
                LIMIT ?
                """,
                (meta.project, meta.entity, overflow),
            ).fetchall()
            for er in evict_rows:
                conn.execute("DELETE FROM staged_candidates WHERE id = ?", (str(er["id"]),))

        conn.commit()
        return {
            "status": "staged",
            "staged": True,
            "id": sid,
            "proof_count": 1,
        }
    finally:
        conn.close()


def _extract_safe_paths(text: str) -> list[str]:
    paths: list[str] = []
    for m in BACKTICK_PATH_RE.finditer(text):
        p = m.group(1).strip().replace("\\", "/")
        base = p.rsplit("/", 1)[-1]
        if base and not is_blocked_credential_filename(base) and p not in paths:
            paths.append(p)
    return paths[:6]


def _classify_ledger_heading(heading: str) -> str | None:
    low = heading.lower()
    if any(k in low for k in ("dead-end", "dead end", "trap", "pitfall", "bug", "failure", "gotcha")):
        return "trap"
    if any(k in low for k in ("invariant", "constraint", "protected")):
        return "invariant"
    if any(k in low for k in ("decision", "architecture", "lock")):
        return "decision"
    if any(k in low for k in ("receipt", "verification", "verified", "vrf")):
        return "pattern"
    return None


def _parse_ledger_items(text: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    cur_type: str | None = None
    for raw_line in text.replace("\r\n", "\n").splitlines():
        hm = HEADING_LINE_RE.match(raw_line.strip())
        if hm:
            cur_type = _classify_ledger_heading(hm.group(1))
            continue

        bm = BULLET_LINE_RE.match(raw_line)
        if not bm:
            continue
        content = bm.group(1).strip()
        if not content or content.lower() in PLACEHOLDER_BULLETS or len(content) < 12:
            continue

        item_type = cur_type
        vrf_matches = VRF_RECEIPT_TOKEN_RE.findall(content)
        em = EXPLICIT_PREFIX_RE.match(content)
        if em:
            tag_word = em.group(1).lower().replace("-", " ")
            if "dead" in tag_word or "trap" in tag_word:
                item_type = "trap"
            elif "invariant" in tag_word:
                item_type = "invariant"
            elif "decision" in tag_word:
                item_type = "decision"
            else:
                item_type = "pattern"
        elif vrf_matches and item_type is None:
            item_type = "pattern"

        if item_type is None:
            continue

        # Derive compact title from first clause/sentence.
        clean_plain = re.sub(r"[`*_]+", "", content).strip()
        title_part = re.split(r"(?:\s+—\s+|\s+-\s+|\.\s+|;\s+|\n)", clean_plain, maxsplit=1)[0].strip()
        if len(title_part) < 6:
            title_part = clean_plain
        title = title_part.strip()
        body = content.strip()
        norm_hash = hashlib.sha256(" ".join(content.lower().split()).encode("utf-8")).hexdigest()[:12]
        tags = ["working_ledger", item_type]
        for vr in vrf_matches[:2]:
            tags.append(vr)
        items.append(
            {
                "provenance_key": f"ledger:{norm_hash}",
                "title": title,
                "body": body,
                "note_type": item_type,
                "files": _extract_safe_paths(content),
                "tags": tags,
            }
        )
    return items


def harvest_working_ledger(
    vault_root: Path,
    *,
    project: str,
    ledger_path: str | Path,
    busy_timeout_ms: int = COLD_HOOK_SQLITE_BUSY_MS,
    now_ts: float | None = None,
) -> dict[str, Any]:
    """Deterministically harvest structured Dead-Ends/Decisions/VRF lines from working_ledger.md.

    Uses a short SQLite busy timeout (default 500 ms) and fails open on lock/IO errors so cold
    hooks never stall user turns.
    """
    try:
        meta = load_project_meta(vault_root, project)
        if meta.project == GLOBAL_PROJECT_KEY:
            return {"status": "noop_global", "harvested": 0, "skipped": 0, "dropped_secret": 0}
    except ValueError as exc:
        return {"status": "fail_open", "harvested": 0, "skipped": 0, "dropped_secret": 0, "error": str(exc)}

    lp = Path(ledger_path).expanduser()
    try:
        if is_symlink_or_junction(lp) or not lp.is_file():
            return {"status": "noop_missing", "harvested": 0, "skipped": 0, "dropped_secret": 0}
        if lp.stat().st_size > MAX_LEDGER_BYTES:
            return {"status": "noop_too_large", "harvested": 0, "skipped": 0, "dropped_secret": 0}
        raw_text = decode_file_text(lp.read_bytes())
    except OSError as exc:
        return {"status": "fail_open", "harvested": 0, "skipped": 0, "dropped_secret": 0, "error": str(exc)}

    items = _parse_ledger_items(raw_text)
    harvested = 0
    skipped = 0
    dropped_secret = 0
    offline_cfg = EmbedConfig(enabled=False)

    for item in items:
        try:
            res = stage_candidate(
                vault_root,
                project=meta.project,
                provenance_key=item["provenance_key"],
                origin="working_ledger",
                title=item["title"],
                body=item["body"],
                note_type=item["note_type"],
                files=item["files"],
                tags=item["tags"],
                busy_timeout_ms=busy_timeout_ms,
                embed_cfg=offline_cfg,
                now_ts=now_ts,
            )
        except (sqlite3.OperationalError, sqlite3.DatabaseError, OSError) as exc:
            return {
                "status": "fail_open_busy",
                "harvested": harvested,
                "skipped": skipped,
                "dropped_secret": dropped_secret,
                "error": str(exc),
            }
        st = res.get("status")
        if st in ("staged", "merged"):
            harvested += 1
        elif st == "dropped_secret":
            dropped_secret += 1
        else:
            skipped += 1

    return {
        "status": "ok",
        "project": meta.project,
        "harvested": harvested,
        "skipped": skipped,
        "dropped_secret": dropped_secret,
    }


def harvest_git_drift(
    vault_root: Path,
    *,
    project: str,
    commits: list[str] | tuple[str, ...],
    busy_timeout_ms: int = 5000,
    embed_cfg: EmbedConfig | None = None,
    now_ts: float | None = None,
) -> dict[str, Any]:
    """Deterministically harvest fix:/revert:/BREAKING drift commit summaries into staged_candidates."""
    try:
        meta = load_project_meta(vault_root, project)
        if meta.project == GLOBAL_PROJECT_KEY:
            return {"status": "noop_global", "harvested": 0, "skipped": 0, "dropped_secret": 0}
    except ValueError as exc:
        return {"status": "fail_open", "harvested": 0, "skipped": 0, "dropped_secret": 0, "error": str(exc)}

    harvested = 0
    skipped = 0
    dropped_secret = 0
    cfg = embed_cfg or EmbedConfig(enabled=False)

    for raw_line in commits or ():
        m = COMMIT_ONELINE_RE.match(str(raw_line or "").strip())
        if not m:
            continue
        sha = m.group(1).lower()
        subject = m.group(2).strip()
        note_type: str | None = None
        tag_kind = ""
        if BREAKING_COMMIT_RE.search(subject):
            note_type = "decision"
            tag_kind = "breaking"
        elif REVERT_COMMIT_RE.match(subject):
            note_type = "trap"
            tag_kind = "revert"
        elif FIX_COMMIT_RE.match(subject):
            note_type = "trap"
            tag_kind = "fix"
        if note_type is None:
            continue

        title = subject.strip()
        body = f"Git drift commit `{sha}`: {subject}".strip()
        try:
            res = stage_candidate(
                vault_root,
                project=meta.project,
                provenance_key=f"git:{sha}",
                origin="git_commit",
                title=title,
                body=body,
                note_type=note_type,
                tags=["git_drift", tag_kind],
                busy_timeout_ms=busy_timeout_ms,
                embed_cfg=cfg,
                now_ts=now_ts,
            )
        except (sqlite3.OperationalError, sqlite3.DatabaseError, OSError) as exc:
            return {
                "status": "fail_open_busy",
                "harvested": harvested,
                "skipped": skipped,
                "dropped_secret": dropped_secret,
                "error": str(exc),
            }
        st = res.get("status")
        if st in ("staged", "merged"):
            harvested += 1
        elif st == "dropped_secret":
            dropped_secret += 1
        else:
            skipped += 1

    return {
        "status": "ok",
        "project": meta.project,
        "harvested": harvested,
        "skipped": skipped,
        "dropped_secret": dropped_secret,
    }


def list_staged_candidates(
    vault_root: Path,
    *,
    project: str,
    limit: int = 3,
    busy_timeout_ms: int = 5000,
    now_ts: float | None = None,
) -> list[dict[str, Any]]:
    """List top non-expired quarantined staging candidates for a project (never called by recall)."""
    meta = load_project_meta(vault_root, project)
    eff_limit = max(1, min(MAX_STAGED_PER_PROJECT, int(limit or 3)))
    ts = float(now_ts) if now_ts is not None else time.time()

    conn = open_index_db(vault_root, busy_timeout_ms=busy_timeout_ms)
    try:
        conn.execute("DELETE FROM staged_candidates WHERE expires_ts < ?", (ts,))
        rows = conn.execute(
            """
            SELECT id, project, entity, provenance_key, origin, title, body, note_type,
                   files_json, tags_json, proof_count, created_ts, expires_ts
            FROM staged_candidates
            WHERE project = ? AND entity = ?
            ORDER BY proof_count DESC, created_ts DESC, id ASC
            LIMIT ?
            """,
            (meta.project, meta.entity, eff_limit),
        ).fetchall()
        conn.commit()
    finally:
        conn.close()

    out: list[dict[str, Any]] = []
    for r in rows:
        tags_list = json.loads(r["tags_json"] or "[]")
        vrf_tok = next((t for t in tags_list if VRF_RECEIPT_TOKEN_RE.fullmatch(str(t))), None)
        item: dict[str, Any] = {
            "id": str(r["id"]),
            "project": str(r["project"]),
            "entity": str(r["entity"]),
            "provenance_key": str(r["provenance_key"]),
            "origin": str(r["origin"]),
            "title": str(r["title"]),
            "body": str(r["body"]),
            "type": str(r["note_type"]),
            "note_type": str(r["note_type"]),
            "files": json.loads(r["files_json"] or "[]"),
            "tags": tags_list,
            "proof_count": int(r["proof_count"]),
            "created_ts": float(r["created_ts"]),
            "expires_ts": float(r["expires_ts"]),
        }
        if vrf_tok:
            item["vrf_receipt"] = vrf_tok
        out.append(item)
    return out


def count_staged_candidates(
    vault_root: Path,
    *,
    project: str,
    entity: str | None = None,
    busy_timeout_ms: int = 5000,
    now_ts: float | None = None,
) -> int:
    """Return integer count of active non-expired staged candidates (zero body emission for kickstart)."""
    db_file = index_db_path(vault_root)
    if not db_file.is_file():
        return 0
    ts = float(now_ts) if now_ts is not None else time.time()
    try:
        conn = open_index_db(vault_root, busy_timeout_ms=busy_timeout_ms)
    except (sqlite3.Error, OSError, ValueError):
        return 0
    try:
        if entity is not None:
            row = conn.execute(
                "SELECT COUNT(*) FROM staged_candidates WHERE project = ? AND entity = ? AND expires_ts >= ?",
                (project, entity, ts),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT COUNT(*) FROM staged_candidates WHERE project = ? AND expires_ts >= ?",
                (project, ts),
            ).fetchone()
        return int(row[0]) if row is not None else 0
    except sqlite3.Error:
        return 0
    finally:
        conn.close()


def clear_staged_candidates(
    vault_root: Path,
    *,
    project: str,
    ids: list[str] | tuple[str, ...] | None = None,
    busy_timeout_ms: int = 5000,
) -> dict[str, Any]:
    """Clear specific staged candidate IDs or all staged candidates for a project."""
    meta = load_project_meta(vault_root, project)
    conn = open_index_db(vault_root, busy_timeout_ms=busy_timeout_ms)
    try:
        if ids:
            clean_ids = [str(i).strip() for i in ids if str(i).strip()]
            if not clean_ids:
                return {"status": "ok", "project": meta.project, "cleared": 0}
            placeholders = ",".join("?" for _ in clean_ids)
            cur = conn.execute(
                f"DELETE FROM staged_candidates WHERE project = ? AND entity = ? AND id IN ({placeholders})",
                [meta.project, meta.entity, *clean_ids],
            )
            cleared = int(cur.rowcount)
        else:
            cur = conn.execute(
                "DELETE FROM staged_candidates WHERE project = ? AND entity = ?",
                (meta.project, meta.entity),
            )
            cleared = int(cur.rowcount)
        conn.commit()
    finally:
        conn.close()
    return {"status": "ok", "project": meta.project, "cleared": cleared}
