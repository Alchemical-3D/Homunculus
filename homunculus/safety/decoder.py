"""Multi-encoding binary/text detector and anti-zip-bomb container extractor for Homunculus safety."""

from __future__ import annotations

from pathlib import Path

from homunculus.safety.policy import (
    ZIP_MAX_COMPRESSION_RATIO,
    ZIP_MAX_ENTRIES,
    ZIP_MAX_UNCOMPRESSED_BYTES,
    ZIP_RATIO_MIN_BYTES,
    ZIP_TEXT_MEMBER_EXTS,
)


def _is_nul_poisoned_text(sample: bytes) -> bool:
    """Detect UTF-8/ASCII text poisoned with stray or leading NUL bytes to trick git into binary mode."""
    stripped = sample.replace(b"\x00", b"")
    if not stripped:
        return False
    # Trim up to 3 trailing bytes when sliced at an arbitrary window boundary so a split multi-byte UTF-8 char stays valid.
    candidate = stripped
    decoded: str | None = None
    for trim in range(4):
        piece = candidate[:-trim] if trim else candidate
        if not piece:
            return False
        try:
            decoded = piece.decode("utf-8")
            break
        except UnicodeDecodeError:
            if len(sample) < 8192:
                return False
    if not decoded:
        return False
    printable = sum(1 for ch in decoded if ch in "\t\n\r" or ch.isprintable())
    return (printable / len(decoded)) >= 0.85


def detect_text_encoding(sample: bytes) -> tuple[str | None, int]:
    """Return (encoding_name, bom_len) or (None, 0) for genuine binary."""
    if not sample:
        return ("utf-8", 0)
    if sample.startswith(b"\xff\xfe\x00\x00"):
        return ("utf-32-le", 4)
    if sample.startswith(b"\x00\x00\xfe\xff"):
        return ("utf-32-be", 4)
    if sample.startswith(b"\xff\xfe"):
        return ("utf-16-le", 2)
    if sample.startswith(b"\xfe\xff"):
        return ("utf-16-be", 2)

    head = sample[:8192]
    if b"\x00" not in head:
        return ("utf-8", 0)

    if len(head) >= 4:
        evens = head[0::2]
        odds = head[1::2]
        even_nulls = evens.count(0)
        odd_nulls = odds.count(0)
        if odd_nulls >= max(2, int(len(odds) * 0.4)) and even_nulls == 0:
            return ("utf-16-le", 0)
        if even_nulls >= max(2, int(len(evens) * 0.4)) and odd_nulls == 0:
            return ("utf-16-be", 0)

    if _is_nul_poisoned_text(head):
        return ("utf-8", 0)

    # Guard against leading NUL-padding attacks (>8 KiB of leading 0x00 followed by cleartext secrets).
    if len(sample) > 8192 and not head.strip(b"\x00"):
        after_pad = sample.lstrip(b"\x00")[:8192]
        if after_pad and _is_nul_poisoned_text(after_pad):
            return ("utf-8", 0)
    return (None, 0)


def decode_candidate_text_bytes(raw: bytes) -> str | None:
    """Decode UTF-8, UTF-16 (with or without BOM), or UTF-32 text; return None for genuine binary."""
    enc, bom_len = detect_text_encoding(raw)
    if enc is None:
        return None
    body = raw[bom_len:]
    if enc.startswith("utf-32") and len(body) % 4 != 0:
        body = body[: len(body) - (len(body) % 4)]
    elif enc.startswith("utf-16") and len(body) % 2 != 0:
        body = body[:-1]
    return body.decode(enc, errors="replace")


def extract_zip_text_members(
    rel: str,
    source: Path | bytes | bytearray | memoryview,
) -> tuple[list[tuple[str, bytes]], list[str]]:
    """Safely extract XML/.rels/.model members from .xlsx/.docx/.3mf ZIP containers with anti-zip-bomb guards.

    Returns (members_list_of_(label, raw_bytes), bomb_or_corrupt_findings).
    """
    import io
    import zipfile
    import zlib

    members: list[tuple[str, bytes]] = []
    findings: list[str] = []
    zip_target: Path | io.BytesIO = source if isinstance(source, Path) else io.BytesIO(bytes(source))
    try:
        with zipfile.ZipFile(zip_target, "r") as zf:
            infos = zf.infolist()
            if len(infos) > ZIP_MAX_ENTRIES:
                return (
                    [],
                    [
                        f"[ARCHIVE_BOMB_OR_CORRUPT_CONTAINER] {rel}: Entry count {len(infos)} exceeds limit ({ZIP_MAX_ENTRIES})."
                    ],
                )
            declared_total = 0
            actual_total = 0
            for info in infos:
                if info.is_dir():
                    continue
                declared_total += max(0, int(info.file_size))
                if declared_total > ZIP_MAX_UNCOMPRESSED_BYTES:
                    return (
                        [],
                        [
                            f"[ARCHIVE_BOMB_OR_CORRUPT_CONTAINER] {rel}: Total declared uncompressed bytes ({declared_total}) exceeds limit ({ZIP_MAX_UNCOMPRESSED_BYTES})."
                        ],
                    )
                if info.file_size > ZIP_RATIO_MIN_BYTES:
                    comp_sz = max(1, int(info.compress_size))
                    ratio = float(info.file_size) / float(comp_sz)
                    if ratio > ZIP_MAX_COMPRESSION_RATIO:
                        return (
                            [],
                            [
                                f"[ARCHIVE_BOMB_OR_CORRUPT_CONTAINER] {rel}::{info.filename}: Compression ratio {ratio:.1f}x exceeds safe limit ({ZIP_MAX_COMPRESSION_RATIO}x)."
                            ],
                        )
                if not info.filename.lower().endswith(ZIP_TEXT_MEMBER_EXTS):
                    continue
                buf = bytearray()
                comp_sz_m = max(1, int(info.compress_size))
                with zf.open(info, "r") as mfh:
                    while True:
                        chunk = mfh.read(65536)
                        if not chunk:
                            break
                        actual_total += len(chunk)
                        if actual_total > ZIP_MAX_UNCOMPRESSED_BYTES:
                            return (
                                [],
                                [
                                    f"[ARCHIVE_BOMB_OR_CORRUPT_CONTAINER] {rel}: Streaming decompressed size exceeds {ZIP_MAX_UNCOMPRESSED_BYTES} bytes."
                                ],
                            )
                        buf.extend(chunk)
                        if len(buf) > ZIP_RATIO_MIN_BYTES and (len(buf) / comp_sz_m) > ZIP_MAX_COMPRESSION_RATIO:
                            return (
                                [],
                                [
                                    f"[ARCHIVE_BOMB_OR_CORRUPT_CONTAINER] {rel}::{info.filename}: Actual streamed compression ratio exceeds {ZIP_MAX_COMPRESSION_RATIO}x."
                                ],
                            )
                members.append((f"{rel}::{info.filename}", bytes(buf)))
    except (zipfile.BadZipFile, zlib.error, RuntimeError, EOFError, ValueError, OSError) as exc:
        findings.append(f"[ARCHIVE_BOMB_OR_CORRUPT_CONTAINER] {rel}: Invalid or unreadable archive container ({exc}).")
    return members, findings
