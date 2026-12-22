"""Pure-stdlib Nomic embeddings client, vector validation, and RRF rank fusion."""

from __future__ import annotations

import json
import math
import os
import struct
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from homunculus.config import load_config

DEFAULT_EMBED_URL = "http://127.0.0.1:8085/v1/embeddings"
DEFAULT_EMBED_MODEL = "text-embedding-nomic-embed-text-v1.5"
DOC_PREFIX = "search_document: "
QUERY_PREFIX = "search_query: "


@dataclass(frozen=True)
class EmbedConfig:
    """Resolved local embedding endpoint configuration."""

    enabled: bool = True
    base_url: str = DEFAULT_EMBED_URL
    model: str = DEFAULT_EMBED_MODEL
    probe_timeout_s: float = 1.5
    batch_timeout_s: float = 8.0
    batch_size: int = 16
    max_chars: int = 6000

    @property
    def model_key(self) -> str:
        return self.model


def _parse_bool(raw: Any, default: bool) -> bool:
    if isinstance(raw, bool):
        return raw
    if raw is None:
        return default
    low = str(raw).strip().lower()
    if low in ("1", "true", "yes", "on"):
        return True
    if low in ("0", "false", "no", "off"):
        return False
    return default


def _parse_float(raw: Any, default: float, *, low: float, high: float) -> float:
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(val):
        return default
    return max(low, min(high, val))


def _parse_int(raw: Any, default: int, *, low: int, high: int) -> int:
    try:
        val = int(raw)
    except (TypeError, ValueError):
        return default
    return max(low, min(high, val))


def resolve_embed_config(
    config: dict[str, Any] | None = None,
    *,
    start_dir: Path | None = None,
) -> EmbedConfig:
    """Resolve embedding settings from .homunculus.json + environment overrides."""
    cfg_dict = config
    if cfg_dict is None:
        cfg_dict, _ = load_config(start_dir)
    mem_cfg = cfg_dict.get("memory") if isinstance(cfg_dict, dict) else None
    emb_cfg = mem_cfg.get("embeddings") if isinstance(mem_cfg, dict) else None
    if not isinstance(emb_cfg, dict):
        emb_cfg = {}

    enabled = _parse_bool(emb_cfg.get("enabled"), True)
    base_url = str(emb_cfg.get("base_url") or DEFAULT_EMBED_URL).strip() or DEFAULT_EMBED_URL
    model = str(emb_cfg.get("model") or DEFAULT_EMBED_MODEL).strip() or DEFAULT_EMBED_MODEL
    probe_timeout_s = _parse_float(emb_cfg.get("probe_timeout_s"), 1.5, low=0.2, high=10.0)
    batch_timeout_s = _parse_float(emb_cfg.get("batch_timeout_s"), 8.0, low=0.5, high=60.0)
    batch_size = _parse_int(emb_cfg.get("batch_size"), 16, low=1, high=64)
    max_chars = _parse_int(emb_cfg.get("max_chars"), 6000, low=256, high=24000)

    if "HOMUNCULUS_EMBED_ENABLED" in os.environ:
        enabled = _parse_bool(os.environ.get("HOMUNCULUS_EMBED_ENABLED"), enabled)
    env_url = (os.environ.get("HOMUNCULUS_EMBED_URL") or "").strip()
    if env_url:
        base_url = env_url
    env_model = (os.environ.get("HOMUNCULUS_EMBED_MODEL") or "").strip()
    if env_model:
        model = env_model
    if "HOMUNCULUS_EMBED_TIMEOUT_S" in os.environ:
        probe_timeout_s = _parse_float(
            os.environ.get("HOMUNCULUS_EMBED_TIMEOUT_S"), probe_timeout_s, low=0.2, high=10.0
        )

    return EmbedConfig(
        enabled=enabled,
        base_url=base_url,
        model=model,
        probe_timeout_s=probe_timeout_s,
        batch_timeout_s=batch_timeout_s,
        batch_size=batch_size,
        max_chars=max_chars,
    )


def validate_vector(vec: Any, *, expected_dim: int | None = None) -> list[float] | None:
    """Validate and L2-normalize an embedding vector; reject NaN, Inf, zero-norm, or wrong dim."""
    if not isinstance(vec, (list, tuple)) or not vec:
        return None
    if expected_dim is not None and len(vec) != expected_dim:
        return None
    out: list[float] = []
    norm_sq = 0.0
    for item in vec:
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            return None
        val = float(item)
        if not math.isfinite(val):
            return None
        out.append(val)
        norm_sq += val * val
    if not math.isfinite(norm_sq) or norm_sq <= 1e-16:
        return None
    norm = math.sqrt(norm_sq)
    return [v / norm for v in out]


def pack_vector(vec: list[float]) -> bytes:
    """Pack a validated float vector into little-endian float32 bytes."""
    return struct.pack(f"<{len(vec)}f", *vec)


