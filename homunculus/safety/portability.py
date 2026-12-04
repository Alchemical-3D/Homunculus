"""Clean facade around Homunculus zero-PII / zero-pip portability auditor."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from homunculus._compat_paths import load_engine_module

_ENGINE_PATH = Path(__file__).resolve().parent / "_portability_engine.py"


def audit_repository(repo_root: str | Path, extra_forbidden_tokens: list[str] | None = None) -> dict[str, Any]:
    eng = load_engine_module("homunculus._portability_engine", _ENGINE_PATH)
    return eng.audit_repository(Path(repo_root).expanduser().resolve(), extra_forbidden_tokens=extra_forbidden_tokens)
