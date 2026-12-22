"""MCP tool JSON schemas and server initialization instructions for Homunculus v2."""

from __future__ import annotations

from typing import Any

MCP_SERVER_INSTRUCTIONS = (
    "Homunculus engineering & maker rigor server (Priority: 1. Accuracy & Truth > 2. Efficiency > "
    "3. Data Safety > 4. Speed). Tools: homunculus_verify (VRF-<12hex> claim proofs), "
    "homunculus_audit (secret/entity/portability/docs), homunculus_sandbox (CoW validation). "
    "Never invent specs (use [TBD: ...]) or expose secrets. "
    "At the end of every substantial engineering response, emit the compact "
    "`### ▪ Project State Ledger — [Concept: ...]` (Protected, Active | Threat)."
)


def get_tool_definitions() -> list[dict[str, Any]]:
    """Return the canonical 3-tool JSON-RPC MCP tool schemas."""
    return [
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