def unpack_vector(blob: bytes, expected_dim: int) -> list[float] | None:
    """Unpack and re-validate a float32 vector BLOB; returns None on corruption."""
    if not isinstance(blob, (bytes, bytearray, memoryview)) or expected_dim <= 0:
        return None
    raw = bytes(blob)
    if len(raw) != expected_dim * 4:
        return None
    try:
        vals = list(struct.unpack(f"<{expected_dim}f", raw))
    except struct.error:
        return None
    return validate_vector(vals, expected_dim=expected_dim)


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Compute bounded cosine similarity between two unit-normalized vectors."""
    if not vec_a or len(vec_a) != len(vec_b):
        return 0.0
    dot = 0.0
    for a, b in zip(vec_a, vec_b):
        dot += a * b
    if not math.isfinite(dot):
        return 0.0
    return max(-1.0, min(1.0, dot))


def rrf_fuse(
    fts_ranks: dict[str, int],
    vec_ranks: dict[str, int],
    *,
    k: int = 60,
) -> dict[str, float]:
    """Reciprocal Rank Fusion preventing BM25 power-law outliers from drowning semantic hits."""
    scores: dict[str, float] = {}
    for note_id, rank in fts_ranks.items():
        if rank >= 1:
            scores[note_id] = scores.get(note_id, 0.0) + 1.0 / (k + rank)
    for note_id, rank in vec_ranks.items():
        if rank >= 1:
            scores[note_id] = scores.get(note_id, 0.0) + 1.0 / (k + rank)
    return scores


def _post_embeddings(
    inputs: list[str],
    cfg: EmbedConfig,
    *,
    timeout_s: float,
) -> list[list[float] | None]:
    payload = json.dumps({"model": cfg.model, "input": inputs}).encode("utf-8")
    req = urllib.request.Request(
        cfg.base_url,
        data=payload,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=timeout_s) as resp:
            status = getattr(resp, "status", 200)
            if status != 200:
                return [None] * len(inputs)
            raw_body = resp.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return [None] * len(inputs)

    try:
        parsed = json.loads(raw_body)
    except json.JSONDecodeError:
        return [None] * len(inputs)

    data = parsed.get("data") if isinstance(parsed, dict) else None
    if not isinstance(data, list) or not data:
        return [None] * len(inputs)

    results: list[list[float] | None] = [None] * len(inputs)
    expected_dim: int | None = None
    for pos, item in enumerate(data):
        if not isinstance(item, dict):
            continue
        idx = item.get("index", pos)
        if not isinstance(idx, int) or idx < 0 or idx >= len(inputs):
            continue
        vec = validate_vector(item.get("embedding"), expected_dim=expected_dim)
        if vec is not None:
            if expected_dim is None:
                expected_dim = len(vec)
            results[idx] = vec
    return results


def embed_texts(
    texts: list[str],
    cfg: EmbedConfig,
    *,
    prefix: str = DOC_PREFIX,
    timeout_s: float | None = None,
) -> list[list[float] | None]:
    """Embed a list of texts with Nomic asymmetric prefixes; fails open cleanly."""
    if not cfg.enabled or not texts:
        return [None] * len(texts)
    effective_timeout = cfg.batch_timeout_s if timeout_s is None else timeout_s
    prefixed = [f"{prefix}{str(t or '').strip()[: cfg.max_chars]}" for t in texts]
    out: list[list[float] | None] = [None] * len(prefixed)
    for start in range(0, len(prefixed), cfg.batch_size):
        batch = prefixed[start : start + cfg.batch_size]
        batch_vecs = _post_embeddings(batch, cfg, timeout_s=effective_timeout)
        if all(v is None for v in batch_vecs):
            break
        out[start : start + len(batch)] = batch_vecs
    return out


def embed_single(
    text: str,
    cfg: EmbedConfig,
    *,
    prefix: str = QUERY_PREFIX,
    timeout_s: float | None = None,
) -> list[float] | None:
    """Fail-fast single-text embedding probe used before any bulk index sync."""
    if not cfg.enabled or not str(text or "").strip():
        return None
    probe_timeout = cfg.probe_timeout_s if timeout_s is None else timeout_s
    res = embed_texts([text], cfg, prefix=prefix, timeout_s=probe_timeout)
    return res[0] if res else None


def check_embed_health(cfg: EmbedConfig) -> dict[str, Any]:
    """Return quick health telemetry for Nomic vs FTS5 fallback status display."""
    if not cfg.enabled:
        return {
            "enabled": False,
            "available": False,
            "mode": "fts5",
            "dim": 0,
            "model": cfg.model,
            "base_url": cfg.base_url,
        }
    vec = embed_single("homunculus health probe", cfg, prefix=QUERY_PREFIX, timeout_s=cfg.probe_timeout_s)
    return {
        "enabled": True,
        "available": vec is not None,
        "mode": "nomic" if vec is not None else "fts5_fallback",
        "dim": len(vec) if vec is not None else 0,
        "model": cfg.model,
        "base_url": cfg.base_url,
    }
