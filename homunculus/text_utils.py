"""Layer-0 zero-heavy-import text decoding, YAML frontmatter, cleanroom digests, and safe body readers."""

from __future__ import annotations

import codecs
import re
from pathlib import Path
from typing import Any

CLEANROOM_FORBIDDEN_SHA256: frozenset[str] = frozenset(
    {
        "006e859119a65852bcd4db4279a10462c3b4b910e940863f2a4a5598b11867c6",
        "67534844ed84422fd1175541de8159dd5f341089b93971b84ca3a7bc5abdbfd7",
        "fe5ef45dd1860bd3e49cf94307153e10cf45b9decea8f29ef54e9d6d5e212011",
        "81651bb716e09cc0724f2fd881c268098d83b9c3ec1d6697aedb0f3aefe5084d",
        "977aa0a5bc4be3b497fe31ff0db3185b2a502546a5d1e3eca50fbb7f1aa66baa",
        "7df90d0bcfee1d2484228c0ca2e0279471587536a6bd42642d890beff4efdfbc",
        "1e19681259d3cfe1e3ad46a7723e3e4535a9cac8ab5f96cac950b535f65b3c37",
        "4deef0f5764e4bc89f4ac6c6f3fe473892b3e287d2dad15dd0c895b3f13b6370",
        "802a5416dc59d7ac669bcf803e64b40b87187e475c7556cc4c4a45a37d79ff6a",
        "129e9cc0d21b429986663b4e6cf6ee934fb3b9fea8834052ea57aca5fd03c357",
        "bc696bc0c6719b23cd38d26010454e9ca9e6c744de6b3883cd9b39e2497617dc",
        "adcadeec55be7018c3335a39f019fbe62f2497f1e7cc0e3022236e7269fb6176",
        "8249d2c3468df10e22dbbcd6a3ddd4c6e9dd777783539e319b182bc21c61e682",
    }
)

ALLOWED_PLACEHOLDER_USERS: frozenset[str] = frozenset(
    {"user", "username", "your_user", "your-user", "engineer", "developer", "example"}
)

RE_POSIX_HOME = re.compile(r"(?<![A-Za-z0-9_])/(?:home|Users)/([A-Za-z0-9._-]+)")
RE_WIN_USERS = re.compile(r"(?<![A-Za-z0-9_])[A-Za-z]:\\\\?Users\\\\?([A-Za-z0-9._-]+)", re.IGNORECASE)
WIKILINK_RE = re.compile(r"\[\[([^\]|#]+)")

MAX_HANDOFF_BODY_BYTES = 512 * 1024
_ALLOWED_ENV_TEMPLATES = frozenset({".env.example", ".env.template", ".env.sample"})
_BLOCKED_BODY_FILENAMES = frozenset(
    {"id_rsa", "id_ed25519", "id_ecdsa", "id_dsa", "credentials.json", "token.json", ".netrc"}
)
_BLOCKED_BODY_EXTS = (".env", ".pem", ".key", ".p12", ".pfx", ".keystore")


def decode_file_text(raw_bytes: bytes) -> str:
    """Decode raw bytes honoring UTF-32/UTF-16/UTF-8 BOMs and BOM-less UTF-16/32 heuristics."""
    for bom, enc in (
        (codecs.BOM_UTF32_LE, "utf-32-le"),
        (codecs.BOM_UTF32_BE, "utf-32-be"),
        (codecs.BOM_UTF16_LE, "utf-16-le"),
        (codecs.BOM_UTF16_BE, "utf-16-be"),
        (codecs.BOM_UTF8, "utf-8-sig"),
    ):
        if raw_bytes.startswith(bom):
            return raw_bytes[len(bom) :].decode(enc, errors="replace")
    if b"\x00" in raw_bytes[:512]:
        for enc in ("utf-16-le", "utf-16-be", "utf-32-le", "utf-32-be"):
            try:
                decoded = raw_bytes.decode(enc)
                if any(ch.isprintable() for ch in decoded[:128]):
                    return decoded
            except UnicodeDecodeError:
                continue
    return raw_bytes.decode("utf-8", errors="replace")


