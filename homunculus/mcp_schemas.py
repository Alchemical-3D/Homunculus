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
            "Obsidian-native Markdown memory: kickstart, Nomic+FTS5 recall, surprisal remember, "
            "update, git-drift handoff, approval-gated distill."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["kickstart", "recall", "remember", "update", "handoff", "distill"],
                },
                "project": {"type": "string", "description": "Project key or 'global'."},
                "repo_path": {"type": "string"},
                "query": {"type": "string"},
                "entity": {"type": "string"},
                "file_path": {"type": "string", "description": "Preflight overlap-boost path."},
                "include_archived": {"type": "boolean"},
                "include_references": {"type": "boolean"},
                "limit": {"type": "integer"},
                "char_budget": {"type": "integer"},
                "title": {"type": "string"},
                "body": {"type": "string"},
                "type": {"type": "string", "enum": ["trap", "decision", "invariant", "pattern"]},
                "status": {"type": "string", "enum": ["pinned", "active", "superseded", "archived"]},
                "files": {"type": "array", "items": {"type": "string"}},
                "tags": {"type": "array", "items": {"type": "string"}},
                "supersedes": {"type": "string", "description": "Prior MEM-<8hex>."},
                "force_new": {"type": "boolean"},
                "dry_run": {"type": "boolean", "description": "Preview without writing (default true for distill)."},
                "id": {"type": "string", "description": "Target MEM-<8hex> for update."},
                "summary": {"type": "string"},
                "next_steps": {"type": "array", "items": {"type": "string"}},
                "vrf_receipt": {"type": "string", "description": "VRF-<12hex> receipt."},
                "source_file": {"type": "string", "description": "Distill source path or URL."},
                "source_sha256": {"type": "string", "description": "64-hex source SHA-256."},
                "source_pages": {"type": "string"},
                "force": {"type": "boolean", "description": "Overwrite existing reference sheet."},
                "memory_root": {"type": "string"},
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
