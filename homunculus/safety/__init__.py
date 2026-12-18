"""Homunculus v2 data-boundary and portability safety auditors."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from homunculus.safety.boundary import scan_paths, scan_staged, scan_worktree
    from homunculus.safety.portability import audit_repository

__all__ = ["audit_repository", "scan_paths", "scan_staged", "scan_worktree"]

_BOUNDARY_EXPORTS = frozenset({"scan_paths", "scan_staged", "scan_worktree"})


def __getattr__(name: str) -> Any:
    if name in _BOUNDARY_EXPORTS:
        from homunculus.safety import boundary

        return getattr(boundary, name)
    if name == "audit_repository":
        from homunculus.safety.portability import audit_repository

        return audit_repository
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))
