"""Clean, thread-safe Python & MCP facade for Homunculus v2 claim verification."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from homunculus._compat_paths import load_engine_module

_ENGINE_PATH = Path(__file__).resolve().parent / "_engine.py"


def _get_engine():
    return load_engine_module("homunculus._verify_claims_engine", _ENGINE_PATH)


def verify_target(
    target: str | Path,
    sources: list[str | Path],
    *,
    repo_root: str | Path | None = None,  # noqa: ARG001 - reserved for API parity
    entity: str = "",
    no_cache: bool = False,
) -> dict[str, Any]:
    """Run deterministic in-process claim verification against authoritative sources."""
    eng = _get_engine()
    tgt = str(Path(target).expanduser().resolve())
    src_paths = [str(Path(s).expanduser().resolve()) for s in sources]

    prev_disable = os.environ.get("HOMUNCULUS_DISABLE_FASTPATH")
    if no_cache:
        os.environ["HOMUNCULUS_DISABLE_FASTPATH"] = "1"
    try:
        rep = eng.verify_target_inprocess(tgt, src_paths, entity=entity)
    finally:
        if no_cache:
            if prev_disable is None:
                os.environ.pop("HOMUNCULUS_DISABLE_FASTPATH", None)
            else:
                os.environ["HOMUNCULUS_DISABLE_FASTPATH"] = prev_disable

    unbacked_count = int(rep.get("unbacked_count", 0))
    ok = unbacked_count == 0
    return {
        "status": "ok" if ok else "failed",
        "exit_code": 0 if ok else 1,
        "target": tgt,
        "sources_checked": int(rep.get("sources_checked", 0)),
        "receipt": str(rep.get("vrf_token") or ""),
        "target_sha256": str(rep.get("target_sha256") or ""),
        "supported_count": int(rep.get("supported_count", 0)),
        "unbacked_count": unbacked_count,
        "tbd_count": int(rep.get("tbd_count", 0)),
        "unbacked_claims": rep.get("unbacked_claims", []),
        "tbd_offenders": rep.get("tbd_offenders", []),
        "provenance_warnings": rep.get("provenance_warnings", []),
    }
