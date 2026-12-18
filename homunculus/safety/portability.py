"""Clean facade around Homunculus zero-PII / zero-pip portability auditor."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def audit_repository(repo_root: str | Path, extra_forbidden_tokens: list[str] | None = None) -> dict[str, Any]:
    import homunculus.safety._portability_engine as eng

    return eng.audit_repository(Path(repo_root).expanduser().resolve(), extra_forbidden_tokens=extra_forbidden_tokens)
