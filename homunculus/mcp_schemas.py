"""MCP tool JSON schemas and server initialization instructions for Homunculus v2."""

from __future__ import annotations

from typing import Any

MCP_SERVER_INSTRUCTIONS = (
    "Homunculus engineering rigor server (Priority: 1. Accuracy & Truth > 2. Efficiency > "
    "3. Data Safety > 4. Speed). Tools: homunculus_memory (kickstart/preflight/recall/add/handoff), "
    "homunculus_verify (VRF-<12hex> claim proofs), homunculus_audit (secret/entity/portability), "
    "homunculus_sandbox (CoW validation). Never invent specs (use [TBD: ...]) or expose secrets. "
    "At the end of every substantial engineering response, emit the compact `### ▪ Project State Ledger — [Concept: ...]` "
    "(Memory [verbatim `ledger_memory_line` or `None`], Protected, Active | Threat)."
)


def get_tool_definitions() -> list[dict[str, Any]]:
    """Return the canonical 4-tool JSON-RPC MCP tool schemas."""
    return [
        {
            "name": "homunculus_memory",
            "description": (
                "Dynamic Markdown-first FTS5 (+ opt-in local embeddings) engineering memory. "
                "Actions: kickstart, preflight, recall, add, set_status, handoff, list_handoffs, sync_tree, "
                "audit, weekly_cleanup, promote_principle, migrate, init, init_project."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": [
                            "kickstart",
                            "preflight",
                            "recall",
                            "add",
                            "set_status",
                            "handoff",
                            "list_handoffs",
                            "sync_tree",
                            "audit",
                            "weekly_cleanup",
                            "promote_principle",
                            "migrate",
                            "init",
                            "init_project",
                        ],
                    },
                    "memory_root": {"type": "string", "description": "Optional explicit <memory_root> path"},
                    "project": {"type": "string"},
                    "entity": {"type": "string"},
                    "compartment": {"type": "string"},
                    "repo_path": {"type": "string"},
                    "query": {"type": "string"},
                    "target_file": {"type": "string"},
                    "handoff_file": {
                        "type": "string",
                        "description": "Optional dated handoff filename or substring for forking/rewinding on kickstart",
                    },
                    "lesson_id": {"type": "string"},
                    "title": {"type": "string"},
                    "symptom": {"type": "string"},
                    "root_cause": {"type": "string"},
                    "guardrail": {"type": "string"},
                    "context": {"type": "string"},
                    "rule": {"type": "string"},
                    "summary": {"type": "string"},
                    "body": {
                        "type": "string",
                        "description": "Full rich Markdown handoff body written verbatim to Handoffs/<Project>/",
                    },
                    "body_file": {
                        "type": "string",
                        "description": "Optional path to a UTF-8 Markdown file (<= 512 KB) to ingest as the handoff body without re-emitting inline",
                    },
                    "next_steps": {"type": "array", "items": {"type": "string"}},
                    "head_sha": {"type": "string"},
                    "vrf_receipt": {"type": "string"},
                    "memory_anchors": {"type": "array", "items": {"type": "string"}},
                    "referenced_files": {"type": "array", "items": {"type": "string"}},
                    "status": {"type": "string", "enum": ["pinned", "active", "archived"]},
                    "archetype": {"type": "string", "enum": ["TRAP", "DEAD-END", "TRADE-OFF", "WIN", "NOTE"]},
                    "scope": {"type": "string"},
                    "files": {"type": "array", "items": {"type": "string"}},
                    "reason": {"type": "string"},
                    "include_archived": {"type": "boolean"},
                    "compact": {
                        "type": "boolean",
                        "description": "Return lean 1-line handles instead of full bodies (best for N=0 probes or parallel reads)",
                    },
                    "dry_run": {"type": "boolean"},
                    "ack": {
                        "type": "boolean",
                        "description": "For weekly_cleanup: mark the current week's cleanup addressed/dismissed and stamp a fresh baseline",
                    },
                    "top_k": {"type": "integer"},
                    "limit": {"type": "integer", "description": "Max items returned by list_handoffs (default 20; 0 for all)"},
                    "char_budget": {"type": "integer"},
                    "mode": {"type": "string", "enum": ["headless", "obsidian"]},
                },
                "required": ["action"],
            },
        },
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
                "Run data-boundary/secret scan, portability check, memory hygiene lint, or optional repo docs audit."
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
                            "memory_hygiene",
                            "repo_docs",
                            "vrf_staleness",
                        ],
                    },
                    "repo": {"type": "string"},
                    "paths": {"type": "array", "items": {"type": "string"}},
                    "safety_config": {"type": "string"},
                    "memory_root": {"type": "string"},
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
