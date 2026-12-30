"""MCP tool JSON schemas and server initialization instructions for Homunculus v2."""

from __future__ import annotations

from typing import Any

from homunculus.config import is_memory_pack_enabled

MCP_SERVER_INSTRUCTIONS = (
    "Homunculus engineering & maker rigor server (Priority: 1. Accuracy & Truth > 2. Data Safety > "
    "3. Efficiency > 4. Speed). Tools: homunculus_verify (VRF-<12hex> claim proofs), "
    "homunculus_audit (secret/entity/portability/docs), homunculus_sandbox (CoW validation). "
    "Never invent specs (use [TBD: ...]) or expose secrets. "
    "After responses that edit files, verify specs, or change project state (omit on read-only Q&A/audits), "
    "emit the compact `### ▪ Project State Ledger — [Concept: ...]` (Protected, Active | Threat)."
)

_MEMORY_INSTRUCTIONS_SUFFIX = (
    " Optional Memory Pack enabled: homunculus_memory (kickstart, recall with file_path preflight, "
    "surprisal-gated remember with Nomic reconsolidation, update, handoff, approval-gated distill)."
)


def get_server_instructions(*, include_memory: bool | None = None) -> str:
    """Return server instructions; zero memory prose when optional memory pack is inactive."""
    mem_on = is_memory_pack_enabled() if include_memory is None else bool(include_memory)
    return MCP_SERVER_INSTRUCTIONS + _MEMORY_INSTRUCTIONS_SUFFIX if mem_on else MCP_SERVER_INSTRUCTIONS


def _memory_tool_schema() -> dict[str, Any]:
    return {
        "name": "homunculus_memory",
        "description": (
            "Obsidian-native atomic Markdown memory with Nomic+FTS5 hybrid recall, "
            "entity firewall, reconsolidation gating, git-drift handoffs, and approval-gated document distillation."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["kickstart", "recall", "remember", "update", "handoff", "distill"],
                    "description": "Memory operation to perform.",
                },
                "project": {"type": "string", "description": "Project key (or 'global' for shared notes)."},
                "repo_path": {"type": "string", "description": "Optional git repo directory for kickstart/handoff."},
                "query": {"type": "string", "description": "Search query for recall or optional kickstart recall."},
                "entity": {"type": "string", "description": "Entity boundary filter for recall."},
                "file_path": {"type": "string", "description": "Target file path for preflight overlap boost in recall."},
                "include_archived": {"type": "boolean", "description": "Include superseded/archived notes in recall."},
                "include_references": {
                    "type": "boolean",
                    "description": "Include priority-capped distilled reference sheets in recall (default true).",
                },
                "limit": {"type": "integer", "description": "Maximum notes returned by recall (1-30)."},
                "char_budget": {"type": "integer", "description": "Total character budget for fence-safe recall output."},
                "title": {"type": "string", "description": "Concise title for remember, handoff, or distill."},
                "body": {"type": "string", "description": "Markdown body for remember, update, or distill."},
                "type": {
                    "type": "string",
                    "enum": ["trap", "decision", "invariant", "pattern"],
                    "description": "Atomic memory classification for remember.",
                },
                "status": {
                    "type": "string",
                    "enum": ["pinned", "active", "superseded", "archived"],
                    "description": "Lifecycle status stored strictly in YAML frontmatter.",
                },
                "files": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Linked workspace file paths for overlap-boosted recall.",
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Concise tags for remember, update, or distill.",
                },
                "supersedes": {"type": "string", "description": "Prior MEM-<8hex> ID superseded by remember."},
                "force_new": {"type": "boolean", "description": "Bypass >=0.86 conflict gate to keep both notes."},
                "dry_run": {
                    "type": "boolean",
                    "description": "Preview remember, handoff, or distill without writing (defaults to true for distill).",
                },
                "id": {"type": "string", "description": "Target MEM-<8hex> ID for update."},
                "summary": {"type": "string", "description": "Checkpoint summary for handoff."},
                "next_steps": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Concrete next actions for handoff.",
                },
                "vrf_receipt": {"type": "string", "description": "Optional VRF-<12hex> receipt for handoff or distill."},
                "source_file": {"type": "string", "description": "Source document path or URL for distill."},
                "source_sha256": {
                    "type": "string",
                    "description": "64-hex SHA-256 digest of the source file for distill dedup.",
                },
                "source_pages": {
                    "type": "string",
                    "description": "Optional page/slide range distilled (e.g. '1-12,40-45').",
                },
                "force": {
                    "type": "boolean",
                    "description": "Overwrite an existing reference sheet for the same source in distill.",
                },
                "memory_root": {"type": "string", "description": "Optional explicit vault directory override."},
            },
            "required": ["action"],
        },
    }


def get_tool_definitions(*, include_memory: bool | None = None) -> list[dict[str, Any]]:
    """Return canonical MCP tool schemas (3 core tools, +1 homunculus_memory when memory pack is active)."""
    tools: list[dict[str, Any]] = [
        {
            "name": "homunculus_verify",
            "description": (
                "Deterministic claim, dimensional math, and citation verification producing a VRF-<12hex> receipt."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "target": {"type": "string", "description": "Path to target Markdown document to verify"},
                    "sources": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Authoritative source files or directories",
                    },
                    "repo_root": {"type": "string", "description": "Optional repository root for relative anchors"},
                    "no_cache": {"type": "boolean"},
                    "fail_on_tbd": {"type": "boolean"},
                    "strict_provenance": {"type": "boolean"},
                    "write_repo_manifest": {"type": "boolean"},
                },
                "required": ["target", "sources"],
            },
        },
        {
            "name": "homunculus_audit",
            "description": (
                "Run data-boundary/secret scan, portability check, VRF staleness check, or optional repo docs audit."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "mode": {
                        "type": "string",
                        "enum": [
                            "boundary_worktree",
                            "boundary_staged",
                            "boundary_paths",
                            "portability",
                            "repo_docs",
                            "vrf_staleness",
                        ],
                    },
                    "repo": {"type": "string"},
                    "paths": {"type": "array", "items": {"type": "string"}},
                    "safety_config": {"type": "string"},
                },
                "required": ["mode"],
            },
        },
        {
            "name": "homunculus_sandbox",
            "description": "Cross-OS Copy-on-Write sandbox status and isolated dry-run execution.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "mode": {"type": "string", "enum": ["status", "dry_run"]},
                    "target_dir": {"type": "string"},
                    "command": {"type": "array", "items": {"type": "string"}},
                    "timeout_s": {"type": "integer"},
                },
                "required": ["mode"],
            },
        },
    ]
    mem_on = is_memory_pack_enabled() if include_memory is None else bool(include_memory)
    if mem_on:
        tools.append(_memory_tool_schema())
    return tools