def parse_frontmatter_full(text: str, *, coerce_bools: bool = False) -> tuple[dict[str, Any], str, int]:
    """Parse leading flat/folded YAML frontmatter without PyYAML.

    Returns (fields_dict, body_after_frontmatter, body_start_line_1based).
    """
    norm = text.replace("\r\n", "\n")
    lines = norm.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return {}, text, 1
    end_idx = 0
    fields: dict[str, Any] = {}
    current_key: str | None = None
    for idx in range(1, len(lines)):
        stripped_nl = lines[idx].rstrip("\n")
        if stripped_nl.strip() == "---":
            end_idx = idx
            break
        if stripped_nl.lstrip().startswith("#"):
            continue
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", stripped_nl)
        if m:
            current_key = m.group(1).strip()
            val = m.group(2).strip()
            if val in (">-", ">", "|", "|-"):
                fields[current_key] = ""
            else:
                if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
                    val = val[1:-1]
                if coerce_bools and val.lower() == "true":
                    fields[current_key] = True
                elif coerce_bools and val.lower() == "false":
                    fields[current_key] = False
                else:
                    fields[current_key] = val
        elif current_key and (stripped_nl.startswith("  ") or stripped_nl.startswith("\t")):
            prev = str(fields.get(current_key, ""))
            fields[current_key] = (prev + " " + stripped_nl.strip()).strip()
        elif not stripped_nl.strip():
            continue
        else:
            current_key = None
    if end_idx == 0:
        return {}, text, 1
    return fields, "".join(lines[end_idx + 1 :]), end_idx + 2


def parse_frontmatter(text: str) -> dict[str, str]:
    """Return flat string-valued frontmatter dictionary."""
    fields, _body, _line = parse_frontmatter_full(text)
    return {k: str(v) for k, v in fields.items()}


def yaml_quote(value: str) -> str:
    """Escape backslashes, quotes, and newlines for flat single-line YAML frontmatter strings."""
    cleaned = str(value).replace("\r", " ").replace("\n", " ")
    return cleaned.replace("\\", "\\\\").replace('"', '\\"')


def update_frontmatter_fields(text: str, updates: dict[str, str]) -> str:
    """Update existing YAML frontmatter fields strictly inside the leading --- block."""
    if not updates or not text.startswith("---"):
        return text
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return text
    end_idx = None
    for idx in range(1, min(len(lines), 80)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return text
    for idx in range(1, end_idx):
        stripped = lines[idx].strip()
        if not stripped or stripped.startswith("#") or ":" not in stripped:
            continue
        key = stripped.split(":", 1)[0].strip()
        if key in updates and updates[key]:
            eol = "\r\n" if lines[idx].endswith("\r\n") else ("\n" if lines[idx].endswith("\n") else "")
            lines[idx] = f'{key}: "{yaml_quote(updates[key])}"{eol}'
    return "".join(lines)


def replace_last_marker_block(
    text: str,
    start_marker: str,
    end_marker: str,
    replacement: str,
) -> tuple[str, bool]:
    """Replace the last start/end marker block via literal slicing (immune to regex escapes)."""
    start_idx = text.rfind(start_marker)
    if start_idx == -1:
        return text, False
    end_idx = text.find(end_marker, start_idx + len(start_marker))
    if end_idx == -1:
        return text, False
    return text[:start_idx] + replacement + text[end_idx + len(end_marker) :], True


def is_blocked_credential_filename(name: str) -> bool:
    """Return True if a filename matches secret/credential file patterns (excluding .env templates)."""
    low = name.lower()
    if low in _ALLOWED_ENV_TEMPLATES:
        return False
    if low == ".env" or low.startswith(".env.") or low.endswith(_BLOCKED_BODY_EXTS):
        return True
    if low in _BLOCKED_BODY_FILENAMES:
        return True
    if low.startswith(("client_secret", "token_")) and low.endswith(".json"):
        return True
    if low.startswith(("id_rsa.", "id_ed25519.", "id_ecdsa.", "id_dsa.")):
        return True
    return False


def read_handoff_body_file(
    raw_path: str | Path,
    *,
    context: str = "homunculus_memory",
    max_bytes: int = MAX_HANDOFF_BODY_BYTES,
) -> str:
    """Safely read a UTF-8 handoff body file (<= 512 KB), blocking credential paths including symlink targets."""
    bf_raw = Path(raw_path).expanduser()
    try:
        bf_resolved = bf_raw.resolve()
    except OSError as exc:
        raise ValueError(f"{context} body_file cannot be resolved: {bf_raw} ({exc})") from exc
    for candidate_name in (bf_raw.name, bf_resolved.name):
        if is_blocked_credential_filename(candidate_name):
            raise ValueError(f"{context} body_file blocked credential filename: {candidate_name}")
    if not bf_resolved.is_file():
        raise ValueError(f"{context} body_file does not exist or is not a file: {bf_raw}")
    size = bf_resolved.stat().st_size
    if size > max_bytes:
        raise ValueError(f"{context} body_file exceeds 512 KB limit ({size} B)")
    return bf_resolved.read_text(encoding="utf-8").strip()
