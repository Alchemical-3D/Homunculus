"""Homunculus v2 Markdown-first dynamic memory engine."""

from homunculus.memory.fts_index import MemoryIndex
from homunculus.memory.hygiene import (
    ack_weekly_cleanup,
    audit_vault,
    check_handoff_staleness,
    check_weekly_cleanup,
    promote_principle,
    scan_vault_files,
)
from homunculus.memory.migrate import migrate_vault
from homunculus.memory.recall import kickstart, preflight, recall
from homunculus.memory.store import (
    MemoryChunk,
    add_lesson,
    init_memory,
    init_project,
    list_handoffs,
    parse_frontmatter,
    read_handoff_file,
    resolve_handoff_file,
    save_handoff,
    set_lesson_status,
)
from homunculus.memory.tree import sync_directory_indexes, sync_project_tree

__all__ = [
    "MemoryChunk",
    "MemoryIndex",
    "ack_weekly_cleanup",
    "add_lesson",
    "audit_vault",
    "check_handoff_staleness",
    "check_weekly_cleanup",
    "init_memory",
    "init_project",
    "kickstart",
    "list_handoffs",
    "migrate_vault",
    "parse_frontmatter",
    "preflight",
    "promote_principle",
    "read_handoff_file",
    "recall",
    "resolve_handoff_file",
    "save_handoff",
    "scan_vault_files",
    "set_lesson_status",
    "sync_directory_indexes",
    "sync_project_tree",
]
