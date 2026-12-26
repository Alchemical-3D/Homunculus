"""Clean, thread-safe Python & MCP facade for Homunculus v2 claim verification."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any


def _get_auditor():
    import homunculus.claims.auditor as claims_auditor

    return claims_auditor


def _safe_resolve(path: Path) -> Path:
    try:
        return path.resolve()
    except OSError:
        if path.is_absolute():
            return Path(os.path.normpath(str(path)))
        raise


def _resolve_under(raw: str | Path, base_dir: Path | None) -> str:
    p = Path(raw).expanduser()
    if not p.is_absolute() and base_dir is not None:
        return str(_safe_resolve(base_dir / p))
    return str(_safe_resolve(p))


def verify_target_inprocess(
    target_path: str | Path,
    sources: list[str | Path],
    *,
    entity: str = "",
    use_cache: bool = True,
) -> dict[str, Any]:
    """Run raw deterministic in-process claim verification without mutating the VRF registry."""
    aud = _get_auditor()
    tgt = str(_safe_resolve(Path(target_path).expanduser()))
    srcs = [str(_safe_resolve(Path(s).expanduser())) for s in sources]
    return dict(aud.verify_target_inprocess(target_path=tgt, sources=srcs, entity=entity, use_cache=use_cache))


def verify_multiple_targets(
    target_paths: list[str | Path],
    sources: list[str | Path],
    *,
    entity: str = "",
) -> dict[str, dict[str, Any]]:
    """Shared-SourceIndex batch verification across multiple target files."""
    aud = _get_auditor()
    tgts = [str(_safe_resolve(Path(t).expanduser())) for t in target_paths]
    srcs = [str(_safe_resolve(Path(s).expanduser())) for s in sources]
    return dict(aud.verify_multiple_targets_inprocess(target_paths=tgts, sources=srcs, entity=entity))


def verify_target(
    target: str | Path,
    sources: list[str | Path],
    *,
    repo_root: str | Path | None = None,
    entity: str = "",
    no_cache: bool = False,
    fail_on_tbd: bool = False,
    strict_provenance: bool = False,
    write_repo_manifest: bool = False,
) -> dict[str, Any]:
    """Run deterministic in-process claim verification against authoritative sources."""
    aud = _get_auditor()
    base_dir = _safe_resolve(Path(repo_root).expanduser()) if repo_root else None
    tgt = _resolve_under(target, base_dir)
    src_paths = [_resolve_under(s, base_dir) for s in sources]

    rep = aud.verify_target_inprocess(tgt, src_paths, entity=entity, use_cache=not no_cache)

    unbacked_count = int(rep.get("unbacked_count", 0))
    tbd_count = int(rep.get("tbd_count", 0))
    prov_warnings = list(rep.get("provenance_warnings", []))
    prov_count = len(prov_warnings)

    exit_code = int(
        aud.report_exit_code(
            {
                "unbacked_count": unbacked_count,
                "tbd_count": tbd_count,
                "provenance_warning_count": prov_count,
                "provenance_warnings": prov_warnings,
            },
            strict_provenance=strict_provenance,
            fail_on_tbd=fail_on_tbd,
        )
    )
    ok = exit_code == 0
    issued_receipt = str(rep.get("vrf_token") or "") if ok else ""

    registry_info: dict[str, Any] = {"recorded": False}
    if ok and unbacked_count == 0 and issued_receipt:
        from homunculus.claims.registry import record_verification_receipt

        registry_info = record_verification_receipt(
            repo_root=base_dir,
            target_path=Path(tgt),
            target_sha256=str(rep.get("target_sha256") or ""),
            vrf_token=issued_receipt,
            source_hashes=list(rep.get("source_hashes") or []),
            tbd_count=tbd_count,
            provenance_warning_count=prov_count,
            write_repo_manifest=write_repo_manifest,
        )

    return {
        "status": "ok" if ok else "failed",
        "exit_code": exit_code,
        "target": tgt,
        "sources_checked": int(rep.get("sources_checked", 0)),
        "receipt": issued_receipt,
        "target_sha256": str(rep.get("target_sha256") or ""),
        "supported_count": int(rep.get("supported_count", 0)),
        "unbacked_count": unbacked_count,
        "tbd_count": tbd_count,
        "unbacked_claims": rep.get("unbacked_claims", []),
        "tbd_offenders": rep.get("tbd_offenders", []),
        "provenance_warnings": prov_warnings,
        "registry": registry_info,
    }
