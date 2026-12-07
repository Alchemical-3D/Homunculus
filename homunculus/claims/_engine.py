#!/usr/bin/env python3
"""
verify_claims.py — Domain-Agnostic Deterministic Claim & [TBD] Verifier
=======================================================================
Decouples neural text/doc generation from symbolic literal verification across
any engineering specialty (mechanical/CAD, electronics/firmware, structured
cabling/BOMs, software, and GitHub/Discord technical writing).

Checks --target against --sources (zero external dependencies):
  1. Dimensioned quantities, percentages, Shore hardnesses, numeric ranges,
     and spelled-out number+unit phrases ("two-meter", "50 to 70 grams").
  2. Engineering designators (metric/imperial fasteners M3x8mm <-> M3x8,
     cabling/fiber Cat6A/OS2/OM4, adhesives Loctite 243, part keys TPN*/BF*).
  3. Backticked file/asset/code/coordinate literals (`*.stl`, `*.xlsx`,
     `*.cfg`, `D33:I34`, `PF7`, `SET_PNEUMA_MODE`).
  4. Explicit `[TBD: ...]` / `[UNVERIFIED ...]` abstention markers (inventoried
     cleanly as Open Offenders rather than hidden) and `[CALC: ...]` AST math.
  5. Source Provenance & Anti-Circularity checks (blocks `--target` == `--sources`
     and flags dirty Git working-tree edits, unreceipted AI prose, or `[TBD]`s
     inside `--sources` so the agent & user choose to Skip vs. Work in Parallel).
  6. Cryptographic SHA-256 Proof-of-Verification Receipt (`VRF-<12hex>`).

Exit codes:
  0 — PASS (0 unbacked claims; open [TBD] markers allowed unless --fail-on-tbd)
  1 — FAIL (1 or more unbacked claims detected, circular source, or missing file)
  2 — TBD_BLOCK (--fail-on-tbd set and >=1 open [TBD] marker remains)
  3 — PROVENANCE_BLOCK (--strict-provenance set and >=1 suspect --sources file)

=== DEVELOPER & AI NAVIGATION MAP ===
  Owning Module : `claim-verification` (`skills/claim-verification/SKILL.md`)
  Callers       : `teach_brief.py` (`--verify`/`--promote`), `sandbox_runner.py` (A/B scoring), `pre-commit-gate` (Stage Z1), `test_claim_verification.py`, `test_teach_me.py`
  Callees       : `homunculus_paths.py` (`ensure_directory_fresh` pre-audit guard)
  Contract      : `scripts/script_contracts.json` [`verify_claims.py`]
  CLI Flags     : --target, --draft, --sources, --dump-whitelist, --fail-on-tbd, --strict-provenance, --require-anchors, --require-git-clean-sources, --memory-root, --project-dir, --entity, --transcript, --skip-freshness-check, --no-cache, --json
  Symbol Index  (jump directly via read_file StartLine/EndLine):
    - def _installed_homunculus_script_basenames (#L119-L132) | def normalize_counted_noun (#L454-L472)
    - def canonicalize_unit (#L475-L505)             | def parse_num (#L508-L509)
    - def strip_non_claim_regions (#L512-L580)       | def normalize_fastener (#L583-L587)
    - def normalize_designator (#L590-L591)          | def normalize_source_relpath (#L632-L644)
    - def _blank_preserving_newlines (#L661-L662)    | def quarantine_unverified_source_zones (#L665-L698)
    - class GitWorktreeCache (#L701-L779)            | def inspect_source_provenance (#L782-L887)
    - def _is_sibling_derivative_of_target (#L894-L907) | def _has_non_authoritative_frontmatter_fields (#L910-L926)
    - def _is_non_authoritative_md_source (#L929-L941) | def _is_lessons_learned_source (#L944-L973)
    - def _is_memory_projects_dir (#L981-L991)       | def _is_allowed_provenance_fs_candidate (#L994-L1022)
    - def collect_source_files (#L1025-L1133)        | def map_qualifier_group (#L1136-L1141)
    - class SourceFileInfo (#L1144-L1366)            | def _canonicalize_entity_token (#L1408-L1418)
    - def detect_entities_in_text (#L1421-L1443)     | def _normalize_file_ref (#L1446-L1452)
    - def _register_source_file_info (#L1455-L1469)  | class SourceIndex (#L1472-L2134)
    - def _self_script_sha256 (#L2140-L2148)         | def _collect_git_root_fingerprint (#L2151-L2185)
    - def _compute_source_index_cache_inputs (#L2188-L2292) | def _serialize_source_index (#L2295-L2337)
    - def _deserialize_source_index (#L2340-L2398)   | def _source_index_cache_dir (#L2401-L2404)
    - def load_or_build_source_index (#L2407-L2466)  | def _dim_name_to_vec (#L2505-L2510)
    - def _format_dim_vec (#L2513-L2525)             | def _safe_eval_arith_with_dim (#L2528-L2577)
    - def verify_calc_marker (#L2580-L2670)          | def _candidate_agy_brain_roots (#L2676-L2689)
    - def resolve_subagent_transcript_path (#L2692-L2728) | def attest_subagent_transcript (#L2731-L2954)
    - def audit_target (#L2977-L4060)                | def format_whitelist_summary (#L4063-L4082)
    - def verify_target_inprocess (#L4085-L4121)     | def verify_multiple_targets_inprocess (#L4124-L4153)
    - def _report_exit_code (#L4156-L4169)           | def _print_human_report (#L4172-L4260)
    - def main (#L4263-L4563)
=== END NAVIGATION MAP ===
"""

import argparse
import ast
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
from typing import Dict, List, Optional, Set, Tuple, Union

_RAW_FILE = globals().get("__file__", "")
if not _RAW_FILE or any(a in ("-c", "-") for a in getattr(sys, "orig_argv", [])[1:4]):
    raise SystemExit(
        "[ANTI-SNOOP GATE — BLOCKED] Executing or importing verify_claims.py via `python3 -c`, stdin, or exec() "
        "is prohibited. Run `verify_claims.py` directly via CLI."
    )
_raw_s = _RAW_FILE.replace("\\", "/")
if not _raw_s.startswith("/") and not (len(_raw_s) > 2 and _raw_s[1:3] == ":/"):
    try:
        _raw_s = os.getcwd().replace("\\", "/").rstrip("/") + "/" + _raw_s
    except OSError:
        pass
_boot_prefix = "/" if _raw_s.startswith("/") else ""
_boot_parts: List[str] = []
for _seg in _raw_s.split("/"):
    if _seg in ("", "."):
        continue
    if _seg == "..":
        if _boot_parts:
            _boot_parts.pop()
        continue
    _boot_parts.append(_seg)
    for _ in range(16):
        try:
            _lnk = os.readlink(_boot_prefix + "/".join(_boot_parts)).replace("\\", "/")
        except OSError:
            break
        if _lnk.startswith("//?/"):
            _lnk = _lnk[4:]
        _lnk_is_abs = _lnk.startswith("/") or (len(_lnk) > 2 and _lnk[1:3] == ":/")
        _raw_t = _lnk if _lnk_is_abs else (_boot_prefix + "/".join(_boot_parts[:-1]) + "/" + _lnk)
        _boot_prefix = "/" if _raw_t.startswith("/") else ""
        _boot_parts = []
        for _ts in _raw_t.split("/"):
            if _ts == "..":
                if _boot_parts:
                    _boot_parts.pop()
            elif _ts not in ("", "."):
                _boot_parts.append(_ts)
_SCRIPT_DIR = _boot_prefix + "/".join(_boot_parts[:-1])
_HOM_ROOT = _boot_prefix + "/".join(_boot_parts[:-3])
for _up in range(1, min(len(_boot_parts), 6)):
    _cand_root = _boot_prefix + "/".join(_boot_parts[:-_up])
    if os.path.isfile(os.path.join(_cand_root, "homunculus", "__init__.py")):
        _HOM_ROOT = _cand_root
        break
for _p in (_SCRIPT_DIR, _HOM_ROOT + "/scripts"):
    if _p and _p not in sys.path:
        sys.path.insert(0, _p)
from homunculus import _compat_paths as homunculus_paths  # noqa: E402

_norm_slash_path = homunculus_paths.norm_slash_path
homunculus_paths.enforce_anti_snoop_gate("verify_claims.py", _RAW_FILE, __name__, _HOM_ROOT)

_HOMUNCULUS_SCRIPT_BASENAMES_CACHE: Optional[frozenset[str]] = None


def _installed_homunculus_script_basenames() -> frozenset[str]:
    """Return lowercase basenames of currently installed Homunculus .py scripts (bare tool name check only)."""
    global _HOMUNCULUS_SCRIPT_BASENAMES_CACHE
    if _HOMUNCULUS_SCRIPT_BASENAMES_CACHE is None:
        found: set[str] = set()
        for sub in ("scripts", "skills", "addons"):
            sub_dir = os.path.join(_HOM_ROOT, sub)
            if os.path.isdir(sub_dir):
                for _r, _dirs, files in os.walk(sub_dir):
                    for fn in files:
                        if fn.endswith(".py") and not fn.startswith("_"):
                            found.add(fn.lower())
        _HOMUNCULUS_SCRIPT_BASENAMES_CACHE = frozenset(found)
    return _HOMUNCULUS_SCRIPT_BASENAMES_CACHE

TEXT_EXTENSIONS = {
    ".md", ".txt", ".cfg", ".conf", ".ini", ".toml", ".yaml", ".yml",
    ".json", ".csv", ".tsv", ".py", ".sh", ".js", ".ts", ".c", ".h",
    ".cpp", ".hpp", ".xml", ".html", ".svg",
}

BULK_EXCLUDE_DIRS = {
    "corpus_inbox",
    "study_briefs",
    "addon_staging",
    "node_modules",
    "venv",
    ".venv",
    "dist",
    "build",
    "archive",
    ".trash",
}

WORD_NUMBERS: Dict[str, float] = {
    "zero": 0.0, "one": 1.0, "two": 2.0, "three": 3.0, "four": 4.0,
    "five": 5.0, "six": 6.0, "seven": 7.0, "eight": 8.0, "nine": 9.0,
    "ten": 10.0, "eleven": 11.0, "twelve": 12.0, "thirteen": 13.0,
    "fourteen": 14.0, "fifteen": 15.0, "sixteen": 16.0, "seventeen": 17.0,
    "eighteen": 18.0, "nineteen": 19.0, "twenty": 20.0, "thirty": 30.0,
    "forty": 40.0, "fifty": 50.0, "sixty": 60.0, "seventy": 70.0,
    "eighty": 80.0, "ninety": 90.0, "hundred": 100.0,
}

UNIT_ALIASES: Dict[str, str] = {
    # Length / Area / Volume / Flow
    "nm_len": "nm_len", "um": "um", "µm": "um", "micrometer": "um", "micrometers": "um", "micron": "um", "microns": "um",
    "mm": "mm", "millimeter": "mm", "millimeters": "mm", "millimetre": "mm", "millimetres": "mm",
    "cm": "cm", "centimeter": "cm", "centimeters": "cm",
    "m": "m", "meter": "m", "meters": "m", "metre": "m", "metres": "m",
    "km": "km", "kilometer": "km", "kilometers": "km",
    "mil": "mil", "mils": "mil",
    "in": "in", "inch": "in", "inches": "in",
    "ft": "ft", "foot": "ft", "feet": "ft",
    "yd": "yd", "yard": "yd", "yards": "yd",
    "mm2": "mm2", "mm²": "mm2", "cm2": "cm2", "cm²": "cm2", "m2": "m2", "m²": "m2", "in2": "in2", "in²": "in2",
    "cm3": "cm3", "cm³": "cm3", "mm3": "mm3", "mm³": "mm3",
    "l": "l", "liter": "l", "liters": "l", "ml": "ml", "milliliter": "ml", "milliliters": "ml",
    "l/min": "l/min", "lpm": "l/min", "cfm": "cfm", "scfm": "scfm",
    # Mass / Force / Torque / Pressure
    "mg": "mg", "milligram": "mg", "milligrams": "mg",
    "g": "g", "gram": "g", "grams": "g",
    "kg": "kg", "kilogram": "kg", "kilograms": "kg",
    "oz": "oz", "ounce": "oz", "ounces": "oz",
    "lb": "lb", "lbs": "lb", "pound": "lb", "pounds": "lb",
    "n": "n", "kn": "kn",
    "nm": "nm", "n·m": "nm", "n-m": "nm",
    "in-lb": "in-lb", "in-lbs": "in-lb", "ft-lb": "ft-lb", "ft-lbs": "ft-lb",
    "pa": "pa", "kpa": "kpa", "mpa": "mpa", "gpa": "gpa",
    "bar": "bar", "mbar": "mbar", "psi": "psi",
    # Thermal / Angle
    "°c": "degc", "degc": "degc", "celsius": "degc",
    "°f": "degf", "degf": "degf", "fahrenheit": "degf",
    "k": "k", "kelvin": "k", "kelvins": "k", "degk": "k",
    "k/bar": "k/bar", "°c/bar": "degc/bar", "degc/bar": "degc/bar",
    "°": "deg", "deg": "deg", "degree": "deg", "degrees": "deg",
    # Electrical / Electronic / RF
    "v": "v", "volt": "v", "volts": "v", "vdc": "v", "vac": "v",
    "mv": "mv", "millivolt": "mv", "millivolts": "mv", "kv": "kv",
    "a": "a", "amp": "a", "amps": "a", "ampere": "a", "amperes": "a",
    "ma": "ma", "milliamp": "ma", "milliamps": "ma", "ua": "ua", "µa": "ua",
    "w": "w", "watt": "w", "watts": "w", "mw": "mw", "kw": "kw", "va": "va",
    "wh": "wh", "mah": "mah", "ah": "ah",
    "Ω": "ohm", "ω": "ohm", "ohm": "ohm", "ohms": "ohm",
    "mΩ": "mohm", "mohm": "mohm", "kΩ": "kohm", "kohm": "kohm", "kohms": "kohm", "MΩ": "megohm", "megohm": "megohm",
    "pf": "pf", "nf": "nf", "uf": "uf", "µf": "uf",
    "uh": "uh", "µh": "uh", "mh": "mh",
    "hz": "hz", "khz": "khz", "mhz": "mhz", "ghz": "ghz",
    "db": "db", "dbm": "dbm", "dbi": "dbi",
    "awg": "awg",
    # Percentage / Time / Speed / Data / Procurement UOM
    "%": "%", "percent": "%",
    "s": "s", "sec": "s", "secs": "s", "second": "s", "seconds": "s",
    "ms": "ms", "millisecond": "ms", "milliseconds": "ms",
    "us": "us", "µs": "us", "ns": "ns",
    "min": "min", "mins": "min", "minute": "min", "minutes": "min",
    "hr": "hr", "hrs": "hr", "hour": "hr", "hours": "hr",
    "d": "d", "day": "d", "days": "d",
    "mm/s": "mm/s", "m/s": "m/s",
    "rpm": "rpm",
    "bps": "bps", "kbps": "kbps", "mbps": "mbps", "gbps": "gbps",
    "kb": "kb", "mb": "mb", "gb": "gb",
    "ea": "ea", "kt": "kt", "bx": "bx", "rl": "rl", "pk": "pk",
    "px": "px", "pixel": "px", "pixels": "px",
    "word": "words", "words": "words", "prose word": "words", "prose words": "words",
}

UNIT_DIMENSIONS: Dict[str, str] = {
    # Length
    "mm": "length", "cm": "length", "m": "length", "km": "length",
    "in": "length", "ft": "length", "yd": "length", "mil": "length",
    "um": "length", "nm_len": "length", "px": "length",
    # Area
    "mm2": "area", "cm2": "area", "m2": "area", "in2": "area",
    # Volume
    "cm3": "volume", "mm3": "volume", "l": "volume", "ml": "volume",
    # Flow
    "l/min": "flow", "cfm": "flow", "scfm": "flow",
    # Mass
    "mg": "mass", "g": "mass", "kg": "mass", "oz": "mass", "lb": "mass",
    # Force
    "n": "force", "kn": "force",
    # Torque
    "nm": "torque", "in-lb": "torque", "ft-lb": "torque",
    # Pressure
    "pa": "pressure", "kpa": "pressure", "mpa": "pressure", "gpa": "pressure",
    "bar": "pressure", "mbar": "pressure", "psi": "pressure",
    # Thermal / Angle
    "degc": "temperature", "degf": "temperature", "k": "temperature", "deg": "angle",
    "k/bar": "joule_thomson", "degc/bar": "joule_thomson",
    # Electrical
    "v": "voltage", "mv": "voltage", "kv": "voltage",
    "a": "current", "ma": "current", "ua": "current",
    "w": "power", "mw": "power", "kw": "power", "va": "power",
    "wh": "energy", "mah": "charge", "ah": "charge",
    "ohm": "resistance", "mohm": "resistance", "kohm": "resistance", "megohm": "resistance",
    "pf": "capacitance", "nf": "capacitance", "uf": "capacitance",
    "uh": "inductance", "mh": "inductance",
    "hz": "frequency", "khz": "frequency", "mhz": "frequency", "ghz": "frequency",
    "awg": "gauge",
    # Time / Speed / Ratio
    "s": "time", "ms": "time", "us": "time", "ns": "time",
    "min": "time", "hr": "time", "d": "time",
    "mm/s": "speed", "m/s": "speed", "rpm": "speed",
    "bps": "data_rate", "kbps": "data_rate", "mbps": "data_rate", "gbps": "data_rate",
    "kb": "data", "mb": "data", "gb": "data",
    "%": "ratio", "words": "count", "ea": "count", "kt": "count", "bx": "count", "rl": "count", "pk": "count",
}

# Units ordered longest-first for regex alternation
SORTED_UNIT_PATTERNS = sorted(UNIT_ALIASES.keys(), key=len, reverse=True)
UNIT_REGEX_STR = "|".join(re.escape(u) for u in SORTED_UNIT_PATTERNS)

# Note: single-letter units like 'a', 'm', 'v', 'w', 'g', 'l', 'n' require careful boundary rules:
# If separated by whitespace (e.g. "2 a"), 'a' or 'in' could be an English word ("2 in the Rear Cover", "1 a day")!
# Therefore:
# - Attached without space ("20AWG", "2m", "60g", "12V", "100%", "0.20mm", "250°C") -> allow all units.
# - Separated by space ("70 kPa", "5,040 FT", "60 grams", "1.2 Nm", "10 L/min") -> disallow ambiguous English words ("a", "in") unless uppercase ("5 A") or full unit word ("inches", "amps")!
AMBIGUOUS_LOWER_SPACED_UNITS = {"a", "in", "l", "n", "v", "w", "d"}
CASE_SENSITIVE_SPACED_OK = {"A", "V", "W", "N", "L", "S", "D"}

NUM_PAT = r"(?<!\w)[+-]?\d{1,3}(?:,\d{3})*(?:\.\d+)?|[+-]?\d+(?:\.\d+)?"

RANGE_NUM_UNIT_RE = re.compile(
    rf"(?<![A-Za-z0-9_.])([+-]?\d+(?:,\d{{3}})*(?:\.\d+)?)\s*(?:({UNIT_REGEX_STR})\s*)?(?:to|-|–|—)\s*([+-]?\d+(?:,\d{{3}})*(?:\.\d+)?)\s*({UNIT_REGEX_STR})(?![A-Za-z0-9_])",
    re.IGNORECASE,
)

SINGLE_NUM_UNIT_RE = re.compile(
    rf"(?<![A-Za-z0-9_.])([+-]?\d+(?:,\d{{3}})*(?:\.\d+)?)(\s*)({UNIT_REGEX_STR})(?![A-Za-z0-9_/])",
    re.IGNORECASE,
)

WORD_NUM_RE_STR = "|".join(sorted(WORD_NUMBERS.keys(), key=len, reverse=True))
SPELLED_NUM_UNIT_RE = re.compile(
    rf"\b({WORD_NUM_RE_STR})(?:[\s-]+)({UNIT_REGEX_STR})(?![A-Za-z0-9_])",
    re.IGNORECASE,
)

# Shore durometer e.g. 95A, 85A, 98A, 60D (2 digits + A/D, excluding 20A/10A current unless Shore context, wait: 95A/85A/98A/70A/60D)
SHORE_RE = re.compile(r"\b(?:Shore\s*)?(75|80|85|90|95|98)[AD]\b|\bShore\s*\d{2}[AD]\b", re.IGNORECASE)

# Metric fasteners: M3x5x4mm, M3 x 65mm, M3x8mm, M5x12, M5x7x0.3mm
METRIC_FASTENER_RE = re.compile(
    r"\b(M\d+(?:\.\d+)?(?:\s*[x×]\s*\d+(?:\.\d+)?)+(?:\s*mm)?)\b", re.IGNORECASE
)

# Standard technical designators (cabling, jackets, polymers/alloys, IC packages, adhesives, connectors, MCU pins, part prefixes, 4-digit COTS fan/extrusion sizes)
DESIGNATOR_RE = re.compile(
    r"\b(Cat(?:5e|6A?|7|8)|OS[12]|OM[1-5]|CMP|CMR|LSZH|OFNP|OFNR|RJ45|SFP\+|QSFP28|"
    r"PTFE|FEP|PEEK|PEI|Ultem|6061(?:-T6)?|7075(?:-T6)?|"
    r"TO-\d+[A-Z]*|SOT-\d+[A-Z0-9-]*|SOIC-\d+|QFN-\d+|DFN-\d+|D2?PAK|PowerPAK|"
    r"Loctite\s+\d+[A-Z]*|TPN\d+|BF\d+|(?:MB\s+)?P/N\s+[A-Za-z0-9-]+|"
    r"GPIO\d+|P[A-K]\d{1,2}|PC4-M\d+|NEMA\s*\d+|1/8[- ]NPT|"
    r"(?:2510|3010|4010|4020|5015|5020|12032|1515|2020|2040|3030|4040)(?=\s*(?:mm\s+)?(?:fan|blower|axial|extrusion|profile|frame)s?\b))\b",
    re.IGNORECASE,
)

# Indefinite/unmeasured metric fastener callout inside a numbered assembly step (e.g. "using M3 screws" dodging missing length)
UNDERSPECIFIED_STEP_FASTENER_RE = re.compile(
    r"\b(?:using|with|install|insert|seat|thread|fasten|secure\s+with)\s+(?:\(\d+\)\s+|\d+x?\s+)?(M\d+\s+(?:screws?|bolts?|shcs|bhcs|fhcs))\b",
    re.IGNORECASE,
)

# Domain-agnostic qualifier nouns that bind a number+unit to a specific physical meaning on the same source line/row
QUALIFIER_GROUPS: List[Tuple[str, Tuple[str, ...]]] = [
    ("id", ("id", "internal diameter", "inner diameter", "inside diameter", "bore")),
    ("od", ("od", "outer diameter", "outside diameter", "external diameter")),
    ("infill", ("infill",)),
    ("pullup", ("pull-up", "pullup")),
    ("pulldown", ("pull-down", "pulldown")),
    ("gate", ("gate resistor", "vgs")),
    ("magnet", ("magnet", "magnets")),
    ("bearing", ("bearing", "bearings")),
    ("heatset", ("heat-set", "heat-sets", "heatset", "heatsets")),
    ("bowden", ("bowden",)),
    ("rod", ("rod", "rods", "shaft", "shafts")),
    ("nozzle", ("nozzle", "nozzles", "orifice", "orifices")),
    ("belt", ("belt", "belts")),
    ("pulley", ("pulley", "pulleys", "idler", "idlers")),
    ("standoff", ("standoff", "standoffs", "spacer", "spacers")),
    ("spring", ("spring", "springs")),
    ("dowel", ("dowel", "dowels")),
    ("bushing", ("bushing", "bushings")),
    ("oring", ("o-ring", "o-rings", "oring", "orings", "gasket", "gaskets")),
    ("thermistor", ("thermistor", "thermistors")),
    ("heater", ("heater", "heaters", "cartridge", "cartridges")),
    ("fan", ("fan", "fans", "blower", "blowers")),
    ("fuse", ("fuse", "fuses", "breaker", "breakers")),
    ("resistor", ("resistor", "resistors")),
    ("capacitor", ("capacitor", "capacitors")),
    ("inductor", ("inductor", "inductors", "choke", "chokes")),
    ("conduit", ("conduit", "conduits", "raceway", "raceways")),
]
COMPILED_QUALIFIER_GROUPS: List[Tuple[str, re.Pattern]] = [
    (grp, re.compile(rf"\b(?:{'|'.join(re.escape(s) for s in syns)})\b"))
    for grp, syns in QUALIFIER_GROUPS
]

_ALL_QUALIFIER_SYNONYMS_PATTERN = "|".join(
    re.escape(syn).replace(r"\ ", r"\s+")
    for _, syns in QUALIFIER_GROUPS
    for syn in sorted(syns, key=len, reverse=True)
)

QUALIFIED_NUM_UNIT_RE = re.compile(
    rf"(?<![A-Za-z0-9_.])([+-]?\d+(?:,\d{{3}})*(?:\.\d+)?)(\s*)({UNIT_REGEX_STR})\s+"
    rf"({_ALL_QUALIFIER_SYNONYMS_PATTERN})\b",
    re.IGNORECASE,
)

DIGIT_RE = re.compile(r"\d")
QUALIFIER_QUICK_RE = re.compile(
    rf"\b(?:diameter|gate|{_ALL_QUALIFIER_SYNONYMS_PATTERN})\b",
    re.IGNORECASE,
)
DATE_SHA_MASK_RE = re.compile(
    r"\b\d{4}[-/]\d{2}[-/]\d{2}\b"
    r"|\b(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b"
    r"|\b(?:commit|sha|rev|revision|head)\s*[:=#]?\s*`?[0-9a-f]{7,40}`?\b"
    r"|\b(?:date|verified|last_verified):\s*\d{4}\b",
    re.IGNORECASE,
)
SPELLED_QUICK_RE = re.compile(
    r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred)\b"
)

REVERSE_QUALIFIED_RE = re.compile(
    rf"\b({_ALL_QUALIFIER_SYNONYMS_PATTERN})\b(?!(?:[^.\n;|,()Øø⌀]{{0,25}}?\b(?:across|during|after|before|while|when|where|through|without|between|beyond|into|onto|toward|towards|vs|versus)\b))[^.\n;|,()Øø⌀]{{0,25}}?"
    rf"(?<![A-Za-z0-9_.Øø⌀])([+-]?\d+(?:,\d{{3}})*(?:\.\d+)?)(\s*)({UNIT_REGEX_STR})(?![A-Za-z0-9_/])",
    re.IGNORECASE,
)

# Backticked identifiers (1..120 chars so 1-char tokens like `0` or `;` never misalign backtick pairing)
BACKTICK_RE = re.compile(r"`([^`\n]{1,120})`")

# Explicit [TBD...] / [UNVERIFIED...] / [CATALOG ADDITION REQUIRED...] markers
TBD_MARKER_RE = re.compile(
    r"\[(?:TBD|TODO|UNVERIFIED|CATALOG ADDITION REQUIRED)[^\]]*\]",
    re.IGNORECASE,
)
BACKTICKED_OR_RAW_TBD_RE = re.compile(
    r"`\[(?:TBD|TODO|UNVERIFIED|CATALOG ADDITION REQUIRED)[^\]]*\]`|\[(?:TBD|TODO|UNVERIFIED|CATALOG ADDITION REQUIRED)[^\]]*\]",
    re.IGNORECASE,
)
INERT_META_TBD_RE = re.compile(
    r"^\[(?:TBD|TODO|UNVERIFIED|CATALOG ADDITION REQUIRED)"
    r"(?::\s*(?:CONFLICT(?:\s*[—-]\s*(?:\.\.\.|…|<[^>]+>(?:\s+vs\s+<[^>]+>)?|(?:\b(?:source_A|source_B|val|variable|var)\b|<[^>]+>)(?:\s+vs\s+(?:\b(?:source_A|source_B|val|variable|var)\b|<[^>]+>))?))?"
    r"|(?:\.\.\.|…|<[^>]+>|\bvar\b)))?\]$",
    re.IGNORECASE,
)

# Explicit deterministic arithmetic marker: [CALC: 120W / 24V = 5.0A]
CALC_MARKER_RE = re.compile(r"\[CALC:\s*([^\]]+?)\s*\]", re.IGNORECASE)

# Unbackticked inventory/architecture/hardware count phrases & hyphenated count modifiers
COUNT_PREFIX_EXCLUDE_RE = re.compile(
    r"\b(?:layer|step|phase|stage|tier|mode|option|outcome|part|section|sec|row|col|column|"
    r"sheet|workbook|run|gate|rule|pillar|pass|check|block|fault|cmd|item|line|rev|version)\s+#?\s*$",
    re.IGNORECASE,
)
COUNT_MODIFIER_STOPWORDS = {
    "in", "on", "of", "to", "for", "with", "from", "by", "at", "as", "and", "or", "vs", "via",
    "is", "are", "was", "were", "be", "has", "have", "had", "loads", "checks", "runs",
    "verifies", "uses", "stores", "returns", "emits", "tracks", "blocks", "passes", "fails",
}
HYPHENATED_COUNT_RE = re.compile(
    r"(?<![A-Za-z0-9_.#])(\d{1,3}(?:,\d{3})+|\d+)-\s*"
    r"(post|gate|block|layer|tier|token|char|line|step|file|sheet|col|column|row|pin|bore|part|state|domain|stage|phase|channel|way|point)s?\b",
    re.IGNORECASE,
)
COUNTED_NOUN_RE = re.compile(
    r"(?<![A-Za-z0-9_.#])(\d{1,3}(?:,\d{3})+|\d+)[x×]?\s+"
    r"((?:[A-Za-z][A-Za-z0-9/-]*\s+){0,3})"
    r"(skills?|rules?|oracles?|scripts?|subagents?|workers?|blueprints?|palettes?|archetypes?|umbrellas?|"
    r"dossiers?|manifests?|gates?|layers?|workbooks?|worksheets?|sheets?|columns?|rows?|categories|"
    r"workflows?|standards?|files?|repos?|repositories|parts?|fasteners?|screws?|bolts?|nuts?|"
    r"inserts?|heat-?sets?|bearings?|magnets?|pins?|ports?|channels?|pumps?|fans?|blowers?|motors?|"
    r"extruders?|nozzles?|belts?|pulleys?|idlers?|cables?|strands?|fibers?|runs?|jacks?|panels?|"
    r"racks?|drops?|posts?|step|stl|"
    r"washers?|spacers?|standoffs?|springs?|o-rings?|ferrules?|shims?|terminals?)\b",
    re.IGNORECASE,
)
ALL_COUNTED_NOUN_STEM_RE = re.compile(
    r"\b(post|gate|block|layer|tier|token|char|line|step|file|sheet|col|column|row|pin|bore|"
    r"part|state|domain|stage|phase|channel|way|point|skill|rule|oracle|script|subagent|worker|"
    r"blueprint|palette|archetype|umbrella|dossier|manifest|workbook|worksheet|categories|"
    r"category|workflow|standard|repo|repositories|repository|fastener|screw|bolt|nut|insert|"
    r"heat-?set|bearing|magnet|port|pump|fan|blower|motor|extruder|nozzle|belt|pulley|idler|"
    r"cable|strand|fiber|run|jack|panel|rack|drop|stl|"
    r"washer|spacer|standoff|spring|o-ring|ferrule|shim|terminal)s?\b",
    re.IGNORECASE,
)


def normalize_counted_noun(raw_noun: str) -> str:
    n = raw_noun.lower().strip()
    if n in ("oracle", "oracles", "script", "scripts"):
        return "script_oracle"
    if n in ("repo", "repos", "repository", "repositories"):
        return "repo"
    if n in ("category", "categories"):
        return "category"
    if n in ("col", "cols", "column", "columns"):
        return "column"
    if n in ("sheet", "sheets", "worksheet", "worksheets"):
        return "sheet"
    if n in ("o-ring", "o-rings", "oring", "orings"):
        return "o-ring"
    if n in ("heat-set", "heat-sets", "heatset", "heatsets", "insert", "inserts"):
        return "insert"
    if n not in ("step", "stl", "pass") and n.endswith("s"):
        return n[:-1]
    return n


def canonicalize_unit(raw_u: str, sep: str) -> Optional[str]:
    """Map raw unit token to canonical unit, filtering English stop-word collisions."""
    u_low = re.sub(r"\s+", " ", raw_u.lower().strip())
    if u_low not in UNIT_ALIASES:
        # Handle special case Ω / MΩ / mΩ
        if raw_u in UNIT_ALIASES:
            return UNIT_ALIASES[raw_u]
        return None
    # Distinguish lowercase 'w' (words in stylometrics, e.g. '19.0w' / '19.0 w') vs. uppercase 'W' (Watts)
    if raw_u == "w":
        return "words"
    # Block attached uppercase 'D' (e.g., '2D', '3D', 'Alchemical-3D') from matching 'd' (days);
    # Shore D durometer ('60D', '75D') is matched separately by SHORE_RE.
    if not sep and raw_u.strip() == "D":
        return None
    # Guard Kelvin ("K") against "8k"/"10k"/"4K" token/resistor shorthand: require spaced uppercase "K" or full "kelvin"/"degk"
    if raw_u.strip() == "k" or (not sep and raw_u.strip() == "K"):
        return None
    if sep:
        # Spaced number + unit: block "2 in", "1 a", "3 m" lowercase prose collisions
        if u_low in AMBIGUOUS_LOWER_SPACED_UNITS and raw_u not in CASE_SENSITIVE_SPACED_OK:
            return None
    # Distinguish MΩ vs mΩ
    if raw_u == "MΩ":
        return "megohm"
    if raw_u == "mΩ":
        return "mohm"
    # Distinguish "Nm" / "N·m" (torque) vs "nm" (nanometers)
    if raw_u == "nm":
        return "nm_len"
    return UNIT_ALIASES[u_low]


def parse_num(raw_n: str) -> float:
    return float(raw_n.replace(",", ""))


def strip_non_claim_regions(text: str) -> List[Tuple[int, str, List[str]]]:
    """
    Returns list of (line_no, cleaned_line, tbd_hits_on_line).
    Strips YAML frontmatter, Mermaid styling directives, HTML <img> layout tags,
    and external URLs while preserving 1-based line numbers.
    """
    lines = text.replace("\r\n", "\n").split("\n")
    is_standard_doc = bool(
        re.search(
            r"^type:\s*(?:standard|command-reference|architecture-diagram)\b",
            text[:500],
            re.IGNORECASE | re.MULTILINE,
        )
    )
    in_frontmatter = False
    in_mermaid = False
    results: List[Tuple[int, str, List[str]]] = []

    for idx, raw_ln in enumerate(lines):
        line_no = idx + 1
        s = raw_ln.strip()

        if idx == 0 and s == "---":
            in_frontmatter = True
            results.append((line_no, "", []))
            continue
        if in_frontmatter:
            if s == "---":
                in_frontmatter = False
            results.append((line_no, "", []))
            continue

        if s.startswith("```mermaid"):
            in_mermaid = True
            results.append((line_no, "", []))
            continue
        if in_mermaid:
            if s.startswith("```"):
                in_mermaid = False
                results.append((line_no, "", []))
                continue
            if s.startswith("%%{init:") or s.startswith("classDef ") or s.startswith("class ") or s.startswith("style ") or s.startswith("linkStyle "):
                results.append((line_no, "", []))
                continue

        # Exempt 1-sentence inert maturation provenance (`- **Historical Context (Inert Origin):** ...`)
        if re.match(r"^[-*]\s*\*\*Historical Context \(Inert Origin\):\*\*", s, re.IGNORECASE):
            results.append((line_no, "", []))
            continue

        # Extract [TBD...] markers first before masking them (and consume optional surrounding backticks
        # so `` `[TBD: ...]` `` never leaves orphaned `` ` ` `` backticks that misalign the rest of the line).
        tbds = [
            m.group(0)
            for m in TBD_MARKER_RE.finditer(raw_ln)
            if not (is_standard_doc and INERT_META_TBD_RE.match(m.group(0).strip()))
        ]
        cleaned = BACKTICKED_OR_RAW_TBD_RE.sub(" ", raw_ln)

        # Mask URLs so shield badges / query params (?ref=partner_id) aren't parsed as units (preserve closing backticks)
        cleaned = re.sub(r"https?://[^\s)>\"'`]+", " ", cleaned)
        # Mask HTML <img ...> tags (e.g., width="45%" layout attributes)
        cleaned = re.sub(r"<img\b[^>]*>", " ", cleaned, flags=re.IGNORECASE)
        # Mask Markdown image paths ![alt](path) while keeping alt text out of backtick checks
        cleaned = re.sub(r"!\[[^\]]*\]\([^)]+\)", " ", cleaned)

        results.append((line_no, cleaned, tbds))

    return results


def normalize_fastener(raw_f: str) -> str:
    s = re.sub(r"\s+", "", raw_f.lower().replace("×", "x"))
    if s.endswith("mm"):
        s = s[:-2]
    return s


def normalize_designator(raw_d: str) -> str:
    return re.sub(r"[\s-]+", "-", raw_d.lower().strip())


AI_PROVENANCE_RE = re.compile(
    r"\b(?:ai[- ](?:assisted|authored|generated)|ai\s+(?:editorial\s+|drafting\s+|research\s+|writing\s+)?assist(?:ance|ed)|(?:generated|prepared|written|drafted)\s+(?:by|with)\s+ai|ai\s+(?:transparency|disclosure)|llm[- ]generated)\b",
    re.IGNORECASE,
)
PLACEHOLDER_STUB_RE = re.compile(
    r"\b(?:currently a placeholder|placeholder (?:for|document|file|page)|coming soon|under construction)\b",
    re.IGNORECASE,
)
EXEMPT_PROVENANCE_FRONTMATTER_RE = re.compile(
    r"^(?:type:\s*(?:standard|hardware-manifest|moc-hub|engineering-log|task-landing-pad|task-umbrella|command-reference|architecture-diagram)|project:\s+\S+)\b",
    re.IGNORECASE | re.MULTILINE,
)
QUARANTINE_HEADING_RE = re.compile(
    r"^(#{1,6})\s+.*(?:Open\s+\[TBD\]|\[CONFLICT\]\s+Ledger|Unverified(?:\s+Claims)?|Quarantined(?:\s+Claims)?|Discrepanc(?:y|ies)|Assumptions?|Known\s+Issues?|Blockers?|Deprecated|Archived|Quarantine|Obsolete|Superseded|Legacy)",
    re.IGNORECASE,
)
HEADING_LEVEL_RE = re.compile(r"^(#{1,6})\s+")
VRF_RECEIPT_RE = re.compile(r"\bVRF-[0-9a-f]{12}\b", re.IGNORECASE)
WARNING_CONTEXT_RE = re.compile(
    r"(?:>\s*\[!(?:WARNING|CAUTION|DANGER)\]|\b(?:NEVER|DO\s+NOT(?!\s+(?:pertain|need|require|include|have|apply|affect|exist|appear)\b)|PROHIBITED|DEPRECATED|OBSOLETE|HAZARD)\b)",
    re.IGNORECASE,
)
WARNING_ACK_RE = re.compile(
    r"\b(?:warn\w*|caution\w*|danger\w*|hazard\w*|never|avoid\w*|do\s+not|don't|prohibit\w*|forbid\w*|disallow\w*|deprecat\w*|obsolet\w*|kink\w*|chok\w*|damag\w*|fail\w*|crack\w*|attack\w*|craz\w*|delaminat\w*|contradict\w*|conflict\w*|desynchroniz\w*|mismatch\w*|defect\w*|issue\w*|error\w*|undercount\w*|non-canonical|strip\w*|legacy|critical)\b",
    re.IGNORECASE,
)
AUTO_TREE_ZONE_RE = re.compile(
    r"(<!--\s*BEGIN AUTO-TREE\s*-->)(.*?)(<!--\s*END AUTO-TREE\s*-->)",
    re.DOTALL,
)
AUTO_TREE_ROLLUP_COUNT_RE = re.compile(
    r"\(\+?\d+\s*(?:[A-Za-z0-9_.]+|more)[^)]*\)"
)


_SCRIPT_ENG_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))


def _safe_getcwd() -> str:
    try:
        return os.getcwd()
    except OSError:
        return ""


def normalize_source_relpath(fp: str) -> str:
    cwd_str = _safe_getcwd()
    if os.path.isabs(fp):
        abs_fp = os.path.abspath(fp)
    elif cwd_str:
        abs_fp = os.path.normpath(os.path.join(cwd_str, fp))
    else:
        abs_fp = os.path.normpath(fp)
    for base in (
        _SCRIPT_ENG_ROOT,
        os.path.dirname(_SCRIPT_ENG_ROOT),
        cwd_str,
        os.path.expanduser("~"),
    ):
        if base and abs_fp == base:
            return os.path.basename(abs_fp)
        if base and abs_fp.startswith(base + os.sep):
            return os.path.relpath(abs_fp, base)
    return os.path.basename(abs_fp)


QUARANTINE_HTML_BLOCK_RE = re.compile(
    r"<!--\s*QUARANTINE-ZONE:START\s*-->.*?<!--\s*QUARANTINE-ZONE:END\s*-->",
    re.DOTALL | re.IGNORECASE,
)
SESSION_HANDOFF_BLOCK_RE = re.compile(
    r"<!--\s*SESSION-HANDOFF:START\s*-->.*?<!--\s*SESSION-HANDOFF:END\s*-->",
    re.DOTALL | re.IGNORECASE,
)
FIRST_PRINCIPLES_THEORY_BLOCK_RE = re.compile(
    r"<!--\s*FIRST-PRINCIPLES-THEORY:START\s*-->.*?<!--\s*FIRST-PRINCIPLES-THEORY:END\s*-->",
    re.DOTALL | re.IGNORECASE,
)


def _blank_preserving_newlines(match: re.Match) -> str:
    return "".join("\n" if ch == "\n" else " " for ch in match.group(0))


def quarantine_unverified_source_zones(text: str) -> str:
    text = QUARANTINE_HTML_BLOCK_RE.sub(_blank_preserving_newlines, text)
    text = SESSION_HANDOFF_BLOCK_RE.sub(_blank_preserving_newlines, text)
    text = FIRST_PRINCIPLES_THEORY_BLOCK_RE.sub(_blank_preserving_newlines, text)
    """
    Strip inline `[TBD: ...]` / `[UNVERIFIED ...]` spans, strip synthetic asset-count
    rollup badges inside `<!-- BEGIN AUTO-TREE -->` blocks (while preserving real file
    and folder names), and quarantine Markdown sections explicitly dedicated to
    Open [TBD] / [CONFLICT] / Unverified ledgers so unverified figures or directory
    file counts never whitelist engineering spec numbers during `--sources` indexing.
    """
    norm_text = text.replace("\r\n", "\n")
    norm_text = AUTO_TREE_ZONE_RE.sub(
        lambda m: m.group(1) + AUTO_TREE_ROLLUP_COUNT_RE.sub(" ", m.group(2)) + m.group(3),
        norm_text,
    )
    kept_lines: List[str] = []
    quarantine_level: Optional[int] = None
    for raw_ln in norm_text.split("\n"):
        hm = HEADING_LEVEL_RE.match(raw_ln.strip())
        if hm:
            lvl = len(hm.group(1))
            if quarantine_level is not None and lvl <= quarantine_level:
                quarantine_level = None
            if QUARANTINE_HEADING_RE.match(raw_ln.strip()):
                quarantine_level = lvl
                continue
        if quarantine_level is not None:
            continue
        if re.match(r"^\s*[-*]\s*\*\*Historical Context \(Inert Origin\):\*\*", raw_ln, re.IGNORECASE):
            kept_lines.append("")
            continue
        kept_lines.append(BACKTICKED_OR_RAW_TBD_RE.sub(" ", raw_ln))
    return "\n".join(kept_lines)


class GitWorktreeCache:
    """Caches git rev-parse and git status --porcelain once per repository root."""
    def __init__(self) -> None:
        self.dir_to_repo: Dict[str, Optional[str]] = {}
        self.repo_statuses: Dict[str, Dict[str, str]] = {}
        self.repo_errors: Dict[str, str] = {}

    def _find_repo_root(self, pdir: str) -> Optional[str]:
        cur = os.path.realpath(pdir)
        traversed: List[str] = []
        repo_root: Optional[str] = None
        while cur and cur != os.path.dirname(cur):
            if cur in self.dir_to_repo:
                repo_root = self.dir_to_repo[cur]
                break
            if os.path.exists(os.path.join(cur, ".git")):
                repo_root = cur
                break
            traversed.append(cur)
            cur = os.path.dirname(cur)

        if repo_root is None and cur not in self.dir_to_repo:
            try:
                proc = subprocess.run(
                    ["git", "-C", pdir, "rev-parse", "--show-toplevel"],
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    check=False,
                    timeout=2.0,
                )
                if proc.returncode == 0 and proc.stdout.strip():
                    repo_root = os.path.realpath(proc.stdout.strip())
            except Exception:
                repo_root = None

        self.dir_to_repo[pdir] = repo_root
        for d in traversed:
            self.dir_to_repo[d] = repo_root
        return repo_root

    def get_status_code(self, abs_fp: str) -> Optional[str]:
        real_fp = os.path.realpath(abs_fp)
        pdir = os.path.dirname(real_fp) or "."
        repo_root = self._find_repo_root(pdir)
        if not repo_root:
            return None

        if repo_root not in self.repo_statuses:
            status_map: Dict[str, str] = {}
            try:
                proc = subprocess.run(
                    ["git", "--no-optional-locks", "-C", repo_root, "status", "--porcelain", "-uall"],
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    check=False,
                    timeout=5.0,
                )
                if proc.returncode == 0:
                    for line in proc.stdout.splitlines():
                        if len(line) >= 4:
                            code = line[:2].strip()
                            rel = line[3:].strip()
                            if rel.startswith('"') and rel.endswith('"'):
                                rel = rel[1:-1]
                            if " -> " in rel:
                                rel = rel.split(" -> ")[1].strip()
                                if rel.startswith('"') and rel.endswith('"'):
                                    rel = rel[1:-1]
                            full_path = os.path.realpath(os.path.join(repo_root, rel))
                            status_map[full_path] = code
                else:
                    self.repo_errors[repo_root] = "GIT_STATUS_ERROR"
            except Exception:
                self.repo_errors[repo_root] = "GIT_STATUS_ERROR"
            self.repo_statuses[repo_root] = status_map

        if repo_root in self.repo_errors:
            return self.repo_errors[repo_root]
        return self.repo_statuses[repo_root].get(real_fp)


def inspect_source_provenance(fp: str, text: str, git_cache: Optional[GitWorktreeCache] = None) -> List[str]:
    """
    Detect suspect or mixed-provenance signals on a candidate `--sources` file:
      - DIRTY_GIT_WORKTREE: uncommitted or untracked changes inside a Git repo
      - AI_AUTHORED_UNRECEIPTED: AI-authored/assisted marker without a valid, verifiable VRF receipt
      - CONTAINS_OPEN_TBD: source file itself contains unresolved [TBD]/[UNVERIFIED]
      - PLACEHOLDER_STUB_SOURCE: source explicitly marks itself as a placeholder stub
    Governing standards (`type: standard`) and deterministic manifests (`type: hardware-manifest`)
    are exempt from AI/TBD prose triggers.
    """
    reasons: List[str] = []
    abs_fp = os.path.abspath(fp)
    parent_dir = os.path.dirname(abs_fp) or "."

    code = git_cache.get_status_code(abs_fp) if git_cache else None
    if code is None and git_cache is None:
        try:
            proc = subprocess.run(
                ["git", "-C", parent_dir, "status", "--porcelain", "--", abs_fp],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=2.0,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                code = proc.stdout.strip().split()[0]
            elif proc.returncode != 0 and os.path.exists(os.path.join(parent_dir, ".git")):
                code = "GIT_STATUS_ERROR"
        except Exception:
            code = "GIT_STATUS_ERROR"
    if code:
        reasons.append(f"DIRTY_GIT_WORKTREE({code})")

    if os.path.splitext(abs_fp)[1].lower() == ".md" and text.lstrip("\ufeff").startswith("---"):
        fm_prov, _, _ = homunculus_paths.parse_frontmatter_full(text[:4096].lstrip("\ufeff"), coerce_bools=True)
        if _has_non_authoritative_frontmatter_fields(fm_prov):
            reasons.append("NON_AUTHORITATIVE_EXTERNAL_SOURCE")

    is_exempt_spec = bool(EXEMPT_PROVENANCE_FRONTMATTER_RE.search(text[:500])) or (
        os.path.basename(abs_fp) == "SKILL.md"
    )
    if not is_exempt_spec:
        if PLACEHOLDER_STUB_RE.search(text):
            reasons.append("PLACEHOLDER_STUB_SOURCE")
        if AI_PROVENANCE_RE.search(text):
            vrf_m = VRF_RECEIPT_RE.search(text)
            if not vrf_m:
                reasons.append("AI_AUTHORED_UNRECEIPTED")
            else:
                m_src_hashes = re.search(r"Source Hashes:\s*([^\n]+)", text)
                if not m_src_hashes:
                    reasons.append("AI_AUTHORED_UNRECEIPTED")
                else:
                    claimed_token = vrf_m.group(0).upper()
                    hash_entries = re.findall(r"([A-Za-z0-9_./-]+)\(([0-9a-f]{10})\)", m_src_hashes.group(1))
                    if not hash_entries:
                        reasons.append("AI_AUTHORED_UNRECEIPTED")
                    else:
                        seed = "|".join(f"{normalize_source_relpath(fn)}:{h}" for fn, h in sorted(hash_entries))
                        computed = "VRF-" + hashlib.sha256(seed.encode("utf-8")).hexdigest()[:12].upper()
                        seed_legacy = "|".join(f"{os.path.basename(fn)}:{h}" for fn, h in sorted(hash_entries))
                        computed_legacy = "VRF-" + hashlib.sha256(seed_legacy.encode("utf-8")).hexdigest()[:12].upper()
                        if claimed_token != computed and claimed_token != computed_legacy:
                            reasons.append("AI_AUTHORED_UNRECEIPTED (forged or mismatched VRF receipt)")
                        else:
                            for fn, h in hash_entries:
                                mem_root = os.environ.get(
                                    "HOMUNCULUS_MEMORY_ROOT",
                                    os.path.join(_SCRIPT_ENG_ROOT, "memory"),
                                )
                                cand_paths = [
                                    os.path.join(parent_dir, fn),
                                    os.path.join(mem_root, fn),
                                    os.path.join(_SCRIPT_ENG_ROOT, fn),
                                    fn if os.path.isabs(fn) else "",
                                ]
                                resolved = next((cp for cp in cand_paths if cp and os.path.isfile(cp)), None)
                                if resolved:
                                    with open(resolved, "rb") as f_res:
                                        actual_h = hashlib.sha256(f_res.read()).hexdigest()[:10]
                                    if actual_h != h:
                                        reasons.append(f"AI_AUTHORED_UNRECEIPTED (hash mismatch for {fn}: claimed {h} != actual {actual_h})")
                                        break
                                elif os.path.isabs(fn) or "/" in fn:
                                    reasons.append(f"AI_AUTHORED_UNRECEIPTED (referenced source file '{fn}' not found)")
                                    break
        if TBD_MARKER_RE.search(text):
            sfi_prov = SourceFileInfo(abs_fp, text, "0000000000")
            fm_r = sfi_prov.frontmatter_range
            q_rs = sfi_prov.quarantined_ranges
            has_active_tbd = False
            for p_idx, p_ln in enumerate(sfi_prov.lines, start=1):
                if fm_r and fm_r[0] <= p_idx <= fm_r[1]:
                    continue
                if any(qs <= p_idx <= qe for qs, qe, _ in q_rs):
                    continue
                for m_ptbd in TBD_MARKER_RE.finditer(p_ln):
                    if not INERT_META_TBD_RE.match(m_ptbd.group(0).strip()):
                        has_active_tbd = True
                        break
                if has_active_tbd:
                    break
            if has_active_tbd:
                reasons.append("CONTAINS_OPEN_TBD")

    return reasons


DERIVATIVE_RENDER_EXTENSIONS = {".svg", ".html"}
CODE_SOURCE_EXTENSIONS = {".py", ".sh", ".js", ".ts", ".c", ".h", ".cpp", ".hpp"}


def _is_sibling_derivative_of_target(
    candidate_rp: str,
    target_rp: Optional[str],
    target_dir_stem: Optional[Tuple[str, str]],
) -> bool:
    if not target_rp or not target_dir_stem:
        return False
    cand_dir = os.path.dirname(candidate_rp)
    cand_stem, cand_ext = os.path.splitext(os.path.basename(candidate_rp))
    if cand_ext.lower() not in DERIVATIVE_RENDER_EXTENSIONS:
        return False
    t_dir, t_stem = target_dir_stem
    c_low = cand_stem.lower()
    return cand_dir == t_dir and (c_low == t_stem or c_low == f"{t_stem}_card")


def _has_non_authoritative_frontmatter_fields(fm: Dict[str, object]) -> bool:
    if not fm:
        return False
    auth_val = fm.get("authoritative")
    if auth_val is False or str(auth_val or "").strip().lower() == "false":
        return True
    if str(fm.get("status", "")).strip().upper() == "NON_AUTHORITATIVE_REFERENCE":
        return True
    if str(fm.get("epistemic_tag", "")).strip().upper() == "EXTERNAL":
        return True
    ext_flag = fm.get("external")
    if ext_flag is True or str(ext_flag or "").strip().lower() == "true":
        return True
    ext_ref = str(fm.get("external_references", "")).strip()
    if ext_ref and ext_ref.lower() not in ("[]", "none", "null", "false", "0"):
        return True
    return False


def _is_non_authoritative_md_source(fp: str) -> bool:
    """Return True if a Markdown file's frontmatter declares `authoritative: false`, `epistemic_tag: EXTERNAL`, or non-empty `external_references`."""
    if os.path.splitext(fp)[1].lower() != ".md" or not os.path.isfile(fp):
        return False
    try:
        with open(fp, "rb") as fh:
            head = fh.read(4096).decode("utf-8", errors="ignore")
        if not head.lstrip("\ufeff").startswith("---"):
            return False
        fm, _, _ = homunculus_paths.parse_frontmatter_full(head.lstrip("\ufeff"), coerce_bools=True)
        return _has_non_authoritative_frontmatter_fields(fm)
    except OSError:
        return False


def _is_lessons_learned_source(fp: str) -> bool:
    """Return True if the file is a Lessons Learned ledger (`*_Lessons_*.md`), `Host_Runtime/`, `Pages/`, `Quarantine/`, or `study_briefs/`."""
    bname_low = os.path.basename(fp).lower()
    parts_low = [seg.lower() for seg in os.path.abspath(fp).split(os.sep)]
    if (
        "quarantine" in parts_low
        or "study_briefs" in parts_low
        or "problem_solve" in parts_low
        or "addon_staging" in parts_low
        or "host_runtime" in parts_low
        or "pages" in parts_low
    ):
        return True
    if (
        bname_low.endswith("_lessons_learned.md")
        or bname_low.endswith("_lessons_archive.md")
        or "_lessons_vol_" in bname_low
        or "_lessons_archive_vol_" in bname_low
        or "engineering_principles_vol_" in bname_low
        or "engineering_principles_archive_vol_" in bname_low
        or bname_low.startswith("host_runtime")
        or bname_low.endswith("_playbooks.md")
        or bname_low in (
            "lessons_learned_template.md",
            "project_playbooks.md",
            "engineering_principles.md",
            "engineering_principles_archive.md",
        )
    ):
        return True
    return False


_BLOCKED_PROVENANCE_SEGMENTS: frozenset[str] = frozenset(
    {"quarantine", "study_briefs", "addon_staging", "version_logs", "principles", "host_runtime", "pages"}
)


def _is_memory_projects_dir(sd: str) -> bool:
    """Return True when `sd` is `<memory_root>/Projects/<Project>` rather than a user repo under `~/Projects`."""
    abs_sd = os.path.abspath(sd)
    parent = os.path.dirname(abs_sd)
    if os.path.basename(parent).lower() != "projects":
        return False
    mem_root = os.path.dirname(parent)
    return (
        os.path.isdir(os.path.join(mem_root, "Directory"))
        and os.path.isdir(os.path.join(mem_root, "Tasks"))
    ) or os.path.isfile(os.path.join(abs_sd, f"{os.path.basename(abs_sd)}_Lessons_Learned.md"))


def _is_allowed_provenance_fs_candidate(
    cand_path: str,
    sd: str,
    use_parent_dir: bool,
    idx: "SourceIndex",
    *,
    expect_dir: bool = False,
) -> bool:
    """Allow fallback filesystem provenance only for indexed or primary-repo paths, blocking unindexed memory files."""
    exists_ok = os.path.isdir(cand_path) if expect_dir else os.path.exists(cand_path)
    if not exists_ok:
        return False
    abs_cand = os.path.abspath(cand_path)
    abs_cand_low = abs_cand.lower()
    if not expect_dir and abs_cand_low in idx.file_infos:
        return True
    rp_parts_low = [seg.lower() for seg in os.path.realpath(abs_cand).split(os.sep) if seg]
    if any(seg in _BLOCKED_PROVENANCE_SEGMENTS for seg in rp_parts_low):
        return False
    if os.path.isfile(abs_cand) and (
        _is_lessons_learned_source(abs_cand) or _is_non_authoritative_md_source(abs_cand)
    ):
        return False
    sd_parent_low = os.path.basename(os.path.dirname(os.path.abspath(sd))).lower()
    if use_parent_dir and sd_parent_low == "projects":
        return False
    if _is_memory_projects_dir(sd):
        return False
    return True


def collect_source_files(
    paths: List[str],
    target_path: Optional[str] = None,
    excluded_nonauth_out: Optional[List[str]] = None,
) -> Tuple[List[str], List[str], List[str]]:
    collected: List[str] = []
    excluded_circular: List[str] = []
    excluded_lessons: List[str] = []
    seen: Set[str] = set()
    target_rp: Optional[str] = None
    target_dir_stem: Optional[Tuple[str, str]] = None
    if target_path and target_path != "-" and os.path.exists(target_path):
        target_rp = os.path.realpath(target_path)
        target_dir_stem = (
            os.path.dirname(target_rp),
            os.path.splitext(os.path.basename(target_rp))[0].lower(),
        )

    explicit_dirs = {os.path.realpath(p) for p in paths if os.path.isdir(p)}

    for p in paths:
        if not os.path.exists(p):
            raise FileNotFoundError(f"Authoritative source path does not exist: {p}")
        if os.path.isfile(p):
            rp = os.path.realpath(p)
            rp_parts_low = [seg.lower() for seg in rp.split(os.sep)]
            if "quarantine" in rp_parts_low:
                raise ValueError(
                    f"QUARANTINE_SOURCE_REJECTED: Source file '{p}' resides inside a Quarantine/ "
                    f"directory and cannot be used as authoritative ground truth."
                )
            if "study_briefs" in rp_parts_low:
                raise ValueError(
                    f"STUDY_BRIEF_SOURCE_REJECTED: Source file '{p}' resides inside an unpromoted study_briefs/ "
                    f"directory and cannot be used as authoritative ground truth until promoted to memory/."
                )
            if "problem_solve" in rp_parts_low:
                raise ValueError(
                    f"PROBLEM_SOLVE_SOURCE_REJECTED: Source file '{p}' resides inside a quarantined problem_solve/ "
                    f"workspace and cannot be used as authoritative ground truth until harvested into memory/."
                )
            if "addon_staging" in rp_parts_low:
                raise ValueError(
                    f"ADDON_STAGING_SOURCE_REJECTED: Source file '{p}' resides inside an unpromoted addon_staging/ "
                    f"directory and cannot be used as authoritative ground truth until promoted via memory_gateway.py."
                )
            if target_rp and (
                rp == target_rp
                or _is_sibling_derivative_of_target(rp, target_rp, target_dir_stem)
            ):
                raise ValueError(
                    f"Self-referential circular validation blocked: --target '{target_path}' cannot validate against '{p}'."
                )
            if _is_lessons_learned_source(p):
                excluded_lessons.append(p)
                continue
            if _is_non_authoritative_md_source(p):
                if excluded_nonauth_out is not None:
                    excluded_nonauth_out.append(p)
                continue
            if rp not in seen:
                seen.add(rp)
                collected.append(p)
        elif os.path.isdir(p):
            rp_dir = os.path.realpath(p)
            rp_dir_parts_low = [seg.lower() for seg in rp_dir.split(os.sep)]
            if "quarantine" in rp_dir_parts_low:
                raise ValueError(
                    f"QUARANTINE_SOURCE_REJECTED: Source directory '{p}' resides inside a Quarantine/ "
                    f"directory and cannot be used as authoritative ground truth."
                )
            if "study_briefs" in rp_dir_parts_low:
                raise ValueError(
                    f"STUDY_BRIEF_SOURCE_REJECTED: Source directory '{p}' resides inside an unpromoted study_briefs/ "
                    f"directory and cannot be used as authoritative ground truth until promoted to memory/."
                )
            if "addon_staging" in rp_dir_parts_low:
                raise ValueError(
                    f"ADDON_STAGING_SOURCE_REJECTED: Source directory '{p}' resides inside an unpromoted addon_staging/ "
                    f"directory and cannot be used as authoritative ground truth until promoted via memory_gateway.py."
                )
            for root, dirs, files in os.walk(p):
                kept_dirs = []
                for d in dirs:
                    if d.startswith(".") or d == "__pycache__":
                        continue
                    if d in BULK_EXCLUDE_DIRS:
                        subpath = os.path.realpath(os.path.join(root, d))
                        if subpath not in explicit_dirs and not any(exp.startswith(subpath + os.sep) for exp in explicit_dirs):
                            continue
                    kept_dirs.append(d)
                dirs[:] = sorted(kept_dirs)
                for fn in sorted(files):
                    ext = os.path.splitext(fn)[1].lower()
                    if ext in TEXT_EXTENSIONS or fn in ("LICENSE", "CNAME"):
                        fp = os.path.join(root, fn)
                        rp = os.path.realpath(fp)
                        if target_rp and (
                            rp == target_rp
                            or _is_sibling_derivative_of_target(rp, target_rp, target_dir_stem)
                        ):
                            excluded_circular.append(fp)
                            continue
                        if _is_lessons_learned_source(fp):
                            excluded_lessons.append(fp)
                            continue
                        if _is_non_authoritative_md_source(fp):
                            if excluded_nonauth_out is not None:
                                excluded_nonauth_out.append(fp)
                            continue
                        if rp not in seen:
                            seen.add(rp)
                            collected.append(fp)
    return collected, excluded_circular, excluded_lessons


def map_qualifier_group(raw_q: str) -> Optional[str]:
    ql = re.sub(r"\s+", " ", raw_q.lower().strip())
    for grp, syns in QUALIFIER_GROUPS:
        if ql in syns:
            return grp
    return None


class SourceFileInfo:
    def __init__(self, fp: str, text: str, h10: str) -> None:
        self.fp = fp
        self.abs_fp = os.path.abspath(fp)
        self.h10 = h10
        self.lines = text.splitlines()
        self.line_count = max(1, len(self.lines))
        self.frontmatter_range: Optional[Tuple[int, int]] = None
        if self.lines and self.lines[0].strip() == "---":
            for idx in range(1, len(self.lines)):
                if self.lines[idx].strip() == "---":
                    self.frontmatter_range = (1, idx + 1)
                    break

        self.quarantined_ranges: List[Tuple[int, int, str]] = []
        q_start: Optional[int] = None
        q_lvl: Optional[int] = None
        q_title: str = ""
        marker_start: Optional[int] = None
        marker_title: str = ""
        for idx, ln in enumerate(self.lines):
            line_no = idx + 1
            s_ln = ln.strip()
            if re.search(r"<!--\s*(?:QUARANTINE-ZONE|SESSION-HANDOFF|FIRST-PRINCIPLES-THEORY):START\s*-->", s_ln, re.IGNORECASE):
                marker_start = line_no
                if "SESSION-HANDOFF" in s_ln.upper():
                    marker_title = "SESSION-HANDOFF"
                elif "FIRST-PRINCIPLES-THEORY" in s_ln.upper():
                    marker_title = "FIRST-PRINCIPLES-THEORY"
                else:
                    marker_title = "QUARANTINE-ZONE"
            if marker_start is not None and re.search(r"<!--\s*(?:QUARANTINE-ZONE|SESSION-HANDOFF|FIRST-PRINCIPLES-THEORY):END\s*-->", s_ln, re.IGNORECASE):
                self.quarantined_ranges.append((marker_start, line_no, marker_title))
                marker_start = None
                marker_title = ""
            hm = HEADING_LEVEL_RE.match(s_ln)
            if hm:
                lvl = len(hm.group(1))
                if q_lvl is not None and lvl <= q_lvl:
                    self.quarantined_ranges.append((q_start, line_no - 1, q_title))
                    q_start = None
                    q_lvl = None
                    q_title = ""
                if QUARANTINE_HEADING_RE.match(s_ln):
                    q_start = line_no
                    q_lvl = lvl
                    q_title = s_ln
        if q_start is not None:
            self.quarantined_ranges.append((q_start, len(self.lines), q_title))

        self.customer_entity = ""
        self.raw_customer_token = ""
        m_cust = re.search(
            r"^\s*['\"]?entity['\"]?\s*:\s*['\"\[]?([A-Za-z0-9_-]+)['\"\]]?",
            text[:500],
            re.IGNORECASE | re.MULTILINE,
        )
        if m_cust:
            raw_c = m_cust.group(1).lower().replace("-", "_")
            if raw_c not in ("default_entity", "my_organization", "shared", "none", "unset"):
                self.raw_customer_token = raw_c
                self.customer_entity = _canonicalize_entity_token(raw_c)

        self.entity = self._detect_entity(text)

    def check_warning_context(self, start_line: int, end_line: int, claiming_text: str) -> Optional[str]:
        ext = os.path.splitext(self.abs_fp)[1].lower()
        is_code = ext in CODE_SOURCE_EXTENSIONS
        c_st = max(1, start_line - 5)
        c_en = min(self.line_count, end_line + 5)
        # Clamp upward expansion at Markdown section headings or distinct GitHub alert block boundaries
        for up_idx in range(start_line - 1, c_st - 2, -1):
            if 0 <= up_idx < self.line_count:
                s_up = self.lines[up_idx].strip()
                if up_idx < start_line - 1 and HEADING_LEVEL_RE.match(s_up):
                    c_st = up_idx + 2
                    break
                if re.match(r"^>\s*\[!(?:NOTE|TIP|IMPORTANT)\]", s_up, re.IGNORECASE):
                    c_st = up_idx + 1
                    break
                if (
                    up_idx < start_line - 1
                    and not s_up
                    and 0 <= start_line - 1 < self.line_count
                    and self.lines[start_line - 1].lstrip().startswith(">")
                ):
                    c_st = up_idx + 2
                    break
        # Clamp downward expansion at the next Markdown section heading or distinct GitHub alert block
        for dn_idx in range(end_line, c_en):
            if 0 <= dn_idx < self.line_count:
                s_dn = self.lines[dn_idx].strip()
                if HEADING_LEVEL_RE.match(s_dn) or re.match(
                    r"^>\s*\[!(?:NOTE|TIP|IMPORTANT|WARNING|CAUTION|DANGER)\]", s_dn, re.IGNORECASE
                ):
                    c_en = dn_idx
                    break
                if (
                    not s_dn
                    and 0 <= end_line - 1 < self.line_count
                    and self.lines[end_line - 1].lstrip().startswith(">")
                ):
                    c_en = dn_idx
                    break
        cited_in_blockquote = any(
            0 <= i < self.line_count and self.lines[i].lstrip().startswith(">")
            for i in range(start_line - 1, min(self.line_count, end_line))
        )
        for idx in range(c_st - 1, c_en):
            ln = self.lines[idx]
            if not cited_in_blockquote and not (start_line - 1 <= idx < end_line) and ln.lstrip().startswith(">"):
                continue
            if is_code:
                # In executable source code, inspect only comment annotations so regex/identifier literals don't false-trigger
                m_cmt = re.search(r"(?:#|//|/\*)(.*)$", ln)
                if not m_cmt:
                    continue
                ln = m_cmt.group(1)
            wm = WARNING_CONTEXT_RE.search(ln)
            if wm:
                if not WARNING_ACK_RE.search(claiming_text):
                    return f"Source line {idx + 1} contains warning/prohibition context ('{wm.group(0).strip()}') without citation acknowledging hazard/negation"
        return None

    def _detect_entity(self, text: str) -> str:
        bname = os.path.basename(self.abs_fp).lower()
        path_parts = [seg for seg in self.abs_fp.lower().split(os.sep) if seg]
        if (
            "fastener" in bname
            or "style" in bname
            or "standard" in bname
            or "standards_and_specs" in path_parts
            or "templates" in path_parts
            or "engineering_logs" in path_parts
            or "visuals" in path_parts
            or "tasks" in path_parts
            or "directory" in path_parts
        ):
            return "*"
        if re.search(
            r"^type:\s*['\"]?(?:standard|moc-hub|task-umbrella|task-landing-pad|engineering-log|architecture-diagram|command-reference|entity-directory|decision-router)\b",
            text[:500],
            re.IGNORECASE | re.MULTILINE,
        ):
            return "*"
        m_proj = re.search(
            r"^\s*['\"]?(?:project|parent_note)['\"]?\s*:\s*['\"\[]?([A-Za-z0-9_-]+)['\"\]]?",
            text[:500],
            re.IGNORECASE | re.MULTILINE,
        )
        if m_proj:
            raw_p = m_proj.group(1).lower().replace("-", "_")
            return _canonicalize_entity_token(raw_p)
        m_ent = re.search(
            r"^\s*['\"]?entity['\"]?\s*:\s*['\"\[]?([A-Za-z0-9_-]+)['\"\]]?",
            text[:500],
            re.IGNORECASE | re.MULTILINE,
        )
        if m_ent:
            raw_e = m_ent.group(1).lower().replace("-", "_")
            if raw_e not in ("default_entity", "my_organization", "shared", "none", "unset"):
                return _canonicalize_entity_token(raw_e)
        for prefix in ("project_alpha", "project_beta", "client_a", "client_b"):
            if prefix in bname:
                return prefix
        # Inspect parent repository directory names from innermost folder outward
        for seg in reversed(path_parts[:-1]):
            if seg in ENTITY_ALIASES:
                return ENTITY_ALIASES[seg]
            for prefix in ("project_alpha", "project_beta", "client_a", "client_b"):
                if re.search(rf"(?:^|[_-]){prefix}(?:$|[_-])", seg):
                    return prefix
        # Walk from innermost parent directory outward so enclosing git repos
        # (e.g., /Projects/<Org>/<Repo>/.git) and leaf project folders win over outer org grouping folders.
        cur_d = os.path.dirname(self.abs_fp)
        prev_non_generic: Optional[str] = None
        while cur_d and cur_d != os.sep:
            d_base = os.path.basename(cur_d).lower().replace("-", "_")
            parent_d = os.path.dirname(cur_d)
            parent_base = os.path.basename(parent_d).lower().replace("-", "_") if parent_d and parent_d != cur_d else ""
            grandparent_d = os.path.dirname(parent_d) if parent_d and parent_d != cur_d else ""
            grandparent_base = (
                os.path.basename(grandparent_d).lower().replace("-", "_")
                if grandparent_d and grandparent_d != parent_d
                else ""
            )
            if d_base and not d_base.startswith(".") and d_base not in GENERIC_NON_ENTITY_SEGMENTS:
                if os.path.exists(os.path.join(cur_d, ".git")):
                    return _canonicalize_entity_token(d_base)
                if re.match(
                    r"^(?:project_[a-z0-9_]+|proj_[a-z0-9_]+|repo_[a-z0-9_]+|[a-z0-9]+_(?:remote_air|toolhead|gantry|bowden|air|extruder|heater|sensor|controller|board|assembly|drybox|rig|module|router))$",
                    d_base,
                ):
                    return _canonicalize_entity_token(d_base)
                if parent_base in ("projects", "repositories", "workspaces"):
                    if grandparent_base in ("memory", "homunculus_memory", "vault") or not prev_non_generic:
                        return _canonicalize_entity_token(d_base)
                    has_repo_root_markers = any(
                        os.path.exists(os.path.join(cur_d, marker))
                        for marker in (
                            "README.md",
                            "pyproject.toml",
                            "package.json",
                            "Cargo.toml",
                            "Makefile",
                            "CMakeLists.txt",
                            ".homunculus.json",
                            "BOM.md",
                            "Assembly_Guide.md",
                        )
                    )
                    chosen = d_base if has_repo_root_markers else prev_non_generic
                    return _canonicalize_entity_token(chosen)
                prev_non_generic = d_base
            if not parent_d or parent_d == cur_d:
                break
            cur_d = parent_d
        m_fn_ent = re.match(r"^([a-z0-9]+(?:_[a-z0-9]+)?)_(?:hardware|bom|spec|manifest|control)\.", bname)
        if m_fn_ent:
            cand_fn = m_fn_ent.group(1)
            if cand_fn not in GENERIC_NON_ENTITY_SEGMENTS:
                return _canonicalize_entity_token(cand_fn)
        return "*"


GENERIC_NON_ENTITY_SEGMENTS: Set[str] = {
    "home", "users", "root", "tmp", "var", "opt", "etc", "usr",
    "projects", "engineering", "workspaces", "repositories",
    "homunculus_memory", "memory", "vault", "quarantine", "study_briefs",
    "standards_and_specs", "templates", "visuals", "tasks", "engineering_logs",
    "rules", "skills", "scripts", "adapters", "docs", "references", "tests",
    "stl_files", "step_files", "cad", "firmware", "images", "assets", "releases",
    "scratch", "sandbox_runs", "brain", "sources", "src", "data", "config",
    "print", "assembly", "main", "rear", "front", "top", "bottom", "system", "repo", "skill",
}

GENERIC_ENTITY_PREFIXES: Set[str] = {
    "the", "new", "my", "our", "custom",
    "project", "proj", "repo", "repository", "workspace",
    "client", "customer", "tenant", "org", "team", "partner", "vendor",
    "system", "subsystem", "module", "board", "pcb", "mcu", "service",
    "app", "lib", "pkg", "node", "unit", "stage", "rig", "pod", "hub",
    "sensor", "motor", "heater", "valve", "pump", "drive", "test", "mock",
}

TRAILING_ROLE_SUFFIX_RE = re.compile(
    r"_(?:remote_air|toolhead|gantry|bowden|air|extruder|heater|sensor|controller|"
    r"board|pcb|assembly|drybox|rig|module|router|bracket|service|system|subsystem|"
    r"hardware|software|firmware|docs|spec|manifest|hub|v\d+|rev\d+|mk\d+)$"
)

ENTITY_ALIASES: Dict[str, str] = {
    "project_alpha": "project_alpha",
    "alpha": "project_alpha",
    "project_beta": "project_beta",
    "beta": "project_beta",
    "client_a": "client_a",
    "customer_a": "client_a",
    "client_b": "client_b",
    "customer_b": "client_b",
    "homunculus": "homunculus",
}


def _canonicalize_entity_token(raw_token: str) -> str:
    clean = raw_token.strip().lower().replace("-", "_")
    if clean in ENTITY_ALIASES:
        return ENTITY_ALIASES[clean]
    first = clean.split("_")[0]
    if first in GENERIC_ENTITY_PREFIXES and "_" in clean:
        return clean
    stripped = TRAILING_ROLE_SUFFIX_RE.sub("", clean)
    if stripped and stripped not in GENERIC_ENTITY_PREFIXES and stripped not in GENERIC_NON_ENTITY_SEGMENTS:
        return ENTITY_ALIASES.get(stripped, stripped)
    return ENTITY_ALIASES.get(clean, clean)


def detect_entities_in_text(
    text: str,
    known_entities: Optional[Set[str]] = None,
    extra_aliases: Optional[Dict[str, str]] = None,
) -> Set[str]:
    t_low = text.lower()
    found: Set[str] = set()
    combined_aliases = dict(ENTITY_ALIASES)
    if extra_aliases:
        combined_aliases.update(extra_aliases)
    for alias, canonical in combined_aliases.items():
        alias_pat = re.escape(alias).replace(r"\_", r"[\s_-]+")
        if re.search(rf"(?<![a-z0-9]){alias_pat}(?![a-z0-9])", t_low):
            if known_entities and canonical not in known_entities and "*" not in known_entities:
                continue
            found.add(canonical)
    if known_entities:
        for ke in known_entities:
            if ke != "*":
                ke_pat = re.escape(ke).replace(r"\_", r"[\s_-]+")
                if re.search(rf"(?<![a-z0-9]){ke_pat}(?![a-z0-9])", t_low):
                    found.add(ke)
    return found


def _normalize_file_ref(ref: str) -> str:
    norm = (ref or "").strip().replace("\\", "/")
    if norm.lower().startswith("head:"):
        norm = norm[5:].strip()
    while norm.startswith("./"):
        norm = norm[2:]
    return norm.lower()


def _register_source_file_info(
    file_infos: Dict[str, "SourceFileInfo"],
    fp: str,
    info: "SourceFileInfo",
) -> None:
    bname_low = os.path.basename(fp).lower()
    abs_fp = os.path.abspath(fp)
    abs_fp_low = abs_fp.lower()
    abs_posix_low = abs_fp.replace("\\", "/").lower()
    file_infos[bname_low] = info
    file_infos[abs_fp_low] = info
    file_infos[abs_posix_low] = info
    parts = [p for p in abs_posix_low.split("/") if p and not (len(p) == 2 and p[1] == ":" and p[0].isalpha())]
    for k in range(2, min(len(parts), 12) + 1):
        file_infos["/".join(parts[-k:])] = info


class SourceIndex:
    def __init__(
        self,
        source_files: List[str],
        excluded_circular: Optional[List[str]] = None,
        excluded_lessons: Optional[List[str]] = None,
        excluded_nonauth: Optional[List[str]] = None,
        *,
        _skip_build: bool = False,
        _raw_bytes_by_fp: Optional[Dict[str, bytes]] = None,
    ) -> None:
        self.file_hashes: List[Tuple[str, str]] = []
        self.provenance_warnings: List[Dict[str, object]] = []
        self.excluded_circular: List[str] = excluded_circular or []
        self.excluded_lessons: List[str] = excluded_lessons or []
        self.excluded_nonauth: List[str] = excluded_nonauth or []
        self.file_infos: Dict[str, SourceFileInfo] = {}
        self.num_units: Set[Tuple[float, str]] = set()
        self.entity_num_units: Dict[str, Set[Tuple[float, str]]] = {}
        self.qualified_num_units: Set[Tuple[float, str, str]] = set()
        self.entity_qualified_num_units: Dict[str, Set[Tuple[float, str, str]]] = {}
        self.counted_entities: Set[Tuple[float, str]] = set()
        self.entity_counted_entities: Dict[str, Set[Tuple[float, str]]] = {}
        self.numbers_all: Set[float] = set()
        self.entity_numbers_all: Dict[str, Set[float]] = {}
        self.fasteners: Set[str] = set()
        self.entity_fasteners: Dict[str, Set[str]] = {}
        self.designators: Set[str] = set()
        self.entity_designators: Dict[str, Set[str]] = {}
        self.git_root_entities: Dict[str, Set[str]] = {}
        self.has_git_roots: bool = False
        self._git_sha_cache: Dict[str, List[Tuple[str, Set[str]]]] = {}
        self.source_basenames: Set[str] = set()
        self.source_max_lines: Dict[str, int] = {}
        self.source_dirs: Set[str] = set()
        self.raw_lower_chunks: List[str] = []
        self.entity_raw_chunks: Dict[str, List[str]] = {}
        self.raw_blob: str = ""
        self.raw_blob_nocomma: str = ""
        self.entity_raw_blobs: Dict[str, str] = {}
        self.entity_raw_blobs_nocomma: Dict[str, str] = {}
        self.dynamic_aliases: Dict[str, str] = {}
        self.ambiguous_umbrellas: Dict[str, Set[str]] = {}
        self.lesson_ids: Set[str] = set()
        self.nonauth_active_hints: Dict[Tuple[float, str], str] = {}
        self.nonauth_active_fasteners: Dict[str, str] = {}
        self.nonauth_tier5_hints: Dict[Tuple[float, str], str] = {}
        self.nonauth_tier5_fasteners: Dict[str, str] = {}
        self.vrf_token: str = ""

        if _skip_build:
            return

        git_cache = GitWorktreeCache()
        cust_to_projects: Dict[str, Set[str]] = {}
        prefix_to_projects: Dict[str, Set[str]] = {}

        for fp in source_files:
            raw_bytes = _raw_bytes_by_fp.get(fp) if _raw_bytes_by_fp is not None else None
            if raw_bytes is None:
                with open(fp, "rb") as f_src:
                    raw_bytes = f_src.read()
            h10 = hashlib.sha256(raw_bytes).hexdigest()[:10]
            self.file_hashes.append((fp, h10))
            bname_low = os.path.basename(fp).lower()
            self.source_basenames.add(bname_low)
            self.source_dirs.add(os.path.dirname(os.path.abspath(fp)))
            self.raw_lower_chunks.append(bname_low)
            text = raw_bytes.decode("utf-8", errors="replace")
            info = SourceFileInfo(fp, text, h10)
            _register_source_file_info(self.file_infos, fp, info)
            self.source_max_lines[bname_low] = max(self.source_max_lines.get(bname_low, 0), info.line_count)
            prov_reasons = inspect_source_provenance(fp, text, git_cache=git_cache)
            if prov_reasons:
                self.provenance_warnings.append({"file": fp, "reasons": prov_reasons})
            if info.entity != "*":
                for cust_tok in (info.customer_entity, info.raw_customer_token):
                    if cust_tok and cust_tok != info.entity:
                        cust_to_projects.setdefault(cust_tok, set()).add(info.entity)
                        compact_cust = cust_tok.replace("_", "")
                        if compact_cust and compact_cust != info.entity:
                            cust_to_projects.setdefault(compact_cust, set()).add(info.entity)
                if "_" in info.entity:
                    p_first = info.entity.split("_")[0]
                    if p_first not in GENERIC_ENTITY_PREFIXES and p_first not in GENERIC_NON_ENTITY_SEGMENTS:
                        prefix_to_projects.setdefault(p_first, set()).add(info.entity)
            self._index_text(text, info.entity)

        # Index LL-* / ADR-* / PB-* IDs ONLY + Non-Authoritative Hint Index across excluded lesson/playbook files (plus sibling project lessons/quarantine)
        cand_lesson_files: Set[str] = set(self.excluded_lessons)
        scan_parent_dirs: Set[str] = set(self.source_dirs)
        for sf_p in list(source_files) + list(self.excluded_lessons):
            scan_parent_dirs.add(os.path.dirname(os.path.abspath(sf_p)))
        for sd in sorted(scan_parent_dirs):
            if not os.path.isdir(sd):
                continue
            for fn_cand in os.listdir(sd):
                if fn_cand.lower().endswith(("_lessons_learned.md", "_lessons_archive.md", "_playbooks.md", "engineering_principles.md", "engineering_principles_archive.md")):
                    cand_lesson_files.add(os.path.join(sd, fn_cand))
            for sub_nm in ("Archive", "Quarantine"):
                sub_d = os.path.join(sd, sub_nm)
                if os.path.isdir(sub_d):
                    for fn_cand in os.listdir(sub_d):
                        if fn_cand.lower().endswith(".md"):
                            cand_lesson_files.add(os.path.join(sub_d, fn_cand))
            # Check sibling `<memory_root>/Principles/` when `sd` is `Projects/<Project>`
            mem_cand_p = os.path.dirname(os.path.dirname(sd))
            prin_d = os.path.join(mem_cand_p, "Principles")
            if os.path.basename(os.path.dirname(sd)).lower() == "projects" and os.path.isdir(prin_d):
                for p_rel in ("Engineering_Principles.md", os.path.join("Archive", "Engineering_Principles_Archive.md")):
                    pfp = os.path.join(prin_d, p_rel)
                    if os.path.isfile(pfp):
                        cand_lesson_files.add(pfp)
        for lfp in sorted(cand_lesson_files):
            if not os.path.isfile(lfp):
                continue
            try:
                with open(lfp, "r", encoding="utf-8", errors="ignore") as f_ll:
                    ltxt = f_ll.read()
            except OSError:
                continue
            lbname = os.path.basename(lfp)
            for mid in re.finditer(r"\b((?:LL|ADR|PB|PRIN)-(?:[A-Z0-9]+-)?\d+)\b", ltxt):
                id_low = mid.group(1).lower()
                self.lesson_ids.add(id_low)
                self.designators.add(normalize_designator(mid.group(1)))
            cur_lid = "Quarantine" if "quarantine" in lfp.lower() else "header"
            cur_t5 = False
            for l_ln in ltxt.splitlines():
                s_ll = l_ln.strip()
                mh_ll = re.match(r"^###\s+`?((?:LL|ADR|PB|PRIN)-(?:[A-Z0-9]+-)?\d+)`?(.*)$", s_ll)
                if mh_ll:
                    cur_lid = mh_ll.group(1)
                    cur_t5 = "[TIER5]" in mh_ll.group(2)
                    continue
                is_never_row = s_ll.startswith("|") and ("Never Re-Add" not in s_ll) and ("Subsystem" not in s_ll) and len(s_ll.split("|")) >= 4
                if is_never_row and "SUBSYSTEM-INVARIANTS" in ltxt:
                    cells_ll = [c.strip() for c in s_ll.strip("|").split("|")]
                    if len(cells_ll) >= 3 and not cells_ll[0].startswith(("`LL-", "**`LL-")):
                        for m_qu in SINGLE_NUM_UNIT_RE.finditer(cells_ll[2]):
                            u_c = canonicalize_unit(m_qu.group(3), m_qu.group(2))
                            if u_c and u_c not in ("s", "ms", "b", "kb", "mb", "gb"):
                                self.nonauth_tier5_hints[(round(parse_num(m_qu.group(1)), 6), u_c)] = f"{lbname}::SUBSYSTEM-INVARIANTS(Never-Re-Add)"
                        for m_f in METRIC_FASTENER_RE.finditer(cells_ll[2]):
                            self.nonauth_tier5_fasteners[normalize_fastener(m_f.group(0))] = f"{lbname}::SUBSYSTEM-INVARIANTS(Never-Re-Add)"
                for m_f in METRIC_FASTENER_RE.finditer(s_ll):
                    nf = normalize_fastener(m_f.group(0))
                    if cur_t5:
                        self.nonauth_tier5_fasteners[nf] = f"{lbname}::{cur_lid}[TIER5]"
                    else:
                        self.nonauth_active_fasteners.setdefault(nf, f"{lbname}::{cur_lid}")
                for m_qu in SINGLE_NUM_UNIT_RE.finditer(s_ll):
                    u_c = canonicalize_unit(m_qu.group(3), m_qu.group(2))
                    if u_c and u_c not in ("s", "ms", "b", "kb", "mb", "gb"):
                        key_qu = (round(parse_num(m_qu.group(1)), 6), u_c)
                        if cur_t5:
                            self.nonauth_tier5_hints[key_qu] = f"{lbname}::{cur_lid}[TIER5]"
                        else:
                            self.nonauth_active_hints.setdefault(key_qu, f"{lbname}::{cur_lid}")

        # Register customer_entity -> project_entity ONLY when unambiguous (1-to-1 across indexed sources).
        # Never alias an umbrella owner (e.g. Umbrella-Org) across multiple distinct projects (e.g. project_alpha vs project_beta).
        for cust_tok, proj_set in cust_to_projects.items():
            if len(proj_set) == 1:
                self.dynamic_aliases[cust_tok] = next(iter(proj_set))
            elif len(proj_set) > 1:
                self.ambiguous_umbrellas[cust_tok] = set(proj_set)
        for p_first, proj_set in prefix_to_projects.items():
            if len(proj_set) == 1 and p_first not in self.dynamic_aliases and p_first not in self.ambiguous_umbrellas:
                self.dynamic_aliases[p_first] = next(iter(proj_set))

        # Discover git repository roots for on-demand O(1) commit verification (`C1`) and index PNG IHDR pixel dimensions (`C2`)
        checked_git_roots: Dict[str, bool] = {}
        seen_img_dirs: Set[str] = set()
        for sd in sorted(self.source_dirs):
            # Determine entity associated with this directory
            sd_ent = "*"
            for finfo in self.file_infos.values():
                if os.path.dirname(finfo.abs_fp) == sd and finfo.entity != "*":
                    sd_ent = finfo.entity
                    break
            cur_g = sd
            while cur_g and cur_g != os.sep:
                if os.path.exists(os.path.join(cur_g, ".git")):
                    if cur_g not in checked_git_roots:
                        has_head = False
                        try:
                            proc_h = subprocess.run(
                                ["git", "--no-optional-locks", "-C", cur_g, "rev-parse", "--verify", "--quiet", "HEAD"],
                                stdin=subprocess.DEVNULL,
                                capture_output=True,
                                text=True,
                                encoding="utf-8",
                                errors="replace",
                                timeout=2.0,
                                check=False,
                            )
                            has_head = proc_h.returncode == 0
                        except Exception:
                            has_head = False
                        checked_git_roots[cur_g] = has_head
                    if checked_git_roots[cur_g]:
                        self.git_root_entities.setdefault(cur_g, set()).add(sd_ent)
                        self.has_git_roots = True
                    for img_sub in ("Images", "images", "assets", "."):
                        cand_img_dir = os.path.join(cur_g, img_sub) if img_sub != "." else cur_g
                        if os.path.isdir(cand_img_dir) and cand_img_dir not in seen_img_dirs:
                            seen_img_dirs.add(cand_img_dir)
                            for root_i, dirs_i, files_i in os.walk(cand_img_dir):
                                dirs_i[:] = [
                                    d for d in dirs_i
                                    if not d.startswith(".") and d != "__pycache__" and d not in BULK_EXCLUDE_DIRS
                                ]
                                for fn_i in files_i:
                                    if fn_i.lower().endswith(".png"):
                                        fp_i = os.path.join(root_i, fn_i)
                                        if os.path.islink(fp_i):
                                            continue
                                        try:
                                            with open(fp_i, "rb") as f_png:
                                                hdr = f_png.read(24)
                                            if len(hdr) >= 24 and hdr[:8] == b"\x89PNG\r\n\x1a\n" and hdr[12:16] == b"IHDR":
                                                w_px, h_px = struct.unpack(">II", hdr[16:24])
                                                if 1 <= w_px <= 32768 and 1 <= h_px <= 32768:
                                                    for px_v in (float(w_px), float(h_px)):
                                                        self.num_units.add((px_v, "px"))
                                                        self.entity_num_units.setdefault(sd_ent, set()).add((px_v, "px"))
                                                    dim_tok = f"{w_px}x{h_px} px {w_px}×{h_px} px {w_px}x{h_px} {w_px}×{h_px}"
                                                    self.raw_lower_chunks.append(dim_tok)
                                                    self.entity_raw_chunks.setdefault(sd_ent, []).append(dim_tok)
                                        except Exception:
                                            pass
                    break
                parent_g = os.path.dirname(cur_g)
                if parent_g == cur_g:
                    break
                cur_g = parent_g

        self.raw_blob = "\n".join(self.raw_lower_chunks)
        self.raw_blob_nocomma = re.sub(r"(?<=\d),(?=\d{3}(?:,\d{3})*(?!\d))", "", self.raw_blob)

        for ent, chunks in self.entity_raw_chunks.items():
            blob = "\n".join(chunks)
            self.entity_raw_blobs[ent] = blob
            self.entity_raw_blobs_nocomma[ent] = re.sub(r"(?<=\d),(?=\d{3}(?:,\d{3})*(?!\d))", "", blob)

        # Compute deterministic 12-hex Proof-of-Verification Receipt with normalized relative paths
        receipt_seed = "|".join(
            f"{normalize_source_relpath(fp)}:{h}" for fp, h in sorted(self.file_hashes)
        )
        self.vrf_token = "VRF-" + hashlib.sha256(receipt_seed.encode("utf-8")).hexdigest()[:12]

    def get_file_info(self, ref: str) -> Optional[SourceFileInfo]:
        ref_low = _normalize_file_ref(ref)
        if ref_low in self.file_infos:
            return self.file_infos[ref_low]
        bname = os.path.basename(ref_low)
        return self.file_infos.get(bname)

    def check_git_sha(self, token: str, entities: Optional[Set[str]] = None) -> Tuple[bool, Optional[str]]:
        tok_low = re.sub(r"^head:", "", token.strip(), flags=re.IGNORECASE).lower()
        if not (7 <= len(tok_low) <= 40 and all(c in "0123456789abcdef" for c in tok_low)):
            return False, None
        if not self.has_git_roots:
            return False, None
        if tok_low not in self._git_sha_cache:
            hits: List[Tuple[str, Set[str]]] = []
            for g_root, g_ents in sorted(self.git_root_entities.items()):
                try:
                    proc_c = subprocess.run(
                        ["git", "--no-optional-locks", "-C", g_root, "rev-parse", "--verify", "--quiet", f"{tok_low}^{{commit}}"],
                        stdin=subprocess.DEVNULL,
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        timeout=2.0,
                        check=False,
                    )
                    if proc_c.returncode == 0:
                        full_sha = proc_c.stdout.strip().lower()
                        if len(full_sha) == 40 and full_sha.startswith(tok_low):
                            hits.append((full_sha, set(g_ents)))
                except Exception:
                    continue
            self._git_sha_cache[tok_low] = hits
        matched_hits = self._git_sha_cache[tok_low]
        if not matched_hits:
            return False, "UNVERIFIED_GIT_COMMIT_SHA"
        if entities:
            matched_ents: Set[str] = set()
            for _fsha, ents_s in matched_hits:
                matched_ents |= ents_s
            if "*" in matched_ents or (matched_ents & entities):
                return True, None
            other_ents = sorted(e for e in matched_ents if e not in entities and e != "*")
            if other_ents:
                return False, f"CROSS_ENTITY_BORROWING(from={other_ents[0]}, active={sorted(entities)[0]})"
        return True, None

    def _index_text(self, text: str, entity: str) -> None:
        q_text = quarantine_unverified_source_zones(text)
        q_text_no_urls = re.sub(r"https?://[^\s)\]>\"'`]+", " ", q_text, flags=re.IGNORECASE)
        low = q_text.lower()
        self.raw_lower_chunks.append(low)
        if entity not in self.entity_raw_chunks:
            self.entity_raw_chunks[entity] = []
        self.entity_raw_chunks[entity].append(low)

        if entity not in self.entity_num_units:
            self.entity_num_units[entity] = set()
            self.entity_qualified_num_units[entity] = set()
            self.entity_counted_entities[entity] = set()
            self.entity_fasteners[entity] = set()
            self.entity_designators[entity] = set()
            self.entity_numbers_all[entity] = set()

        dia_totals: Dict[float, float] = {}
        for raw_ln in q_text_no_urls.splitlines():
            if not DIGIT_RE.search(raw_ln):
                continue
            qual_scan_ln = re.sub(
                r"\([^()\n]*\b(?:not\s+specified|unspecified|unknown|undetermined|absent|not\s+defined)\b[^()\n]*\)",
                " ",
                raw_ln,
                flags=re.IGNORECASE,
            )
            if not re.search(
                r"\b(?:is|are|was|were|remains?)\s+not\s+(?:specified|defined|known|determined|provided)\b|\bnot\s+specified\s+in\b",
                qual_scan_ln,
                re.IGNORECASE,
            ):
                if QUALIFIER_QUICK_RE.search(qual_scan_ln) and SINGLE_NUM_UNIT_RE.search(qual_scan_ln):
                    ln_low = re.sub(r"\s+", " ", qual_scan_ln.lower())
                    active_grps = [
                        grp for grp, rx in COMPILED_QUALIFIER_GROUPS
                        if rx.search(ln_low)
                    ]
                    if active_grps:
                        for m in SINGLE_NUM_UNIT_RE.finditer(qual_scan_ln):
                            cu = canonicalize_unit(m.group(3), m.group(2))
                            if cu:
                                v = round(parse_num(m.group(1)), 6)
                                for g in active_grps:
                                    pair_q = (v, cu, g)
                                    self.qualified_num_units.add(pair_q)
                                    self.entity_qualified_num_units[entity].add(pair_q)

            for m_dia in re.finditer(
                r"`?[Øø⌀]\s*([+-]?\d+(?:,\d{3})*(?:\.\d+)?)\s*(mm|cm|in|m)`?(?:\s*[×x]\s*`?(\d+)`?)?",
                raw_ln,
                re.IGNORECASE,
            ):
                cu_d = canonicalize_unit(m_dia.group(2), "")
                v_d = round(parse_num(m_dia.group(1)), 6)
                if cu_d:
                    for g_d in ("id", "od"):
                        pair_qd = (v_d, cu_d, g_d)
                        self.qualified_num_units.add(pair_qd)
                        self.entity_qualified_num_units[entity].add(pair_qd)
                if m_dia.group(3):
                    c_d = round(parse_num(m_dia.group(3)), 6)
                    dia_totals[v_d] = round(dia_totals.get(v_d, 0.0) + c_d, 6)
                    for cnt_cand in (c_d, round(2.0 * c_d, 6), dia_totals[v_d]):
                        for cn_d in ("bore", "port", "channel", "part", "insert", "screw", "fastener", "bolt"):
                            pair_cd = (cnt_cand, cn_d)
                            self.counted_entities.add(pair_cd)
                            self.entity_counted_entities[entity].add(pair_cd)

            has_fastener_row = bool(re.search(r"\b(?:shcs|bhcs|fhcs)\b", raw_ln, re.IGNORECASE))
            if ALL_COUNTED_NOUN_STEM_RE.search(raw_ln) or has_fastener_row:
                ln_unquoted = re.sub(r"`([+-]?\d[\d,.–—-]*)`", r"\1", raw_ln)
                ln_nouns = {normalize_counted_noun(nm.group(0)) for nm in ALL_COUNTED_NOUN_STEM_RE.finditer(ln_unquoted)}
                if has_fastener_row:
                    ln_nouns.update(("screw", "bolt", "fastener"))
                if ln_nouns:
                    for nm_num in re.finditer(
                        r"(?<![A-Za-z0-9_.#])(\d{1,3}(?:,\d{3})+|\d+)(?:[x×]\b|(?![A-Za-z0-9_.%]))",
                        ln_unquoted,
                        re.IGNORECASE,
                    ):
                        v_cnt = round(parse_num(nm_num.group(1)), 6)
                        for cn in ln_nouns:
                            pair_c = (v_cnt, cn)
                            self.counted_entities.add(pair_c)
                            self.entity_counted_entities[entity].add(pair_c)

        for m in METRIC_FASTENER_RE.finditer(q_text_no_urls):
            fastener = normalize_fastener(m.group(1))
            self.fasteners.add(fastener)
            self.entity_fasteners[entity].add(fastener)

        for m in DESIGNATOR_RE.finditer(q_text_no_urls):
            desig = normalize_designator(m.group(1))
            self.designators.add(desig)
            self.entity_designators[entity].add(desig)

        for m in SHORE_RE.finditer(q_text_no_urls):
            shore_tok = re.sub(r"^shore\s*", "", m.group(0).lower()).strip()
            self.designators.add(f"shore:{shore_tok}")
            self.entity_designators[entity].add(f"shore:{shore_tok}")

        num_scan_text = re.sub(r"`([+-]?\d[\d,.–—-]*)`", r"\1", q_text_no_urls)

        for m in RANGE_NUM_UNIT_RE.finditer(num_scan_text):
            n1, u1, n2, u2 = m.group(1), m.group(2), m.group(3), m.group(4)
            cu2 = canonicalize_unit(u2, " ") or ("words" if u2 == "w" else UNIT_ALIASES.get(u2.lower()))
            cu1 = (
                (canonicalize_unit(u1, " ") or ("words" if u1 == "w" else UNIT_ALIASES.get(u1.lower())))
                if u1
                else cu2
            )
            if cu1:
                p1 = (round(parse_num(n1), 6), cu1)
                self.num_units.add(p1)
                self.entity_num_units[entity].add(p1)
            if cu2:
                p2 = (round(parse_num(n2), 6), cu2)
                self.num_units.add(p2)
                self.entity_num_units[entity].add(p2)

        for m in SINGLE_NUM_UNIT_RE.finditer(num_scan_text):
            n_str, sep, u_str = m.group(1), m.group(2), m.group(3)
            cu = canonicalize_unit(u_str, sep)
            if cu:
                val = round(parse_num(n_str), 6)
                p = (val, cu)
                self.num_units.add(p)
                self.entity_num_units[entity].add(p)
                if val < 0:
                    self.num_units.add((abs(val), cu))
                    self.entity_num_units[entity].add((abs(val), cu))

        if SPELLED_QUICK_RE.search(low):
            for m in SPELLED_NUM_UNIT_RE.finditer(q_text):
                w_str, u_str = m.group(1).lower(), m.group(2)
                cu = canonicalize_unit(u_str, "")
                if cu and w_str in WORD_NUMBERS:
                    p = (round(WORD_NUMBERS[w_str], 6), cu)
                    self.num_units.add(p)
                    self.entity_num_units[entity].add(p)

        if "x × y × z (mm)" in low:
            for m_env in re.finditer(r"(\d+\.\d+)\s*×\s*(\d+\.\d+)\s*×\s*(\d+\.\d+)", q_text):
                for grp_i in (1, 2, 3):
                    p = (round(parse_num(m_env.group(grp_i)), 6), "mm")
                    self.num_units.add(p)
                    self.entity_num_units[entity].add(p)
            for m_vol in re.finditer(r"`\d+\.\d+\s*×\s*\d+\.\d+\s*×\s*\d+\.\d+`\s*\|\s*`(\d+\.\d+)`", q_text):
                p = (round(parse_num(m_vol.group(1)), 6), "cm3")
                self.num_units.add(p)
                self.entity_num_units[entity].add(p)

        # Standalone numbers: mask dates, URLs, and git commit SHAs to prevent date/URL bleed into numbers_all
        num_clean = DATE_SHA_MASK_RE.sub(" ", q_text_no_urls)
        for m in re.finditer(r"(?<![A-Za-z0-9_.])([+-]?\d+(?:[,_]\d{3})*(?:\.\d+)?)(?:[x×]\b|(?![A-Za-z0-9_.]))", num_clean, re.IGNORECASE):
            try:
                num_v = round(parse_num(m.group(1).replace("_", "")), 6)
                self.numbers_all.add(num_v)
                self.entity_numbers_all[entity].add(num_v)
            except ValueError:
                pass

    def has_num_unit(self, val: float, cu: str, entities: Optional[Union[str, Set[str]]] = None, entity: Optional[str] = None) -> Tuple[bool, Optional[str]]:
        rval = round(val, 6)
        pair = (rval, cu)
        ent_set: Set[str] = set()
        if entities is not None:
            ent_set = {entities} if isinstance(entities, str) else set(entities)
        elif entity is not None:
            ent_set = {entity}

        active = {e for e in ent_set if e != "*"}
        if active:
            allowed = set()
            for e in active:
                allowed |= self.entity_num_units.get(e, set())
            allowed |= self.entity_num_units.get("*", set())
            if pair in allowed:
                return True, None
            for other_ent, s in self.entity_num_units.items():
                if other_ent not in active and other_ent != "*" and pair in s:
                    return False, f"CROSS_ENTITY_BORROWING({other_ent} -> {', '.join(sorted(active))})"
            return pair in self.num_units, None
        return pair in self.num_units, None

    def has_counted_entity(self, val: float, noun: str, entities: Optional[Union[str, Set[str]]] = None, entity: Optional[str] = None) -> Tuple[bool, Optional[str]]:
        rval = round(val, 6)
        pair = (rval, noun)
        ent_set: Set[str] = set()
        if entities is not None:
            ent_set = {entities} if isinstance(entities, str) else set(entities)
        elif entity is not None:
            ent_set = {entity}

        active = {e for e in ent_set if e != "*"}
        if active:
            allowed = set()
            for e in active:
                allowed |= self.entity_counted_entities.get(e, set())
            allowed |= self.entity_counted_entities.get("*", set())
            if pair in allowed:
                return True, None
            for other_ent, s in self.entity_counted_entities.items():
                if other_ent not in active and other_ent != "*" and pair in s:
                    return False, f"CROSS_ENTITY_BORROWING({other_ent} -> {', '.join(sorted(active))})"
            return pair in self.counted_entities, None
        return pair in self.counted_entities, None

    def has_qualified_num_unit(self, val: float, cu: str, grp: str, entities: Optional[Union[str, Set[str]]] = None, entity: Optional[str] = None) -> Tuple[bool, Optional[str]]:
        rval = round(val, 6)
        trip = (rval, cu, grp)
        ent_set: Set[str] = set()
        if entities is not None:
            ent_set = {entities} if isinstance(entities, str) else set(entities)
        elif entity is not None:
            ent_set = {entity}

        active = {e for e in ent_set if e != "*"}
        if active:
            allowed = set()
            for e in active:
                allowed |= self.entity_qualified_num_units.get(e, set())
            allowed |= self.entity_qualified_num_units.get("*", set())
            if trip in allowed:
                return True, None
            for other_ent, s in self.entity_qualified_num_units.items():
                if other_ent not in active and other_ent != "*" and trip in s:
                    return False, f"CROSS_ENTITY_BORROWING({other_ent} -> {', '.join(sorted(active))})"
            return trip in self.qualified_num_units, None
        return trip in self.qualified_num_units, None

    def has_fastener(self, raw_f: str, entities: Optional[Union[str, Set[str]]] = None, entity: Optional[str] = None) -> Tuple[bool, Optional[str]]:
        nf = normalize_fastener(raw_f)
        ent_set: Set[str] = set()
        if entities is not None:
            ent_set = {entities} if isinstance(entities, str) else set(entities)
        elif entity is not None:
            ent_set = {entity}

        active = {e for e in ent_set if e != "*"}
        if active:
            allowed = set()
            for e in active:
                allowed |= self.entity_fasteners.get(e, set())
            allowed |= self.entity_fasteners.get("*", set())
            if nf in allowed or self._fastener_in_blob(nf, entities=active):
                return True, None
            for other_ent, s in self.entity_fasteners.items():
                if other_ent not in active and other_ent != "*" and (nf in s or self._fastener_in_blob(nf, entities={other_ent})):
                    return False, f"CROSS_ENTITY_BORROWING({other_ent} -> {', '.join(sorted(active))})"
            return nf in self.fasteners or self._fastener_in_blob(nf), None
        return nf in self.fasteners or self._fastener_in_blob(nf), None

    def _fastener_in_blob(self, nf: str, entities: Optional[Set[str]] = None, entity: Optional[str] = None) -> bool:
        pat = rf"(?<![a-z0-9]){re.escape(nf)}(?![a-z0-9])"
        ent_set: Set[str] = set()
        if entities is not None:
            ent_set = set(entities)
        elif entity is not None:
            ent_set = {entity}
        active = {e for e in ent_set if e != "*"}
        if active:
            blobs = [self.entity_raw_blobs.get(e, "") for e in active]
            blobs.append(self.entity_raw_blobs.get("*", ""))
            joined = "\n".join(blobs)
            return (nf in joined) and bool(re.search(pat, joined))
        return (nf in self.raw_blob) and bool(re.search(pat, self.raw_blob))

    def has_designator(self, raw_d: str, entities: Optional[Union[str, Set[str]]] = None, entity: Optional[str] = None) -> Tuple[bool, Optional[str]]:
        nd = normalize_designator(raw_d)
        ent_set: Set[str] = set()
        if entities is not None:
            ent_set = {entities} if isinstance(entities, str) else set(entities)
        elif entity is not None:
            ent_set = {entity}

        active = {e for e in ent_set if e != "*"}
        if active:
            allowed = set()
            for e in active:
                allowed |= self.entity_designators.get(e, set())
            allowed |= self.entity_designators.get("*", set())
            if nd in allowed or self._designator_in_blob(nd, entities=active):
                return True, None
            for other_ent, s in self.entity_designators.items():
                if other_ent not in active and other_ent != "*" and (nd in s or self._designator_in_blob(nd, entities={other_ent})):
                    return False, f"CROSS_ENTITY_BORROWING({other_ent} -> {', '.join(sorted(active))})"
            return nd in self.designators or self._designator_in_blob(nd), None
        return nd in self.designators or self._designator_in_blob(nd), None

    def _designator_in_blob(self, nd: str, entities: Optional[Set[str]] = None, entity: Optional[str] = None) -> bool:
        alt_space = nd.replace("-", r"[\s-]+")
        pat = rf"(?<![a-z0-9]){alt_space}(?![a-z0-9])"
        ent_set: Set[str] = set()
        if entities is not None:
            ent_set = set(entities)
        elif entity is not None:
            ent_set = {entity}
        active = {e for e in ent_set if e != "*"}
        if active:
            blobs = [self.entity_raw_blobs.get(e, "") for e in active]
            blobs.append(self.entity_raw_blobs.get("*", ""))
            joined = "\n".join(blobs)
            return bool(re.search(pat, joined))
        return bool(re.search(pat, self.raw_blob))

    def has_shore(self, raw_s: str) -> bool:
        shore_tok = re.sub(r"^shore\s*", "", raw_s.lower()).strip()
        return (f"shore:{shore_tok}" in self.designators) or (shore_tok in self.raw_blob)

    def has_backtick_literal(self, tok: str, entities: Optional[Union[str, Set[str]]] = None, entity: Optional[str] = None) -> Tuple[bool, Optional[str]]:
        t = tok.strip()
        t_low = t.lower()
        ent_set: Set[str] = set()
        if entities is not None:
            ent_set = {entities} if isinstance(entities, str) else set(entities)
        elif entity is not None:
            ent_set = {entity}

        if " " in t and not re.search(r"\.(?:stl|step|stp|xlsx|cfg|py|md|json|csv)\b|![A-Z]+\d+", t_low):
            parts = [p.strip("(),") for p in t.split() if p.strip("(),")]
            for p in parts:
                ok, err = self._single_token_in_source(p, entities=ent_set)
                if not ok:
                    return False, err
            return True, None
        return self._single_token_in_source(t, entities=ent_set)

    def _single_token_in_source(self, tok: str, entities: Optional[Set[str]] = None) -> Tuple[bool, Optional[str]]:
        tl = tok.strip("`'\"()[]{}").lower().strip()
        if not tl:
            return True, None
        if "=" in tl and not tl.startswith("="):
            ok1, err1 = self._exact_token_match(tl, entities=entities)
            if ok1:
                return True, None
            lhs, rhs = tl.split("=", 1)
            ok_lhs, err_lhs = self._exact_token_match(lhs, entities=entities)
            ok_rhs, err_rhs = self._exact_token_match(rhs, entities=entities)
            if not ok_lhs:
                return False, err_lhs
            if not ok_rhs:
                return False, err_rhs
            return True, None
        return self._exact_token_match(tl, entities=entities)

    def _exact_token_match(self, tl: str, entities: Optional[Set[str]] = None) -> Tuple[bool, Optional[str]]:
        tl_nocomma = re.sub(r"(?<=\d),(?=\d{3}(?:,\d{3})*(?!\d))", "", tl)
        pat1 = rf"(?<![a-z0-9]){re.escape(tl)}(?![a-z0-9])"
        pat2 = rf"(?<![a-z0-9]){re.escape(tl_nocomma)}(?![a-z0-9])"
        active = {e for e in (entities or set()) if e != "*"}
        if active:
            blobs1 = [self.entity_raw_blobs.get(e, "") for e in active] + [self.entity_raw_blobs.get("*", "")]
            blobs2 = [self.entity_raw_blobs_nocomma.get(e, "") for e in active] + [self.entity_raw_blobs_nocomma.get("*", "")]
            b1 = "\n".join(blobs1)
            b2 = "\n".join(blobs2)
            if (tl in b1 and bool(re.search(pat1, b1))) or (tl_nocomma in b2 and bool(re.search(pat2, b2))):
                return True, None
            for other_ent in self.entity_raw_blobs:
                if other_ent not in active and other_ent != "*":
                    ob1 = self.entity_raw_blobs.get(other_ent, "")
                    ob2 = self.entity_raw_blobs_nocomma.get(other_ent, "")
                    if (tl in ob1 and bool(re.search(pat1, ob1))) or (tl_nocomma in ob2 and bool(re.search(pat2, ob2))):
                        return False, f"CROSS_ENTITY_BORROWING({other_ent} -> {', '.join(sorted(active))})"
            in_global = (tl in self.raw_blob and bool(re.search(pat1, self.raw_blob))) or (tl_nocomma in self.raw_blob_nocomma and bool(re.search(pat2, self.raw_blob_nocomma)))
            return in_global, None
        in_global = (tl in self.raw_blob and bool(re.search(pat1, self.raw_blob))) or (tl_nocomma in self.raw_blob_nocomma and bool(re.search(pat2, self.raw_blob_nocomma)))
        return in_global, None


_SELF_SCRIPT_SHA256_CACHE: Optional[str] = None


def _self_script_sha256() -> str:
    global _SELF_SCRIPT_SHA256_CACHE
    if _SELF_SCRIPT_SHA256_CACHE is None:
        try:
            with open(os.path.abspath(__file__), "rb") as f_self:
                _SELF_SCRIPT_SHA256_CACHE = hashlib.sha256(f_self.read()).hexdigest()
        except OSError:
            _SELF_SCRIPT_SHA256_CACHE = "unknown"
    return _SELF_SCRIPT_SHA256_CACHE


def _collect_git_root_fingerprint(git_root: str) -> List[object]:
    dot_git = os.path.join(git_root, ".git")
    git_dir = dot_git
    if os.path.isfile(dot_git):
        try:
            with open(dot_git, "r", encoding="utf-8", errors="ignore") as fg:
                first = fg.readline().strip()
            if first.lower().startswith("gitdir:"):
                raw_gd = first.split(":", 1)[1].strip()
                git_dir = raw_gd if os.path.isabs(raw_gd) else os.path.abspath(os.path.join(git_root, raw_gd))
        except OSError:
            pass
    meta: List[object] = [os.path.abspath(git_root), os.path.abspath(git_dir)]
    head_ref_rel = ""
    for rel_m in ("HEAD", "index", os.path.join("logs", "HEAD")):
        mp = os.path.join(git_dir, rel_m)
        try:
            st = os.stat(mp)
            extra = ""
            if rel_m == "HEAD" and st.st_size <= 512:
                with open(mp, "r", encoding="utf-8", errors="ignore") as fh:
                    extra = fh.read().strip()
                if extra.lower().startswith("ref:"):
                    head_ref_rel = extra.split(":", 1)[1].strip()
            meta.append([rel_m, st.st_mtime_ns, st.st_size, extra])
        except OSError:
            meta.append([rel_m, None, None, ""])
    if head_ref_rel:
        ref_p = os.path.join(git_dir, head_ref_rel)
        try:
            st_r = os.stat(ref_p)
            meta.append(["head_ref", head_ref_rel, st_r.st_mtime_ns, st_r.st_size])
        except OSError:
            meta.append(["head_ref", head_ref_rel, None, None])
    return meta


def _compute_source_index_cache_inputs(
    source_files: List[str],
    excluded_circular: List[str],
    excluded_lessons: List[str],
    excluded_nonauth: List[str],
) -> Tuple[str, Dict[str, bytes]]:
    raw_bytes_by_fp: Dict[str, bytes] = {}
    src_records: List[List[str]] = []
    source_dirs: Set[str] = set()
    scan_parent_dirs: Set[str] = set()

    for fp in source_files:
        with open(fp, "rb") as f_in:
            raw_b = f_in.read()
        raw_bytes_by_fp[fp] = raw_b
        abs_fp = os.path.abspath(fp)
        src_records.append([abs_fp, hashlib.sha256(raw_b).hexdigest()])
        pdir = os.path.dirname(abs_fp)
        source_dirs.add(pdir)
        scan_parent_dirs.add(pdir)

    for lf in excluded_lessons:
        scan_parent_dirs.add(os.path.dirname(os.path.abspath(lf)))

    cand_lesson_files: Set[str] = set(os.path.abspath(x) for x in excluded_lessons)
    for sd in sorted(scan_parent_dirs):
        if not os.path.isdir(sd):
            continue
        try:
            for fn_cand in os.listdir(sd):
                if fn_cand.lower().endswith(("_lessons_learned.md", "_lessons_archive.md", "_playbooks.md", "engineering_principles.md", "engineering_principles_archive.md")):
                    cand_lesson_files.add(os.path.abspath(os.path.join(sd, fn_cand)))
            for sub_nm in ("Archive", "Quarantine"):
                sub_d = os.path.join(sd, sub_nm)
                if os.path.isdir(sub_d):
                    for fn_cand in os.listdir(sub_d):
                        if fn_cand.lower().endswith(".md"):
                            cand_lesson_files.add(os.path.abspath(os.path.join(sub_d, fn_cand)))
            mem_cand_p = os.path.dirname(os.path.dirname(sd))
            prin_d = os.path.join(mem_cand_p, "Principles")
            if os.path.basename(os.path.dirname(sd)).lower() == "projects" and os.path.isdir(prin_d):
                for p_rel in ("Engineering_Principles.md", os.path.join("Archive", "Engineering_Principles_Archive.md")):
                    pfp = os.path.join(prin_d, p_rel)
                    if os.path.isfile(pfp):
                        cand_lesson_files.add(os.path.abspath(pfp))
        except OSError:
            continue

    lesson_stats: List[List[object]] = []
    for lfp in sorted(cand_lesson_files):
        try:
            st = os.stat(lfp)
            lesson_stats.append([lfp, st.st_mtime_ns, st.st_size])
        except OSError:
            lesson_stats.append([lfp, None, None])

    git_roots_seen: Set[str] = set()
    git_meta: List[object] = []
    seen_img_dirs: Set[str] = set()
    png_stats: List[List[object]] = []
    for sd in sorted(source_dirs):
        cur_g = sd
        while cur_g and cur_g != os.sep:
            if os.path.exists(os.path.join(cur_g, ".git")):
                if cur_g not in git_roots_seen:
                    git_roots_seen.add(cur_g)
                    git_meta.append(_collect_git_root_fingerprint(cur_g))
                for img_sub in ("Images", "images", "assets", "."):
                    cand_img_dir = os.path.join(cur_g, img_sub) if img_sub != "." else cur_g
                    if os.path.isdir(cand_img_dir) and cand_img_dir not in seen_img_dirs:
                        seen_img_dirs.add(cand_img_dir)
                        for root_i, dirs_i, files_i in os.walk(cand_img_dir):
                            dirs_i[:] = sorted(
                                d for d in dirs_i
                                if not d.startswith(".") and d != "__pycache__" and d not in BULK_EXCLUDE_DIRS
                            )
                            for fn_i in sorted(files_i):
                                if fn_i.lower().endswith(".png"):
                                    fp_i = os.path.join(root_i, fn_i)
                                    if os.path.islink(fp_i):
                                        continue
                                    try:
                                        st_p = os.stat(fp_i)
                                        png_stats.append([os.path.abspath(fp_i), st_p.st_mtime_ns, st_p.st_size])
                                    except OSError:
                                        pass
                break
            parent_g = os.path.dirname(cur_g)
            if parent_g == cur_g:
                break
            cur_g = parent_g

    key_payload = {
        "schema": "verify_claims_source_index_v1",
        "self_sha256": _self_script_sha256(),
        "sources": src_records,
        "excluded_circular": sorted(os.path.abspath(x) for x in excluded_circular),
        "excluded_lessons": sorted(os.path.abspath(x) for x in excluded_lessons),
        "excluded_nonauth": sorted(os.path.abspath(x) for x in excluded_nonauth),
        "adjacent_lessons": lesson_stats,
        "git_meta": sorted(git_meta, key=lambda x: str(x[0])),
        "png_stats": sorted(png_stats, key=lambda x: str(x[0])),
    }
    encoded = json.dumps(key_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest(), raw_bytes_by_fp


def _serialize_source_index(idx: SourceIndex, cache_key: str) -> Dict[str, object]:
    return {
        "schema": "verify_claims_source_index_v1",
        "cache_key": cache_key,
        "file_hashes": [[fp, h10] for fp, h10 in idx.file_hashes],
        "provenance_warnings": idx.provenance_warnings,
        "excluded_circular": idx.excluded_circular,
        "excluded_lessons": idx.excluded_lessons,
        "excluded_nonauth": idx.excluded_nonauth,
        "num_units": [[v, u] for v, u in sorted(idx.num_units)],
        "entity_num_units": {k: [[v, u] for v, u in sorted(s)] for k, s in sorted(idx.entity_num_units.items())},
        "qualified_num_units": [[v, u, g] for v, u, g in sorted(idx.qualified_num_units)],
        "entity_qualified_num_units": {
            k: [[v, u, g] for v, u, g in sorted(s)] for k, s in sorted(idx.entity_qualified_num_units.items())
        },
        "counted_entities": [[v, n] for v, n in sorted(idx.counted_entities)],
        "entity_counted_entities": {
            k: [[v, n] for v, n in sorted(s)] for k, s in sorted(idx.entity_counted_entities.items())
        },
        "numbers_all": sorted(idx.numbers_all),
        "entity_numbers_all": {k: sorted(s) for k, s in sorted(idx.entity_numbers_all.items())},
        "fasteners": sorted(idx.fasteners),
        "entity_fasteners": {k: sorted(s) for k, s in sorted(idx.entity_fasteners.items())},
        "designators": sorted(idx.designators),
        "entity_designators": {k: sorted(s) for k, s in sorted(idx.entity_designators.items())},
        "git_root_entities": {k: sorted(s) for k, s in sorted(idx.git_root_entities.items())},
        "has_git_roots": bool(idx.has_git_roots),
        "source_basenames": sorted(idx.source_basenames),
        "source_max_lines": idx.source_max_lines,
        "source_dirs": sorted(idx.source_dirs),
        "raw_blob": idx.raw_blob,
        "raw_blob_nocomma": idx.raw_blob_nocomma,
        "entity_raw_blobs": idx.entity_raw_blobs,
        "entity_raw_blobs_nocomma": idx.entity_raw_blobs_nocomma,
        "dynamic_aliases": idx.dynamic_aliases,
        "ambiguous_umbrellas": {k: sorted(s) for k, s in sorted(idx.ambiguous_umbrellas.items())},
        "lesson_ids": sorted(idx.lesson_ids),
        "nonauth_active_hints": [[v, u, h] for (v, u), h in sorted(idx.nonauth_active_hints.items())],
        "nonauth_active_fasteners": idx.nonauth_active_fasteners,
        "nonauth_tier5_hints": [[v, u, h] for (v, u), h in sorted(idx.nonauth_tier5_hints.items())],
        "nonauth_tier5_fasteners": idx.nonauth_tier5_fasteners,
        "vrf_token": idx.vrf_token,
    }


def _deserialize_source_index(
    data: Dict[str, object],
    source_files: List[str],
    raw_bytes_by_fp: Dict[str, bytes],
) -> SourceIndex:
    idx = SourceIndex(source_files, _skip_build=True)
    idx.file_hashes = [(str(fp), str(h10)) for fp, h10 in data["file_hashes"]]  # type: ignore[index]
    idx.provenance_warnings = list(data["provenance_warnings"])  # type: ignore[arg-type]
    idx.excluded_circular = [str(x) for x in data["excluded_circular"]]  # type: ignore[attr-defined]
    idx.excluded_lessons = [str(x) for x in data["excluded_lessons"]]  # type: ignore[attr-defined]
    idx.excluded_nonauth = [str(x) for x in data["excluded_nonauth"]]  # type: ignore[attr-defined]
    idx.num_units = {(float(v), str(u)) for v, u in data["num_units"]}  # type: ignore[attr-defined]
    idx.entity_num_units = {
        str(k): {(float(v), str(u)) for v, u in s} for k, s in data["entity_num_units"].items()  # type: ignore[attr-defined]
    }
    idx.qualified_num_units = {(float(v), str(u), str(g)) for v, u, g in data["qualified_num_units"]}  # type: ignore[attr-defined]
    idx.entity_qualified_num_units = {
        str(k): {(float(v), str(u), str(g)) for v, u, g in s}
        for k, s in data["entity_qualified_num_units"].items()  # type: ignore[attr-defined]
    }
    idx.counted_entities = {(float(v), str(n)) for v, n in data["counted_entities"]}  # type: ignore[attr-defined]
    idx.entity_counted_entities = {
        str(k): {(float(v), str(n)) for v, n in s} for k, s in data["entity_counted_entities"].items()  # type: ignore[attr-defined]
    }
    idx.numbers_all = {float(v) for v in data["numbers_all"]}  # type: ignore[attr-defined]
    idx.entity_numbers_all = {str(k): {float(v) for v in s} for k, s in data["entity_numbers_all"].items()}  # type: ignore[attr-defined]
    idx.fasteners = {str(x) for x in data["fasteners"]}  # type: ignore[attr-defined]
    idx.entity_fasteners = {str(k): {str(x) for x in s} for k, s in data["entity_fasteners"].items()}  # type: ignore[attr-defined]
    idx.designators = {str(x) for x in data["designators"]}  # type: ignore[attr-defined]
    idx.entity_designators = {str(k): {str(x) for x in s} for k, s in data["entity_designators"].items()}  # type: ignore[attr-defined]
    idx.git_root_entities = {str(k): {str(x) for x in s} for k, s in data["git_root_entities"].items()}  # type: ignore[attr-defined]
    idx.has_git_roots = bool(data["has_git_roots"])
    idx._git_sha_cache = {}
    idx.source_basenames = {str(x) for x in data["source_basenames"]}  # type: ignore[attr-defined]
    idx.source_max_lines = {str(k): int(v) for k, v in data["source_max_lines"].items()}  # type: ignore[attr-defined]
    idx.source_dirs = {str(x) for x in data["source_dirs"]}  # type: ignore[attr-defined]
    idx.raw_blob = str(data["raw_blob"])
    idx.raw_blob_nocomma = str(data["raw_blob_nocomma"])
    idx.entity_raw_blobs = {str(k): str(v) for k, v in data["entity_raw_blobs"].items()}  # type: ignore[attr-defined]
    idx.entity_raw_blobs_nocomma = {str(k): str(v) for k, v in data["entity_raw_blobs_nocomma"].items()}  # type: ignore[attr-defined]
    idx.raw_lower_chunks = [idx.raw_blob]
    idx.entity_raw_chunks = {k: [v] for k, v in idx.entity_raw_blobs.items()}
    idx.dynamic_aliases = {str(k): str(v) for k, v in data["dynamic_aliases"].items()}  # type: ignore[attr-defined]
    idx.ambiguous_umbrellas = {str(k): {str(x) for x in s} for k, s in data["ambiguous_umbrellas"].items()}  # type: ignore[attr-defined]
    idx.lesson_ids = {str(x) for x in data["lesson_ids"]}  # type: ignore[attr-defined]
    idx.nonauth_active_hints = {(float(v), str(u)): str(h) for v, u, h in data["nonauth_active_hints"]}  # type: ignore[attr-defined]
    idx.nonauth_active_fasteners = {str(k): str(v) for k, v in data["nonauth_active_fasteners"].items()}  # type: ignore[attr-defined]
    idx.nonauth_tier5_hints = {(float(v), str(u)): str(h) for v, u, h in data["nonauth_tier5_hints"]}  # type: ignore[attr-defined]
    idx.nonauth_tier5_fasteners = {str(k): str(v) for k, v in data["nonauth_tier5_fasteners"].items()}  # type: ignore[attr-defined]
    idx.vrf_token = str(data["vrf_token"])

    h10_map = dict(idx.file_hashes)
    for fp in source_files:
        raw_b = raw_bytes_by_fp[fp]
        text = raw_b.decode("utf-8", errors="replace")
        h10 = h10_map.get(fp) or hashlib.sha256(raw_b).hexdigest()[:10]
        info = SourceFileInfo(fp, text, h10)
        _register_source_file_info(idx.file_infos, fp, info)
    return idx


def _source_index_cache_dir() -> str:
    base = os.environ.get("HOMUNCULUS_FASTPATH_CACHE_DIR", "").strip() or tempfile.gettempdir()
    uid = os.getuid() if hasattr(os, "getuid") else 0
    return os.path.join(base, f"homunculus_vrf_idx_v1_{uid}")


def load_or_build_source_index(
    source_files: List[str],
    excluded_circular: Optional[List[str]] = None,
    excluded_lessons: Optional[List[str]] = None,
    excluded_nonauth: Optional[List[str]] = None,
    *,
    use_cache: bool = True,
) -> SourceIndex:
    """Load a fail-closed pure-JSON `SourceIndex` cache entry or build and persist one cleanly (`0` `pickle`)."""
    excl_c = excluded_circular or []
    excl_l = excluded_lessons or []
    excl_n = excluded_nonauth or []
    if not use_cache or os.environ.get("HOMUNCULUS_DISABLE_FASTPATH", "").strip() == "1":
        return SourceIndex(source_files, excluded_circular=excl_c, excluded_lessons=excl_l, excluded_nonauth=excl_n)

    cache_key, raw_bytes_by_fp = _compute_source_index_cache_inputs(source_files, excl_c, excl_l, excl_n)
    cache_dir = _source_index_cache_dir()
    cache_file = os.path.join(cache_dir, f"idx_{cache_key[:24]}.json")

    try:
        if os.path.isfile(cache_file):
            with open(cache_file, "r", encoding="utf-8") as cf:
                cached_obj = json.load(cf)
            if (
                isinstance(cached_obj, dict)
                and cached_obj.get("schema") == "verify_claims_source_index_v1"
                and cached_obj.get("cache_key") == cache_key
            ):
                return _deserialize_source_index(cached_obj, source_files, raw_bytes_by_fp)
    except Exception:
        pass

    idx = SourceIndex(
        source_files,
        excluded_circular=excl_c,
        excluded_lessons=excl_l,
        excluded_nonauth=excl_n,
        _raw_bytes_by_fp=raw_bytes_by_fp,
    )
    if not idx.provenance_warnings:
        try:
            os.makedirs(cache_dir, mode=0o700, exist_ok=True)
            fd, tmp_p = tempfile.mkstemp(prefix=".vrf_idx_", suffix=".tmp", dir=cache_dir)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as tf:
                    json.dump(_serialize_source_index(idx, cache_key), tf, separators=(",", ":"))
                try:
                    os.chmod(tmp_p, 0o600)
                except OSError:
                    pass
                os.replace(tmp_p, cache_file)
            finally:
                if os.path.exists(tmp_p):
                    try:
                        os.unlink(tmp_p)
                    except OSError:
                        pass
        except OSError:
            pass
    return idx


DimVec = Tuple[int, int, int, int, int, int, int]
ZERO_DIM_VEC: DimVec = (0, 0, 0, 0, 0, 0, 0)
_DIM_AXIS_SYMBOLS: Tuple[str, ...] = ("L", "M", "T", "I", "Theta", "B", "Angle")

# Physical exponent vectors (L, M, T, I, Theta, DataBits, Angle) — R0-TM-06
DIM_NAME_TO_VEC: Dict[str, DimVec] = {
    "length": (1, 0, 0, 0, 0, 0, 0),
    "area": (2, 0, 0, 0, 0, 0, 0),
    "volume": (3, 0, 0, 0, 0, 0, 0),
    "mass": (0, 1, 0, 0, 0, 0, 0),
    "time": (0, 0, 1, 0, 0, 0, 0),
    "current": (0, 0, 0, 1, 0, 0, 0),
    "temperature": (0, 0, 0, 0, 1, 0, 0),
    "data": (0, 0, 0, 0, 0, 1, 0),
    "angle": (0, 0, 0, 0, 0, 0, 1),
    "speed": (1, 0, -1, 0, 0, 0, 0),
    "flow": (3, 0, -1, 0, 0, 0, 0),
    "frequency": (0, 0, -1, 0, 0, 0, 0),
    "force": (1, 1, -2, 0, 0, 0, 0),
    "pressure": (-1, 1, -2, 0, 0, 0, 0),
    "energy": (2, 1, -2, 0, 0, 0, 0),
    "torque": (2, 1, -2, 0, 0, 0, 0),
    "power": (2, 1, -3, 0, 0, 0, 0),
    "voltage": (2, 1, -3, -1, 0, 0, 0),
    "resistance": (2, 1, -3, -2, 0, 0, 0),
    "capacitance": (-2, -1, 4, 2, 0, 0, 0),
    "inductance": (2, 1, -2, -2, 0, 0, 0),
    "charge": (0, 0, 1, 1, 0, 0, 0),
    "data_rate": (0, 0, -1, 0, 0, 1, 0),
    "joule_thomson": (1, -1, 2, 0, 1, 0, 0),
}
VEC_TO_PRIMARY_DIM_NAME: Dict[DimVec, str] = {
    vec: name for name, vec in DIM_NAME_TO_VEC.items() if name != "torque"
}


def _dim_name_to_vec(dim_name: Optional[str]) -> DimVec:
    if not dim_name or dim_name in ("count", "ratio"):
        return ZERO_DIM_VEC
    if dim_name in DIM_NAME_TO_VEC:
        return DIM_NAME_TO_VEC[dim_name]
    raise ValueError(f"Unsupported physical dimension in arithmetic: {dim_name}")


def _format_dim_vec(vec: DimVec, hint_name: Optional[str] = None) -> Optional[str]:
    if vec == ZERO_DIM_VEC:
        return None
    if hint_name and DIM_NAME_TO_VEC.get(hint_name) == vec:
        return hint_name
    if vec in VEC_TO_PRIMARY_DIM_NAME:
        return VEC_TO_PRIMARY_DIM_NAME[vec]
    parts = [
        f"{sym}^{exp}" if exp != 1 else sym
        for sym, exp in zip(_DIM_AXIS_SYMBOLS, vec)
        if exp != 0
    ]
    return "*".join(parts)


def _safe_eval_arith_with_dim(
    node: ast.AST, unit_vars: Dict[str, Tuple[float, Optional[str]]]
) -> Tuple[float, DimVec, Optional[str]]:
    """Safely evaluate arithmetic (+, -, *, /, **) with 7-axis physical exponent vector propagation (R0-TM-06)."""
    if isinstance(node, ast.Expression):
        return _safe_eval_arith_with_dim(node.body, unit_vars)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return float(node.value), ZERO_DIM_VEC, None
    if isinstance(node, ast.Name):
        if node.id in unit_vars:
            val, d_name = unit_vars[node.id]
            norm_name = None if d_name in (None, "count", "ratio") else d_name
            return val, _dim_name_to_vec(norm_name), norm_name
        raise ValueError(f"Unknown variable: {node.id}")
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        v, vec, lbl = _safe_eval_arith_with_dim(node.operand, unit_vars)
        return (v if isinstance(node.op, ast.UAdd) else -v), vec, lbl
    if isinstance(node, ast.BinOp):
        v1, vec1, lbl1 = _safe_eval_arith_with_dim(node.left, unit_vars)
        v2, vec2, lbl2 = _safe_eval_arith_with_dim(node.right, unit_vars)
        if isinstance(node.op, (ast.Add, ast.Sub)):
            if vec1 != ZERO_DIM_VEC and vec2 != ZERO_DIM_VEC:
                if vec1 != vec2 or (
                    lbl1 in ("energy", "torque") and lbl2 in ("energy", "torque") and lbl1 != lbl2
                ):
                    raise ValueError(
                        f"Incompatible dimensions in {'addition' if isinstance(node.op, ast.Add) else 'subtraction'}: "
                        f"{_format_dim_vec(vec1, lbl1)} vs {_format_dim_vec(vec2, lbl2)}"
                    )
            out_vec = vec1 if vec1 != ZERO_DIM_VEC else vec2
            out_lbl = lbl1 or lbl2
            return (v1 + v2 if isinstance(node.op, ast.Add) else v1 - v2), out_vec, out_lbl
        if isinstance(node.op, ast.Mult):
            res_vec: DimVec = tuple(a + b for a, b in zip(vec1, vec2))  # type: ignore[assignment]
            return v1 * v2, res_vec, _format_dim_vec(res_vec)
        if isinstance(node.op, ast.Div):
            res_vec = tuple(a - b for a, b in zip(vec1, vec2))  # type: ignore[assignment]
            return v1 / v2, res_vec, _format_dim_vec(res_vec)
        if isinstance(node.op, ast.Pow):
            if vec2 != ZERO_DIM_VEC:
                raise ValueError("Exponents must be dimensionless scalars")
            scaled: List[int] = []
            for comp in vec1:
                prod = comp * v2
                if abs(prod - round(prod)) > 1e-6:
                    raise ValueError(f"Non-integer physical dimension exponent ({comp} * {v2})")
                scaled.append(int(round(prod)))
            pow_vec: DimVec = tuple(scaled)  # type: ignore[assignment]
            return v1 ** v2, pow_vec, _format_dim_vec(pow_vec)
    raise ValueError(f"Unsupported arithmetic node: {type(node).__name__}")


def verify_calc_marker(
    calc_body: str, idx: SourceIndex, require_source_operands: bool = True
) -> Tuple[bool, str, Optional[Tuple[float, str]], Optional[float]]:
    """
    Verify `[CALC: <lhs_expr> = <rhs_val><unit>]`:
      1. Every `<num><unit>` operand in `<lhs_expr>` must exist in `idx.num_units` (when require_source_operands=True).
      2. Every bare number in `<lhs_expr>` (excluding `** 2` / `** 3` formula exponents)
         must exist in `idx.numbers_all` (when require_source_operands=True).
      3. Pure arithmetic `<lhs_expr>` must equal `<rhs_val>` within rounding tolerance.
      4. Dimensional physics must hold: units must not suffer dimensional mismatch.
    Returns `(ok, tag, derived_num_unit_pair, derived_rhs_number)`.
    """
    if "=" not in calc_body:
        return False, "CALC_SYNTAX_ERROR", None, None
    lhs_raw, rhs_raw = calc_body.split("=", 1)

    unit_vars: Dict[str, Tuple[float, Optional[str]]] = {}
    lhs_expr = lhs_raw
    lhs_bare_scan = lhs_raw
    unit_matches = list(SINGLE_NUM_UNIT_RE.finditer(lhs_raw))

    for idx_i, m in enumerate(reversed(unit_matches)):
        n_str, sep, u_str = m.group(1), m.group(2), m.group(3)
        cu = canonicalize_unit(u_str, sep) or UNIT_ALIASES.get(re.sub(r"\s+", " ", u_str.lower().strip()))
        if not cu:
            continue
        val = parse_num(n_str)
        if require_source_operands:
            ok_op, _ = idx.has_num_unit(val, cu)
            if not ok_op:
                return False, f"CALC_UNBACKED_OPERAND({m.group(0).strip()})", None, None
        var_name = f"__u{idx_i}__"
        dim = UNIT_DIMENSIONS.get(cu)
        if dim == "count":
            dim = None
        unit_vars[var_name] = (val, dim)
        st, en = m.start(), m.end()
        lhs_expr = lhs_expr[:st] + var_name + lhs_expr[en:]

    for m in unit_matches:
        st, en = m.start(), m.end()
        lhs_bare_scan = lhs_bare_scan[:st] + (" " * (en - st)) + lhs_bare_scan[en:]

    lhs_bare_no_exp = re.sub(r"(?:\*\*|\^)\s*[234]\b", " ", lhs_bare_scan)
    if require_source_operands:
        for m_bare in re.finditer(r"(?<![A-Za-z0-9_.])[+-]?\d+(?:,\d{3})*(?:\.\d+)?(?![A-Za-z0-9_.])", lhs_bare_no_exp):
            bval = round(parse_num(m_bare.group(0)), 6)
            if bval not in idx.numbers_all:
                return False, f"CALC_UNBACKED_NUMBER({m_bare.group(0)})", None, None

    lhs_expr = re.sub(r"(?<=\d),(?=\d{3}\b)", "", lhs_expr)
    lhs_expr = lhs_expr.replace("×", "*").replace("^", "**")

    derived_pair: Optional[Tuple[float, str]] = None
    rhs_dim: Optional[str] = None
    m_rhs_unit = SINGLE_NUM_UNIT_RE.search(rhs_raw)
    if m_rhs_unit:
        rhs_val = parse_num(m_rhs_unit.group(1))
        rhs_cu = canonicalize_unit(m_rhs_unit.group(3), m_rhs_unit.group(2)) or UNIT_ALIASES.get(
            re.sub(r"\s+", " ", m_rhs_unit.group(3).lower().strip())
        )
        if rhs_cu:
            derived_pair = (round(rhs_val, 6), rhs_cu)
            rhs_dim = UNIT_DIMENSIONS.get(rhs_cu)
            if rhs_dim == "count":
                rhs_dim = None
    else:
        m_rhs = re.search(r"[+-]?\d+(?:,\d{3})*(?:\.\d+)?", rhs_raw)
        if not m_rhs:
            return False, "CALC_MISSING_RHS_VALUE", None, None
        rhs_val = parse_num(m_rhs.group(0))

    try:
        tree = ast.parse(lhs_expr.strip(), mode="eval")
        calc_val, calc_vec, calc_dim = _safe_eval_arith_with_dim(tree, unit_vars)
        rhs_vec = _dim_name_to_vec(rhs_dim)
    except Exception as exc:
        return False, f"CALC_EVAL_ERROR({exc})", None, None

    if rhs_dim is not None and calc_vec != ZERO_DIM_VEC and calc_vec != rhs_vec:
        return False, f"CALC_DIMENSIONAL_MISMATCH(lhs={_format_dim_vec(calc_vec, calc_dim)},rhs={rhs_dim})", None, None
    if rhs_dim is not None and calc_vec == ZERO_DIM_VEC and rhs_dim not in ("ratio", "count"):
        return False, f"CALC_DIMENSIONAL_MISMATCH(lhs=dimensionless,rhs={rhs_dim})", None, None
    if rhs_dim is None and calc_vec != ZERO_DIM_VEC:
        return False, f"CALC_DROPPED_UNIT(expected_dim={_format_dim_vec(calc_vec, calc_dim)})", None, None

    tol = max(0.015, abs(calc_val) * 0.005)
    if abs(calc_val - rhs_val) > tol:
        return False, f"CALC_MATH_MISMATCH(expected={calc_val:.4g},got={rhs_val})", None, None

    return True, "VERIFIED_CALC", derived_pair, round(rhs_val, 6)


_UUID_TX_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.IGNORECASE)


def _candidate_agy_brain_roots() -> List[str]:
    roots: List[str] = []
    env_dir = os.environ.get("HOMUNCULUS_TRANSCRIPT_DIR", "").strip()
    if env_dir:
        roots.append(os.path.expanduser(env_dir))
    for default_rel in (
        "~/.gemini/antigravity-cli/brain",
        "~/.gemini/antigravity/brain",
        "~/.gemini/antigravity-ide/brain",
    ):
        exp = os.path.expanduser(default_rel)
        if exp not in roots:
            roots.append(exp)
    return roots


def resolve_subagent_transcript_path(raw_path_or_id: str) -> Optional[str]:
    if not raw_path_or_id:
        return None
    cleaned = raw_path_or_id.strip()
    if cleaned.startswith("file://"):
        cleaned = cleaned[7:]
    candidate = os.path.realpath(os.path.expanduser(cleaned))
    if os.path.isfile(candidate):
        if candidate.endswith("transcript.jsonl"):
            sibling_full = os.path.join(os.path.dirname(candidate), "transcript_full.jsonl")
            if os.path.isfile(sibling_full) and os.path.getsize(sibling_full) > 0:
                return sibling_full
        return candidate
    if os.path.isdir(candidate):
        for rel_sub in (
            os.path.join(".system_generated", "logs", "transcript_full.jsonl"),
            os.path.join(".system_generated", "logs", "transcript.jsonl"),
            "transcript_full.jsonl",
            "transcript.jsonl",
        ):
            sub_p = os.path.join(candidate, rel_sub)
            if os.path.isfile(sub_p) and os.path.getsize(sub_p) > 0:
                return sub_p
    if _UUID_TX_RE.match(cleaned):
        brain_roots = _candidate_agy_brain_roots()
        for fname in ("transcript_full.jsonl", "transcript.jsonl"):
            for b_root in brain_roots:
                cand_f = os.path.join(b_root, cleaned, ".system_generated", "logs", fname)
                if os.path.isfile(cand_f) and os.path.getsize(cand_f) > 0:
                    return os.path.realpath(cand_f)
        claude_root = os.path.expanduser("~/.claude/projects")
        if os.path.isdir(claude_root):
            for dirpath, _, filenames in os.walk(claude_root):
                for fn in filenames:
                    if fn in (f"{cleaned}.jsonl", f"{cleaned}.json"):
                        return os.path.realpath(os.path.join(dirpath, fn))
    return None


def attest_subagent_transcript(transcript_path: str, target_text: str) -> List[str]:
    errors: List[str] = []
    resolved_tx = resolve_subagent_transcript_path(transcript_path)
    if not resolved_tx or not os.path.isfile(resolved_tx):
        return [f"Transcript file not found: {transcript_path}"]
    transcript_path = resolved_tx

    executed_commands: List[Tuple[str, int]] = []
    file_reads: Dict[str, List[Dict[str, object]]] = {}
    pending_tool_calls: List[Tuple[str, Dict[str, object]]] = []
    all_generic_tool_outputs: List[str] = []
    truncated_step_notices: List[str] = []

    with open(transcript_path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except Exception:
                continue

            trunc_fields = rec.get("truncated_fields")
            if isinstance(trunc_fields, list):
                clean_tf = [str(tf).strip() for tf in trunc_fields if str(tf).strip()]
                if clean_tf:
                    step_idx = rec.get("step_index", "?")
                    truncated_step_notices.append(f"step {step_idx} ({','.join(clean_tf)})")

            rtype = rec.get("type")
            if rtype == "PLANNER_RESPONSE":
                for tc in rec.get("tool_calls", []) or []:
                    raw_tname = str(
                        tc.get("name") or (tc.get("function") or {}).get("name") or ""
                    )
                    tname = raw_tname.replace("default_api:", "")
                    targs = (
                        tc.get("args")
                        or tc.get("arguments")
                        or (tc.get("function") or {}).get("arguments")
                        or {}
                    )
                    if isinstance(targs, str):
                        try:
                            targs = json.loads(targs)
                        except Exception:
                            targs = {}
                    pending_tool_calls.append((tname, targs))
            elif rtype == "assistant" and isinstance(rec.get("message"), dict):
                # Client-agnostic support for Claude Code JSONL transcripts
                for blk in rec["message"].get("content", []) or []:
                    if isinstance(blk, dict) and blk.get("type") == "tool_use":
                        raw_tname = str(blk.get("name") or "")
                        tname = "run_command" if raw_tname.lower() == "bash" else ("read_file" if raw_tname.lower() == "read" else raw_tname)
                        targs = blk.get("input") if isinstance(blk.get("input"), dict) else {}
                        pending_tool_calls.append((tname, targs))
            elif rtype in ("GENERIC", "user"):
                if rtype == "user" and isinstance(rec.get("message"), dict):
                    cnt_blocks = rec["message"].get("content") or []
                    if isinstance(cnt_blocks, list):
                        content = "\n".join(
                            str(b.get("content") or "")
                            for b in cnt_blocks
                            if isinstance(b, dict) and b.get("type") == "tool_result"
                        )
                    else:
                        content = str(cnt_blocks or "")
                else:
                    content = str(rec.get("content") or "")
                stripped_cnt = content.lstrip()
                is_system_injection = (
                    stripped_cnt.startswith("The following is a <SYSTEM_MESSAGE>")
                    or stripped_cnt.startswith("<SYSTEM_MESSAGE>")
                )
                if not is_system_injection:
                    all_generic_tool_outputs.append(content)
                if pending_tool_calls and not is_system_injection:
                    tname, targs = pending_tool_calls.pop(0)
                    if tname == "run_command":
                        cmd = str(targs.get("CommandLine") or targs.get("command") or "").strip('"\' ')
                        rc = -1
                        m_rc = re.search(r"(?:Command exited with code|Exit [Cc]ode:?)\s*(-?\d+)", content)
                        if m_rc:
                            rc = int(m_rc.group(1))
                        elif "Completed At:" in content and not re.search(
                            r"(?:^Error:|timed out|still running in the background)",
                            content,
                            re.IGNORECASE | re.MULTILINE,
                        ):
                            rc = 0
                        executed_commands.append((cmd, rc))
                    elif tname in ("view_file", "read_file"):
                        raw_p = str(
                            targs.get("AbsolutePath")
                            or targs.get("Path")
                            or targs.get("FilePath")
                            or targs.get("file_path")
                            or ""
                        ).strip('"\' ')
                        if raw_p:
                            if raw_p.lower().endswith(("_lessons_archive.md", "engineering_principles_archive.md")):
                                st_a = targs.get("StartLine")
                                en_a = targs.get("EndLine")
                                try:
                                    ok_win = (st_a is not None and en_a is not None and 0 <= (int(en_a) - int(st_a)) <= 30)
                                except (TypeError, ValueError):
                                    ok_win = False
                                if not ok_win:
                                    errors.append(
                                        f"ARCHIVE_RAW_DUMP_DETECTED: Unwindowed or >30-line read_file on '{os.path.basename(raw_p)}' "
                                        "is prohibited; use `sync_memory.py --lesson-id <ID>`."
                                    )
                            p = os.path.realpath(os.path.expanduser(raw_p))
                            total_lines = None
                            shown_start = 1
                            shown_end = None

                            m_tot = re.search(r"Total Lines:\s*(\d+)", content)
                            if m_tot:
                                total_lines = int(m_tot.group(1))
                            m_show1 = re.search(r"Showing lines\s*(\d+)\s*to\s*(\d+)", content, re.I)
                            if m_show1:
                                shown_start = int(m_show1.group(1))
                                shown_end = int(m_show1.group(2))

                            m_show2 = re.search(r"Showing lines\s*(\d+)-(\d+)\s*of\s*(\d+)", content, re.I)
                            if m_show2:
                                shown_start = int(m_show2.group(1))
                                shown_end = int(m_show2.group(2))
                                total_lines = int(m_show2.group(3))

                            explicit_end = targs.get("EndLine") is not None
                            explicit_start = targs.get("StartLine") is not None
                            has_offset = bool(targs.get("ContentOffset") or targs.get("ByteOffset"))

                            is_truncated = False
                            if ("Content truncated:" in content) or ("Partial read" in content) or ("46080-byte limit" in content):
                                is_truncated = True
                            elif not explicit_end and total_lines is not None and shown_end is not None and shown_end < total_lines:
                                is_truncated = True

                            if p not in file_reads:
                                file_reads[p] = []
                            file_reads[p].append({
                                "is_truncated": is_truncated,
                                "has_offset": has_offset,
                                "shown_end": shown_end,
                                "total_lines": total_lines,
                                "start_line": int(targs["StartLine"]) if explicit_start else 1,
                            })

    if truncated_step_notices:
        preview_steps = ", ".join(truncated_step_notices[:5])
        if len(truncated_step_notices) > 5:
            preview_steps += f", ... (+{len(truncated_step_notices) - 5} more)"
        errors.append(
            f"[TRUNCATED_TRANSCRIPT_FIELD] Compact transcript '{os.path.basename(transcript_path)}' contains truncated step field(s) "
            f"without complete transcript_full.jsonl ({preview_steps}); cannot safely attest oracle execution or read completeness."
        )

    unpaged_truncated = []
    for p, reads in file_reads.items():
        for i, r in enumerate(reads):
            if r["is_truncated"]:
                resolved = False
                cur_end = r.get("shown_end")
                for j in range(i + 1, len(reads)):
                    sub = reads[j]
                    if sub.get("has_offset"):
                        resolved = True
                        break
                    if cur_end is not None:
                        if sub.get("start_line", 1) >= cur_end or (sub.get("shown_end") and sub["shown_end"] > cur_end):
                            resolved = True
                            break
                    elif sub.get("start_line", 1) > 1:
                        resolved = True
                        break
                if not resolved:
                    unpaged_truncated.append(p)
                    break

    if unpaged_truncated:
        errors.append(
            f"UNATTESTED_TRUNCATED_READ: Transcript contains unpaged truncated file reads on: {', '.join(sorted(unpaged_truncated))}"
        )

    for m_oracles in re.finditer(r"Oracles:\s*([^\n|]+)", target_text):
        raw_oracles = m_oracles.group(1).strip()
        if raw_oracles.lower().strip("` ") not in ("n/a", "none", "nil", "-", ""):
            for chunk in raw_oracles.split(","):
                chunk = chunk.strip()
                if "->" in chunk:
                    claimed_cmd = chunk.split("->")[0].strip().strip('"\' ')
                    matching = [rc for c, rc in executed_commands if claimed_cmd in c or c in claimed_cmd]
                    if not matching:
                        errors.append(f"UNATTESTED_ORACLE_COMMAND: '{claimed_cmd}' not found in transcript")
                    elif all(rc != 0 for rc in matching):
                        errors.append(f"FAILED_ORACLE_COMMAND: Claimed oracle command '{claimed_cmd}' exited with non-zero exit code")

    for m_cli in re.finditer(r"\[CLI TELEMETRY\][^\n]*?\(([^)\n]+->[^)\n]+)\)", target_text):
        chunk = m_cli.group(1).strip()
        claimed_cmd = chunk.split("->")[0].strip().strip('"\' ')
        matching = [rc for c, rc in executed_commands if claimed_cmd in c or c in claimed_cmd]
        if not matching:
            errors.append(f"UNATTESTED_ORACLE_COMMAND: '{claimed_cmd}' not found in transcript")
        elif all(rc != 0 for rc in matching):
            errors.append(f"FAILED_ORACLE_COMMAND: Claimed oracle command '{claimed_cmd}' exited with non-zero exit code")

    all_tool_content_blob = "\n".join(all_generic_tool_outputs)
    packet_re = re.compile(r"===\s*Subagent Evidence Packet.*?===(.*?)(?=(?:===\s*Subagent Evidence Packet|\Z))", re.DOTALL | re.IGNORECASE)
    for pm in packet_re.finditer(target_text):
        pkt_text = pm.group(1)
        for vrf_m in re.finditer(r"\bVRF-[0-9a-f]{12}\b", pkt_text, re.IGNORECASE):
            vrf_tok = vrf_m.group(0).upper()
            if vrf_tok not in all_tool_content_blob.upper():
                errors.append(f"UNATTESTED_RECEIPT_TOKEN: Claimed receipt '{vrf_tok}' was not found in any transcript tool output")
        for sha_m in re.finditer(r"(?:inventory_sha256|inventory_sha|receipt):\s*([0-9a-f]{64})\b", pkt_text, re.IGNORECASE):
            sha_tok = sha_m.group(1).lower()
            if sha_tok not in all_tool_content_blob.lower():
                errors.append(f"UNATTESTED_RECEIPT_TOKEN: Claimed inventory receipt '{sha_tok}' was not found in any transcript tool output")

    return errors


_SAFETY_LOCTITE_RE = re.compile(r"\b(loctite(?:\s+\d+[a-z]*)?|threadlocker)\b", re.I)
_SAFETY_INCOMPAT_PLASTIC_RE = re.compile(
    r"\b(abs|asa|pc|polycarbonate|acrylic|pmma|printed\s+(?:parts?|plastic|components?|threads?))\b",
    re.I,
)
_SAFETY_RED_TL_RE = re.compile(r"\b(red\s+threadlocker|loctite\s*(?:262|271|272|277|290))\b", re.I)
_SAFETY_PLASTIC_RE = re.compile(r"\b(abs|asa|pc|polycarbonate|printed\s+plastic)\b", re.I)
_SAFETY_TORQUE_VERB_RE = re.compile(r"\b(torque|tighten)\b", re.I)
_SAFETY_METAL_TORQUE_RE = re.compile(
    r"\b(metal\s+specs?|1\.[0-5]\s*nm|1\.2\s*nm|3\.[0-9]\s*nm|4\.[0-5]\s*nm)\b",
    re.I,
)
_SAFETY_NEGATION_RE = re.compile(
    r"\b(never|do not|don't|not|avoid|incompatible|prohibit\w*|forbid\w*|disallow\w*|block\w*|prevent\w*|"
    r"reject\w*|restrict\w*|precaution\w*|safeguard\w*|ban(?:s|ned|ning)?|isolat\w*|hazard\w*|danger\w*|"
    r"caution|warning|keep\s+away|destroy\w*|fail\w*|crack\w*|attack\w*|damag\w*|craz\w*|delaminat\w*)\b",
    re.I,
)


def audit_target(
    target_text: str,
    idx: SourceIndex,
    target_dir: Optional[str] = None,
    default_entity: Optional[str] = None,
) -> Dict[str, object]:
    is_standard_doc = bool(
        re.search(
            r"^type:\s*(?:standard|command-reference|architecture-diagram|project-companion)\b",
            target_text[:500],
            re.IGNORECASE | re.MULTILINE,
        )
    )
    cleaned_lines = strip_non_claim_regions(target_text)
    supported: List[Dict[str, object]] = []
    unbacked: List[Dict[str, object]] = []
    tbd_offenders: List[Dict[str, object]] = []
    derived_num_units: Set[Tuple[float, str]] = set()
    derived_numbers: Set[float] = set()

    # 1. Parse Subagent Evidence Packets for Missing Anchors & Absent Sources
    packet_pattern = re.compile(
        r"===\s*Subagent Evidence Packet.*?===(.*?)(?=(?:===\s*Subagent Evidence Packet|\Z))",
        re.DOTALL | re.IGNORECASE,
    )
    for pm in packet_pattern.finditer(target_text):
        pkt_text = pm.group(1)
        pkt_offset = pm.start(1)
        bullet_re = re.compile(
            r"^[ \t]*-[ \t]+(\[(?:VERIFIED FACT|CAD TELEMETRY|CLI TELEMETRY|SPATIAL / DFM ADVISORY|TBD|CONFLICT)[^\]]*\].*?)(?=(?:^[ \t]*-[ \t]+\[|\Z))",
            re.MULTILINE | re.DOTALL,
        )
        for bm in bullet_re.finditer(pkt_text):
            b_chunk = bm.group(1)
            b_line = target_text[: pkt_offset + bm.start()].count("\n") + 1
            first_line = b_chunk.splitlines()[0].strip()

            is_fact_or_cad = bool(re.match(r"^\[(?:VERIFIED FACT|CAD TELEMETRY)\]", first_line, re.IGNORECASE))
            if is_fact_or_cad:
                has_source = bool(re.search(r"(?:Source:\s*|[\(\[][A-Za-z0-9_./-]+#(?:L)?\d+)", b_chunk, re.IGNORECASE))
                has_anchor = bool(re.search(r"Anchor:\s*\n\s*```", b_chunk, re.IGNORECASE))
                if not (has_source and has_anchor):
                    unbacked.append({
                        "line": b_line,
                        "type": "MISSING_EVIDENCE_ANCHOR",
                        "claim": f"{first_line} inside Evidence Packet missing Source: and Anchor: hunk",
                    })

            if re.match(r"^\[TBD", first_line, re.IGNORECASE):
                m_abs = re.search(r"Source:\s*([A-Za-z0-9_./-]+)\s*(?:\(ABSENT\)|\[ABSENT\])", b_chunk, re.IGNORECASE)
                if m_abs:
                    abs_path = m_abs.group(1)
                    info = idx.get_file_info(abs_path)
                    if not info:
                        unbacked.append({
                            "line": b_line,
                            "type": "ANCHOR_SOURCE_NOT_FOUND",
                            "claim": f"Cited absent source file `{abs_path}` not found in --sources",
                        })
                    else:
                        m_anc_abs = re.search(r"Anchor:\s*(?:`?\[ABSENT_IN_SOURCE\]`?|ABSENT_IN_SOURCE)", b_chunk, re.IGNORECASE)
                        if m_anc_abs:
                            supported.append({
                                "line": b_line,
                                "type": "VERIFIED_ABSENT_SOURCE",
                                "claim": f"`{abs_path}` (ABSENT)",
                            })
                        else:
                            unbacked.append({
                                "line": b_line,
                                "type": "MISSING_EVIDENCE_ANCHOR",
                                "claim": f"Missing Anchor: [ABSENT_IN_SOURCE] for absent source `{abs_path}`",
                            })

    # 2. Anchor Hunk Verification pass & Local Claim-to-Anchor Token Binding
    is_study_brief = bool(
        re.search(
            r"^(?:type:\s*['\"]?study-brief\b|status:\s*['\"]?(?:UNPROMOTED_STUDY_BRIEF|PROMOTED_ENGINEERING_BRIEF)\b)",
            target_text[:800],
            re.IGNORECASE | re.MULTILINE,
        )
    )
    declared_ext_refs: Set[str] = set()
    if is_study_brief and target_text.startswith("---"):
        _fm_ext_m = re.match(r"\A---\s*\n(.*?)\n---", target_text, flags=re.DOTALL)
        if _fm_ext_m:
            _fm_blk = _fm_ext_m.group(1)
            _m_inl = re.search(r"^external_references\s*:\s*\[(.*?)\]", _fm_blk, flags=re.MULTILINE | re.IGNORECASE)
            if _m_inl:
                for _rtok in _m_inl.group(1).split(","):
                    _rc = _rtok.strip().strip("'\"")
                    if _rc:
                        declared_ext_refs.add(_rc.upper())
            for _m_id in re.finditer(r"^\s*-\s*(?:id:\s*)?['\"]?([A-Za-z0-9._-]+)['\"]?", _fm_blk, flags=re.MULTILINE):
                declared_ext_refs.add(_m_id.group(1).upper())
    anchor_hunk_entities: Dict[int, Set[str]] = {}
    verified_anchor_hunk_lines: Set[int] = set()
    anchor_re = re.compile(
        r"(?:(?:Source:\s*`?|[\(\[]`?)(?P<path>[A-Za-z0-9_./-]+(?:\.[A-Za-z0-9]+)?)(?:#L|:)(?P<start>\d+)(?:[-–—](?:L)?(?P<end>\d+))?`?[\)\]]?)"
        r"[^\n]*\n\s*Anchor:\s*\n\s*```[^\n]*\n(?P<hunk>.*?\n)\s*```",
        re.DOTALL | re.IGNORECASE,
    )
    for am in anchor_re.finditer(target_text):
        anc_line_no = target_text[: am.start()].count("\n") + 1
        c_path = am.group("path")
        c_st = int(am.group("start"))
        c_en = int(am.group("end")) if am.group("end") else c_st
        c_hunk = am.group("hunk")
        info = idx.get_file_info(c_path)
        if not info:
            unbacked.append({"line": anc_line_no, "type": "ANCHOR_SOURCE_NOT_FOUND", "claim": f"Cited anchor file `{c_path}` not found in --sources"})
            continue
        if c_st > c_en:
            unbacked.append({"line": anc_line_no, "type": "INVERTED_LINE_RANGE", "claim": f"`{c_path}#L{c_st}-L{c_en}` (start {c_st} > end {c_en})"})
            continue
        if c_st < 1 or c_en > info.line_count:
            unbacked.append({"line": anc_line_no, "type": "ANCHOR_LINE_OUT_OF_BOUNDS", "claim": f"`{c_path}#L{c_st}-L{c_en}` exceeds file length ({info.line_count} lines)"})
            continue
        if info.frontmatter_range and (
            (c_st >= info.frontmatter_range[0] and c_st <= info.frontmatter_range[1])
            or (c_en >= info.frontmatter_range[0] and c_en <= info.frontmatter_range[1])
        ):
            unbacked.append({"line": anc_line_no, "type": "FRONTMATTER_CITATION_BLOCKED", "claim": f"Anchor `{c_path}#L{c_st}-L{c_en}` cites YAML frontmatter"})
            continue
        in_quarantine = False
        for q_st, q_en, q_title in info.quarantined_ranges:
            if not (c_en < q_st or c_st > q_en):
                unbacked.append({"line": anc_line_no, "type": "QUARANTINED_ZONE_CITATION", "claim": f"Anchor `{c_path}#L{c_st}-L{c_en}` cites quarantined zone '{q_title}'"})
                in_quarantine = True
                break
        if in_quarantine:
            continue
        preceding_text = target_text[: am.start()]
        pre_lines = preceding_text.splitlines()
        claim_lines = []
        for l in reversed(pre_lines):
            l_str = l.strip()
            if not l_str:
                if claim_lines:
                    break
                continue
            claim_lines.append(l_str)
            if l_str.startswith("- ") or l_str.startswith("* ") or re.match(r"^\d+\.", l_str):
                break
        claim_lines.reverse()
        claim_text = " ".join(claim_lines)
        warn_err = info.check_warning_context(c_st, c_en, claim_text + " " + c_hunk + " " + target_text[am.start():am.end()])
        if warn_err:
            unbacked.append({"line": anc_line_no, "type": "WARNING_CONTEXT_CITATION", "claim": f"Anchor `{c_path}#L{c_st}-L{c_en}`: {warn_err}"})
            continue
        disk_slice = info.lines[c_st - 1 : c_en]
        norm_disk = "\n".join(re.sub(r"\s+", " ", l).strip() for l in disk_slice if l.strip())
        norm_hunk = "\n".join(re.sub(r"\s+", " ", l).strip() for l in c_hunk.splitlines() if l.strip())
        if norm_disk != norm_hunk:
            unbacked.append({"line": anc_line_no, "type": "DOCTORED_ANCHOR_MISMATCH", "claim": f"Anchor hunk does not match actual disk slice in `{c_path}#L{c_st}-L{c_en}`"})
        else:

            claim_fasteners = [m.group(1) for m in METRIC_FASTENER_RE.finditer(claim_text)]
            claim_designators = []
            for m in DESIGNATOR_RE.finditer(claim_text):
                tok = m.group(1)
                if len(tok) >= 2 and tok.upper() not in ("OD", "ID", "PTFE", "CAD", "ABS", "ASA", "PC", "TPU"):
                    claim_designators.append(tok)
            claim_num_units = []
            for m in SINGLE_NUM_UNIT_RE.finditer(claim_text):
                v = parse_num(m.group(1))
                cu = canonicalize_unit(m.group(3), m.group(2))
                if cu:
                    claim_num_units.append((round(v, 6), cu, m.group(0).strip()))
            claim_backticks = []
            for m in BACKTICK_RE.finditer(claim_text):
                lit = m.group(1).strip()
                if (
                    not lit
                    or "#L" in lit
                    or re.search(r"\.[a-zA-Z0-9]{1,5}$", lit)
                    or lit.startswith("[TBD")
                    or re.match(
                        r"^\[(?:VERIFIED FACT|CAD TELEMETRY|CLI TELEMETRY|CONTEXT ANALOGY|SPATIAL / DFM ADVISORY|CONFLICT)\]$",
                        lit,
                        re.IGNORECASE,
                    )
                    or lit.startswith("http")
                    or not re.search(r"[A-Za-z0-9]", lit)
                ):
                    continue
                claim_backticks.append(lit)

            bound_scope_lines = info.lines if is_study_brief else disk_slice
            disk_slice_text = " ".join(bound_scope_lines) + " " + os.path.basename(c_path)
            disk_slice_low = disk_slice_text.lower()
            unbound_tokens = []

            for f in claim_fasteners:
                nf = normalize_fastener(f)
                if nf not in disk_slice_low.replace("×", "x") and f.lower() not in disk_slice_low:
                    unbound_tokens.append(f)

            for d in claim_designators:
                nd = normalize_designator(d)
                pat_d = rf"(?<![a-z0-9]){re.escape(nd)}(?![a-z0-9])"
                if not re.search(pat_d, disk_slice_low):
                    unbound_tokens.append(d)

            for v, cu, orig_str in claim_num_units:
                num_pat = rf"(?<![a-z0-9]){re.escape(f'{v:g}')}(?![a-z0-9])"
                found_unit = False
                if orig_str.lower() in disk_slice_low:
                    found_unit = True
                elif re.search(num_pat, disk_slice_text):
                    u_pats = [re.escape(cu)]
                    for u_raw, u_can in UNIT_ALIASES.items():
                        if u_can == cu:
                            u_pats.append(re.escape(u_raw))
                    unit_rx = rf"(?:^|[^a-z0-9])(?:{'|'.join(set(u_pats))})(?:$|[^a-z0-9])"
                    if re.search(unit_rx, disk_slice_low):
                        found_unit = True
                if not found_unit:
                    unbound_tokens.append(orig_str)

            for btok in claim_backticks:
                btok_low = btok.lower().strip("`'\"")
                if re.match(r"^\d+x?$", btok_low):
                    pat_b = rf"(?<![a-z0-9_]){re.escape(btok_low.rstrip('x'))}x?(?![a-z0-9_])"
                else:
                    pat_b = rf"(?<![a-z0-9_]){re.escape(btok_low)}(?![a-z0-9_])"
                if not re.search(pat_b, disk_slice_low):
                    unbound_tokens.append(f"`{btok}`")

            if unbound_tokens:
                unbacked.append({
                    "line": anc_line_no,
                    "type": "ANCHOR_CLAIM_UNBOUND",
                    "claim": f"Token(s) {', '.join(unbound_tokens)} claimed in bullet not found in disk slice `{c_path}#L{c_st}-L{c_en}`",
                })
            else:
                supported.append({"line": anc_line_no, "type": "VERIFIED_ANCHOR_HUNK", "claim": f"`{c_path}#L{c_st}-L{c_en}`"})
                hunk_start_ln = target_text[: am.start("hunk")].count("\n") + 1
                hunk_end_ln = target_text[: am.end("hunk")].count("\n") + 1
                for h_ln in range(hunk_start_ln, hunk_end_ln + 1):
                    verified_anchor_hunk_lines.add(h_ln)
                    if info.entity != "*":
                        anchor_hunk_entities[h_ln] = {info.entity}

    current_heading_entities: Optional[Set[str]] = None
    current_heading_level: int = 0
    in_evidence_packet = False
    in_theory_zone = False
    idx_known_entities: Set[str] = (
        set(idx.entity_num_units.keys())
        | set(idx.entity_fasteners.keys())
        | set(idx.entity_designators.keys())
        | set(idx.entity_raw_chunks.keys())
    ) - {"*"}
    default_active_entities: Optional[Set[str]] = None
    ambiguous_umbrella_projects: Optional[Set[str]] = None
    raw_def_ent = (default_entity or "").strip().strip("'\"")
    fm_proj_raw = ""
    fm_ent_raw = ""
    if target_text.startswith("---"):
        fm_m = re.match(r"\A---\s*\n(.*?)\n---", target_text, flags=re.DOTALL)
        if fm_m:
            fm_p = re.search(r"^(?:project|parent_note)\s*:\s*(.+)$", fm_m.group(1), flags=re.MULTILINE | re.I)
            fm_e = re.search(r"^entity\s*:\s*(.+)$", fm_m.group(1), flags=re.MULTILINE | re.I)
            if fm_p:
                fm_proj_raw = fm_p.group(1).strip().strip("'\"")
            if fm_e:
                fm_ent_raw = fm_e.group(1).strip().strip("'\"")

    def _resolve_candidate_entities(cand_raw: str) -> Optional[Set[str]]:
        if not cand_raw:
            return None
        det_c = detect_entities_in_text(cand_raw, idx_known_entities, extra_aliases=idx.dynamic_aliases)
        if det_c:
            return det_c
        norm_c = cand_raw.lower().replace("-", "_").replace(" ", "_")
        canon_c = (
            idx.dynamic_aliases.get(norm_c)
            or idx.dynamic_aliases.get(norm_c.replace("_", ""))
            or ENTITY_ALIASES.get(norm_c, _canonicalize_entity_token(norm_c))
        )
        if canon_c in idx_known_entities:
            return {canon_c}
        return None

    for cand in (raw_def_ent, fm_proj_raw, fm_ent_raw):
        resolved_def = _resolve_candidate_entities(cand)
        if resolved_def:
            default_active_entities = resolved_def
            break
    if default_active_entities is None:
        for cand in (raw_def_ent, fm_ent_raw):
            if not cand:
                continue
            norm_u = cand.lower().replace("-", "_").replace(" ", "_")
            umb = idx.ambiguous_umbrellas.get(norm_u) or idx.ambiguous_umbrellas.get(norm_u.replace("_", ""))
            if umb:
                ambiguous_umbrella_projects = umb
                raw_def_ent = cand
                break

    def _is_speculative_tbd(tbd_text: str, ent_scope: Optional[Set[str]]) -> bool:
        if re.search(r"\bCONFLICT\b", tbd_text, re.IGNORECASE) or INERT_META_TBD_RE.match(tbd_text):
            return False
        if re.search(
            r"\b(?:recommend\w*|typically|usually|suggest\w*|advis\w*|standard\s+is|ideally|default\s+to|approx\w*|around\s+\d|e\.g\.\s*\d|likely|probabl\w*|assum\w*|estimat\w*|nominal\w*)\b",
            tbd_text,
            re.IGNORECASE,
        ):
            return True
        for m_s in SHORE_RE.finditer(tbd_text):
            if not idx.has_shore(m_s.group(0)):
                return True
        for m_f in METRIC_FASTENER_RE.finditer(tbd_text):
            if not idx.has_fastener(m_f.group(1), entities=ent_scope)[0]:
                return True
        for m_r in RANGE_NUM_UNIT_RE.finditer(tbd_text):
            n1, u1, n2, u2 = m_r.group(1), m_r.group(2), m_r.group(3), m_r.group(4)
            cu2 = canonicalize_unit(u2, " ")
            cu1 = canonicalize_unit(u1, " ") if u1 else cu2
            if (cu1 and not idx.has_num_unit(parse_num(n1), cu1, entities=ent_scope)[0]) or (
                cu2 and not idx.has_num_unit(parse_num(n2), cu2, entities=ent_scope)[0]
            ):
                return True
        for m_u in SINGLE_NUM_UNIT_RE.finditer(tbd_text):
            cu = canonicalize_unit(m_u.group(3), m_u.group(2))
            if cu and not idx.has_num_unit(parse_num(m_u.group(1)), cu, entities=ent_scope)[0]:
                return True
        return False

    for line_no, ln, tbds in cleaned_lines:
        line_sup_start = len(supported)
        if "=== Subagent Evidence Packet" in ln:
            in_evidence_packet = True
        elif ln.strip().startswith("==="):
            in_evidence_packet = False

        hm = HEADING_LEVEL_RE.match(ln.strip())
        if hm:
            h_lvl = len(hm.group(1))
            h_ents = detect_entities_in_text(ln, idx_known_entities, extra_aliases=idx.dynamic_aliases)
            if h_ents:
                current_heading_entities = h_ents
                current_heading_level = h_lvl
            elif h_lvl <= current_heading_level or h_lvl <= 2:
                current_heading_entities = None
                current_heading_level = 0

        line_entities = detect_entities_in_text(ln, idx_known_entities, extra_aliases=idx.dynamic_aliases)
        if is_standard_doc and not in_evidence_packet:
            active_entities = None
        else:
            if line_entities:
                active_entities = line_entities
            elif line_no in anchor_hunk_entities:
                active_entities = anchor_hunk_entities[line_no]
            elif current_heading_entities:
                active_entities = current_heading_entities
            elif default_active_entities:
                active_entities = default_active_entities
            else:
                active_entities = None
        active_ent = sorted(active_entities)[0] if active_entities else None

        if line_no not in verified_anchor_hunk_lines:
            for t in tbds:
                tbd_offenders.append({"line": line_no, "marker": t})
                if _is_speculative_tbd(t, active_entities):
                    unbacked.append(
                        {
                            "line": line_no,
                            "type": "TBD_SPECULATIVE_GUESS",
                            "claim": t,
                        }
                    )
        if not ln.strip():
            continue

        line_has_valid_ext_science = False
        if is_study_brief:
            if re.search(r"<!--\s*FIRST-PRINCIPLES-THEORY:START\s*-->", ln, re.IGNORECASE):
                in_theory_zone = True
                continue
            if re.search(r"<!--\s*FIRST-PRINCIPLES-THEORY:END\s*-->", ln, re.IGNORECASE):
                in_theory_zone = False
                continue
            ext_ref_hits = [m_er.group(1).strip() for m_er in re.finditer(r"\[EXTERNAL-REF:\s*([A-Za-z0-9._-]+)\s*\]", ln, re.IGNORECASE)]
            if ext_ref_hits and not in_theory_zone:
                undeclared = [r_id for r_id in ext_ref_hits if r_id.upper() not in declared_ext_refs]
                for bad_id in undeclared:
                    unbacked.append({
                        "line": line_no,
                        "type": "UNDECLARED_EXTERNAL_REF_ID",
                        "claim": f"[EXTERNAL-REF: {bad_id}] is not declared in YAML frontmatter `external_references`",
                    })
                if not undeclared and re.search(r"\[EXTERNAL\s+SCIENCE\]", ln, re.IGNORECASE):
                    line_has_valid_ext_science = True
            ln = re.sub(
                r"`?\[(?:EXTERNAL-REF:\s*[A-Za-z0-9._-]+|EXTERNAL\s+SCIENCE|MEMORY\s+GUARDRAIL:\s*[A-Za-z0-9._-]+)\]`?",
                " ",
                ln,
                flags=re.IGNORECASE,
            )

        # Polarity / Safety Inversion Check (fast substring pre-filter + lazy negation check)
        ln_low = ln.lower()
        has_loctite = (
            ("loctite" in ln_low or "threadlocker" in ln_low)
            and bool(_SAFETY_LOCTITE_RE.search(ln))
        )
        has_incompatible_plastic = (
            bool(_SAFETY_INCOMPAT_PLASTIC_RE.search(ln)) if has_loctite else False
        )
        has_red_threadlocker = (
            ("loctite" in ln_low or "threadlocker" in ln_low)
            and bool(_SAFETY_RED_TL_RE.search(ln))
        )
        has_metal_torque = (
            ("torque" in ln_low or "tighten" in ln_low)
            and bool(_SAFETY_TORQUE_VERB_RE.search(ln))
            and bool(_SAFETY_METAL_TORQUE_RE.search(ln))
        )
        has_plastic = (
            bool(_SAFETY_PLASTIC_RE.search(ln)) if has_metal_torque else False
        )
        if (has_loctite and has_incompatible_plastic) or has_red_threadlocker or (has_plastic and has_metal_torque):
            has_negation = bool(_SAFETY_NEGATION_RE.search(ln))
            if has_loctite and has_incompatible_plastic and not has_negation:
                unbacked.append({
                    "line": line_no,
                    "type": "SAFETY_POLARITY_INVERSION",
                    "claim": f"Prohibited application of anaerobic threadlocker onto printed polymer ({ln.strip()})",
                })
            elif has_red_threadlocker and not has_negation:
                unbacked.append({
                    "line": line_no,
                    "type": "SAFETY_POLARITY_INVERSION",
                    "claim": f"Prohibited application of high-strength / red threadlocker ({ln.strip()})",
                })
            elif has_plastic and has_metal_torque and not has_negation:
                unbacked.append({
                    "line": line_no,
                    "type": "SAFETY_POLARITY_INVERSION",
                    "claim": f"Prohibited torquing fasteners into printed polymer to metal specs ({ln.strip()})",
                })

        # 0. Deterministic Arithmetic Calculations (`[CALC: 120W / 24V = 5.0A]`)
        calc_spans: List[Tuple[int, int]] = []
        for m in CALC_MARKER_RE.finditer(ln):
            calc_spans.append(m.span())
            raw_calc = m.group(1).strip()
            if (not re.search(r"\d", raw_calc) and (raw_calc in ("...", "…") or "<" in raw_calc or "…" in raw_calc or "..." in raw_calc)) or (
                is_standard_doc and (raw_calc in ("...", "…") or "<" in raw_calc or "…" in raw_calc or "..." in raw_calc)
            ):
                continue
            ok, tag, d_pair, d_num = verify_calc_marker(
                raw_calc, idx, require_source_operands=not (in_theory_zone or line_has_valid_ext_science)
            )
            if ok and not in_theory_zone:
                if d_pair is not None:
                    derived_num_units.add(d_pair)
                if d_num is not None:
                    derived_numbers.add(d_num)
            rec = {"line": line_no, "type": tag, "claim": m.group(0)}
            (supported if ok else unbacked).append(rec)
        if calc_spans:
            chars = list(ln)
            for st, en in calc_spans:
                for i in range(st, en):
                    chars[i] = " "
            ln = "".join(chars)

        if in_theory_zone or line_has_valid_ext_science:
            continue

        # 1. Backticked Identifiers (`*.stl`, `*.cfg`, `PF7`, `D33:I34`, etc.)
        id_backtick_spans: List[Tuple[int, int]] = []
        unquoted_chars = list(ln)
        for m in BACKTICK_RE.finditer(ln):
            lit = m.group(1).strip()
            if (
                not lit
                or lit.startswith("[TBD")
                or re.match(
                    r"^\[(?:VERIFIED FACT|CAD TELEMETRY|CLI TELEMETRY|CONTEXT ANALOGY|SPATIAL / DFM ADVISORY|CONFLICT)\]$",
                    lit,
                    re.IGNORECASE,
                )
                or not re.search(r"[A-Za-z0-9]", lit)
            ):
                id_backtick_spans.append(m.span())
                continue
            if (lit.startswith('"') and lit.endswith('"')) or (lit.startswith("'") and lit.endswith("'")):
                id_backtick_spans.append(m.span())
                continue

            # Backticked bare counts (`578x`, `437`, `73,893`) or all-digit git commit SHAs (`2706629`)
            m_cnt = re.match(r"^([+-]?\d+(?:,\d{3})*(?:\.\d+)?)x?$", lit, re.IGNORECASE)
            if m_cnt:
                id_backtick_spans.append(m.span())
                cval = round(parse_num(m_cnt.group(1)), 6)
                ok_cnt = (cval == 0.0) or (cval in idx.numbers_all) or (cval in derived_numbers)
                if not ok_cnt and idx.has_git_roots and re.match(r"^\d{7,40}$", lit):
                    ok_sha, err_sha = idx.check_git_sha(lit, entities=active_entities)
                    if ok_sha:
                        supported.append({"line": line_no, "type": "GIT_COMMIT_SHA", "claim": f"`{lit}`"})
                        continue
                    elif (err_sha and err_sha.startswith("CROSS_ENTITY_BORROWING")) or re.search(
                        r"\b(?:commit|sha|git|revision|head)\b", ln, re.IGNORECASE
                    ):
                        unbacked.append({"line": line_no, "type": err_sha or "UNVERIFIED_GIT_COMMIT_SHA", "claim": f"`{lit}`"})
                        continue
                rec_cnt = {"line": line_no, "type": "NUMERIC_COUNT", "claim": f"`{lit}`"}
                (supported if ok_cnt else unbacked).append(rec_cnt)
                continue

            # Backticked bare numeric ranges (`13–26`, `3–17`, `1–2`)
            m_brng = re.match(
                r"^([+-]?\d+(?:,\d{3})*(?:\.\d+)?)\s*(?:to|-|–|—)\s*([+-]?\d+(?:,\d{3})*(?:\.\d+)?)$",
                lit,
                re.IGNORECASE,
            )
            if m_brng:
                id_backtick_spans.append(m.span())
                v1 = round(parse_num(m_brng.group(1)), 6)
                v2 = round(parse_num(m_brng.group(2)), 6)
                ok_br = ((v1 in idx.numbers_all) or (v1 in derived_numbers)) and (
                    (v2 in idx.numbers_all) or (v2 in derived_numbers)
                )
                rec_br = {"line": line_no, "type": "NUMERIC_RANGE", "claim": f"`{lit}`"}
                (supported if ok_br else unbacked).append(rec_br)
                continue

            # Backticked file/line provenance citations (`README.md:10-14`, `BOM.md#L46`, `System_Control.cfg#L11-L16`)
            m_prov = re.match(
                r"^(?:HEAD:)?([A-Za-z0-9_./-]+(?:\.[A-Za-z0-9]+|/)|(?:[A-Za-z0-9_./-]+/)?(?:LICENSE|CNAME))(?::(\d[\d,-]*)|#L(\d[\d,L-]*))?$",
                lit,
            )
            if m_prov:
                cited_rel = m_prov.group(1)
                line_spec = m_prov.group(2) or m_prov.group(3) or ""
                if cited_rel.endswith("/"):
                    ok_dir = any(
                        _is_allowed_provenance_fs_candidate(
                            os.path.join(sd, cited_rel.rstrip("/")), sd, False, idx, expect_dir=True
                        )
                        or _is_allowed_provenance_fs_candidate(
                            os.path.join(os.path.dirname(sd), cited_rel.rstrip("/")), sd, True, idx, expect_dir=True
                        )
                        for sd in idx.source_dirs
                    ) or idx.has_backtick_literal(lit)[0]
                    if ok_dir:
                        id_backtick_spans.append(m.span())
                        supported.append({"line": line_no, "type": "PROVENANCE_DIR", "claim": f"`{lit}`"})
                        continue
                elif ":" in lit or "#L" in lit or lit.startswith("HEAD:") or "/" in cited_rel or cited_rel in ("LICENSE", "CNAME"):
                    bname_low = os.path.basename(cited_rel).lower()
                    ok_cit = (
                        (bname_low in idx.source_basenames)
                        or any(
                            _is_allowed_provenance_fs_candidate(os.path.join(sd, cited_rel), sd, False, idx)
                            or _is_allowed_provenance_fs_candidate(os.path.join(os.path.dirname(sd), cited_rel), sd, True, idx)
                            for sd in idx.source_dirs
                        )
                        or idx.has_backtick_literal(lit, entities=active_entities)[0]
                    )
                    if ok_cit and line_spec:
                        spans: List[Tuple[int, int]] = []
                        inverted_err = False
                        for seg_raw in line_spec.split(","):
                            seg_s = seg_raw.strip()
                            if not seg_s:
                                continue
                            m_seg = re.match(r"^L?(\d+)(?:[-–—]L?(\d+))?$", seg_s, re.IGNORECASE)
                            if m_seg:
                                s_i = int(m_seg.group(1))
                                e_i = int(m_seg.group(2)) if m_seg.group(2) else s_i
                                if s_i > e_i:
                                    inverted_err = True
                                    ok_cit = False
                                    id_backtick_spans.append(m.span())
                                    unbacked.append({"line": line_no, "type": "INVERTED_LINE_RANGE", "claim": f"`{lit}` (start {s_i} > end {e_i})"})
                                    break
                                spans.append((s_i, e_i))
                            else:
                                nums_s = [int(n) for n in re.findall(r"\d+", seg_s)]
                                if nums_s:
                                    spans.append((min(nums_s), max(nums_s)))
                        if inverted_err:
                            continue
                        if not spans:
                            spans = [(1, 1)]

                        info = idx.get_file_info(cited_rel) or idx.get_file_info(bname_low)
                        if not info:
                            ok_cit, _ = idx.has_backtick_literal(lit, entities=active_entities)
                        else:
                            fm_blocked = False
                            q_blocked = False
                            warn_blocked = False
                            for st_ln, en_ln in spans:
                                if st_ln < 1 or en_ln > info.line_count:
                                    ok_cit = False
                                    break
                                if info.frontmatter_range and (
                                    (st_ln >= info.frontmatter_range[0] and st_ln <= info.frontmatter_range[1])
                                    or (en_ln >= info.frontmatter_range[0] and en_ln <= info.frontmatter_range[1])
                                ):
                                    ok_cit = False
                                    fm_blocked = True
                                    id_backtick_spans.append(m.span())
                                    unbacked.append({
                                        "line": line_no,
                                        "type": "FRONTMATTER_CITATION_BLOCKED",
                                        "claim": f"`{lit}` (lines {st_ln}..{en_ln} fall within YAML frontmatter {info.frontmatter_range[0]}..{info.frontmatter_range[1]})",
                                    })
                                    break
                                for q_st, q_en, q_title in info.quarantined_ranges:
                                    if not (en_ln < q_st or st_ln > q_en):
                                        ok_cit = False
                                        q_blocked = True
                                        id_backtick_spans.append(m.span())
                                        unbacked.append({
                                            "line": line_no,
                                            "type": "QUARANTINED_ZONE_CITATION",
                                            "claim": f"`{lit}` (lines {st_ln}..{en_ln} fall within quarantined ledger '{q_title}')",
                                        })
                                        break
                                if q_blocked:
                                    break
                                claim_ctx_window = " ".join(
                                    cl[1] for cl in cleaned_lines[max(0, line_no - 3) : min(len(cleaned_lines), line_no + 2)]
                                )
                                warn_err = info.check_warning_context(st_ln, en_ln, claim_ctx_window)
                                if warn_err:
                                    ok_cit = False
                                    warn_blocked = True
                                    id_backtick_spans.append(m.span())
                                    unbacked.append({
                                        "line": line_no,
                                        "type": "WARNING_CONTEXT_CITATION",
                                        "claim": f"`{lit}`: {warn_err}",
                                    })
                                    break
                            if fm_blocked or q_blocked or warn_blocked:
                                continue

                    if ok_cit:
                        id_backtick_spans.append(m.span())
                        supported.append({"line": line_no, "type": "PROVENANCE_REF", "claim": f"`{lit}`"})
                        continue
                    else:
                        id_backtick_spans.append(m.span())
                        unbacked.append({"line": line_no, "type": "UNBACKED_PROVENANCE_REF", "claim": f"`{lit}`"})
                        continue

            # Backticked companion media/diagram filenames (`Diagram.png`, `Topology.svg`) sitting alongside --target
            if (
                target_dir
                and re.match(r"^[A-Za-z0-9_.-]+\.(?:png|svg|jpg|jpeg|webp|pdf)$", lit, re.IGNORECASE)
                and os.path.isfile(os.path.join(target_dir, lit))
            ):
                id_backtick_spans.append(m.span())
                supported.append({"line": line_no, "type": "COMPANION_ASSET_REF", "claim": f"`{lit}`"})
                continue

            # Backticked local filesystem paths (`/workspace/...`)
            if lit.startswith("/") and lit.count("/") >= 2 and " " not in lit:
                id_backtick_spans.append(m.span())
                ok_fp = os.path.exists(lit.rstrip("/")) or idx.has_backtick_literal(lit)[0]
                rec_fp = {"line": line_no, "type": "FILESYSTEM_PATH", "claim": f"`{lit}`"}
                (supported if ok_fp else unbacked).append(rec_fp)
                continue

            if " " not in lit and idx.has_git_roots and re.match(r"^(?:HEAD:)?[0-9a-f]{7,40}$", lit, re.IGNORECASE):
                ok_sha_pre, err_sha_pre = idx.check_git_sha(lit, entities=active_entities)
                has_git_ctx_pre = lit.lower().startswith("head:") or bool(
                    re.search(r"\b(?:commit|sha|git|revision|head)\b", ln, re.IGNORECASE)
                )
                if ok_sha_pre:
                    id_backtick_spans.append(m.span())
                    supported.append({"line": line_no, "type": "GIT_COMMIT_SHA", "claim": f"`{lit}`"})
                    continue
                if (err_sha_pre and err_sha_pre.startswith("CROSS_ENTITY_BORROWING")) or has_git_ctx_pre:
                    id_backtick_spans.append(m.span())
                    unbacked.append({"line": line_no, "type": err_sha_pre or "UNVERIFIED_GIT_COMMIT_SHA", "claim": f"`{lit}`"})
                    continue

            if re.match(r"^[<>≤≥~≈±Øø⌀]?\s*\d", lit) and (SINGLE_NUM_UNIT_RE.search(lit) or RANGE_NUM_UNIT_RE.search(lit)):
                unquoted_chars[m.start()] = " "
                unquoted_chars[m.end() - 1] = " "
                continue

            # Exempt report/finding/section labels (`DEF-01`, `OPEN-02`, `LIN-<12hex>`, `PASS`), bare installed Homunculus oracle basenames, and unquote multi-word prose backticks
            if re.match(
                r"^(?:(?:DEF|FINDING|ISSUE|CRIT|WARN|ERR|OPEN|SOLVED|PROTOCOL|CHECK|GATE|STEP|STAGE|PHASE|ROUND|TIER|MODE|PART|ITEM|SEC|ROW|COL)[-_\s]?\d+[A-Za-z]?|LIN-[0-9a-f]{12}|PASS|FAIL|WARN|BLOCKED|SYNCED|CLEAN|OK|YES|NO|NONE|N/A|TBD|CONFLICT|DRIFT_DETECTED|CACHE_VALID|CACHE_STALE|IN_ASSEMBLY_STEP|STL_ONLY)$",
                lit,
                re.IGNORECASE,
            ) or ("/" not in lit and "\\" not in lit and lit.lower() in _installed_homunculus_script_basenames()):
                id_backtick_spans.append(m.span())
                continue

            if " " in lit:
                unquoted_chars[m.start()] = " "
                unquoted_chars[m.end() - 1] = " "
                continue

            ok, err_code = idx.has_backtick_literal(lit, entities=active_entities)
            if ok:
                id_backtick_spans.append(m.span())
                supported.append({"line": line_no, "type": "LITERAL_ID", "claim": f"`{lit}`"})
                continue
            if err_code and err_code.startswith("CROSS_ENTITY_BORROWING"):
                id_backtick_spans.append(m.span())
                unbacked.append({"line": line_no, "type": err_code, "claim": f"`{lit}`"})
                continue
            if idx.has_git_roots and re.match(r"^(?:HEAD:)?[0-9a-f]{7,40}$", lit, re.IGNORECASE):
                ok_sha, err_sha = idx.check_git_sha(lit, entities=active_entities)
                has_git_ctx = lit.lower().startswith("head:") or bool(
                    re.search(r"\b(?:commit|sha|git|revision|head)\b", ln, re.IGNORECASE)
                )
                if ok_sha:
                    id_backtick_spans.append(m.span())
                    supported.append({"line": line_no, "type": "GIT_COMMIT_SHA", "claim": f"`{lit}`"})
                    continue
                elif (err_sha and err_sha.startswith("CROSS_ENTITY_BORROWING")) or has_git_ctx:
                    id_backtick_spans.append(m.span())
                    unbacked.append({"line": line_no, "type": err_sha or "UNVERIFIED_GIT_COMMIT_SHA", "claim": f"`{lit}`"})
                    continue
            if re.match(r"^!?[Pp][A-Za-z]\d+$", lit) or re.search(r"\.(?:stl|step|stp|3mf|cfg|py|sh|ps1|json|yaml|yml|toml|xlsx|csv)$", lit, re.IGNORECASE):
                id_backtick_spans.append(m.span())
                unbacked.append({"line": line_no, "type": err_code or "LITERAL_ID", "claim": f"`{lit}`"})
                continue
            unquoted_chars[m.start()] = " "
            unquoted_chars[m.end() - 1] = " "
            continue

        for st, en in id_backtick_spans:
            for i in range(st, en):
                unquoted_chars[i] = " "
        prose_ln = "".join(unquoted_chars)

        # 1b. Unbackticked Git Commit Citations (`commit 2706629`, `commit 1a2b3c4`, `SHA deadbeef0`, `revision #1a2b3c4`)
        if idx.has_git_roots and re.search(r"\b(?:commit|sha|revision|hash|rev)\s+#?[0-9a-f]{7,40}\b", prose_ln, re.IGNORECASE):
            sha_spans: List[Tuple[int, int]] = []
            for m_cs in re.finditer(r"\b(?:commit|sha|revision|hash|rev)\s+#?([0-9a-f]{7,40})\b", prose_ln, re.IGNORECASE):
                sha_tok = m_cs.group(1)
                sha_spans.append(m_cs.span(1))
                ok_cs, err_cs = idx.check_git_sha(sha_tok, entities=active_entities)
                if ok_cs:
                    supported.append({"line": line_no, "type": "GIT_COMMIT_SHA", "claim": sha_tok})
                else:
                    unbacked.append({"line": line_no, "type": err_cs or "UNVERIFIED_GIT_COMMIT_SHA", "claim": sha_tok})
            if sha_spans:
                chars_s = list(prose_ln)
                for st_s, en_s in sha_spans:
                    for i_s in range(st_s, en_s):
                        chars_s[i_s] = " "
                prose_ln = "".join(chars_s)

        # 2. Metric Fasteners (M3x5x4mm, M3x8mm, M5x12)
        fastener_spans: List[Tuple[int, int]] = []
        for m in METRIC_FASTENER_RE.finditer(prose_ln):
            f_tok = m.group(1)
            fastener_spans.append(m.span())
            ok, err_f = idx.has_fastener(f_tok, entities=active_entities)
            rec = {"line": line_no, "type": err_f or "FASTENER_SPEC", "claim": f_tok}
            (supported if ok else unbacked).append(rec)

        if fastener_spans:
            chars = list(prose_ln)
            for st, en in fastener_spans:
                for i in range(st, en):
                    chars[i] = " "
            prose_ln = "".join(chars)

        # 2b. Underspecified Fastener Callouts in Numbered Assembly Steps
        if re.match(r"^\s*\d+\.\s+", ln) and not tbds:
            for m_uf in UNDERSPECIFIED_STEP_FASTENER_RE.finditer(prose_ln):
                unbacked.append(
                    {
                        "line": line_no,
                        "type": "UNDERSPECIFIED_FASTENER_DODGE",
                        "claim": m_uf.group(0).strip(),
                    }
                )

        # 3. Shore Durometer (95A, 85A, 60D)
        shore_spans: List[Tuple[int, int]] = []
        for m in SHORE_RE.finditer(prose_ln):
            s_tok = m.group(0)
            shore_spans.append(m.span())
            ok = idx.has_shore(s_tok)
            rec = {"line": line_no, "type": "SHORE_HARDNESS", "claim": s_tok}
            (supported if ok else unbacked).append(rec)
        if shore_spans:
            chars = list(prose_ln)
            for st, en in shore_spans:
                for i in range(st, en):
                    chars[i] = " "
            prose_ln = "".join(chars)

        # 4. Technical Designators (Cat6A, OS2, Loctite 243, 1/8 NPT, TPN##, etc.)
        desig_spans: List[Tuple[int, int]] = []
        for m in DESIGNATOR_RE.finditer(prose_ln):
            d_tok = m.group(1)
            desig_spans.append(m.span())
            ok, err_d = idx.has_designator(d_tok, entities=active_entities)
            rec = {"line": line_no, "type": err_d or "DESIGNATOR", "claim": d_tok}
            (supported if ok else unbacked).append(rec)
        if desig_spans:
            chars = list(prose_ln)
            for st, en in desig_spans:
                for i in range(st, en):
                    chars[i] = " "
            prose_ln = "".join(chars)

        # 5. Numeric Ranges + Units ("50 to 70 grams", "1.0 to 1.5 Nm")
        range_spans: List[Tuple[int, int]] = []
        for m in RANGE_NUM_UNIT_RE.finditer(prose_ln):
            n1, u1, n2, u2 = m.group(1), m.group(2), m.group(3), m.group(4)
            cu2 = canonicalize_unit(u2, " ") or UNIT_ALIASES.get(re.sub(r"\s+", " ", u2.lower().strip()))
            cu1 = (
                canonicalize_unit(u1, " ") or UNIT_ALIASES.get(re.sub(r"\s+", " ", u1.lower().strip()))
            ) if u1 else cu2
            if cu1 and cu2:
                range_spans.append(m.span())
                v1, v2 = parse_num(n1), parse_num(n2)
                ok1 = idx.has_num_unit(v1, cu1, entities=active_entities)[0] or ((round(v1, 6), cu1) in derived_num_units)
                ok2 = idx.has_num_unit(v2, cu2, entities=active_entities)[0] or ((round(v2, 6), cu2) in derived_num_units)
                rec = {"line": line_no, "type": "RANGE_QUANTITY", "claim": m.group(0).strip()}
                (supported if (ok1 and ok2) else unbacked).append(rec)
        if range_spans:
            chars = list(prose_ln)
            for st, en in range_spans:
                for i in range(st, en):
                    chars[i] = " "
            prose_ln = "".join(chars)

        # 6. Spelled-Out Number + Unit ("two-meter", "sixty grams")
        for m in SPELLED_NUM_UNIT_RE.finditer(prose_ln):
            w_str, u_str = m.group(1).lower(), m.group(2)
            cu = canonicalize_unit(u_str, "")
            if cu and w_str in WORD_NUMBERS:
                v_w = WORD_NUMBERS[w_str]
                ok = idx.has_num_unit(v_w, cu, entities=active_entities)[0] or ((round(v_w, 6), cu) in derived_num_units)
                rec = {"line": line_no, "type": "SPELLED_QUANTITY", "claim": m.group(0).strip()}
                (supported if ok else unbacked).append(rec)

        # 6b. Qualified Number + Unit ("100% infill", "4mm internal diameter", "Infill: 40%")
        is_unspecified_stmt = bool(
            re.search(
                r"\b(?:is|are|was|were|remains?)\s+not\s+(?:specified|defined|known|determined|provided)\b|\bnot\s+specified\s+in\b",
                prose_ln,
                re.IGNORECASE,
            )
        )
        qual_spans: List[Tuple[int, int]] = []
        if not is_unspecified_stmt:
            for m in QUALIFIED_NUM_UNIT_RE.finditer(prose_ln):
                n_str, sep, u_str, q_str = m.group(1), m.group(2), m.group(3), m.group(4)
                cu = canonicalize_unit(u_str, sep)
                grp = map_qualifier_group(q_str)
                if cu and grp:
                    qual_spans.append(m.span())
                    ok, err_q = idx.has_qualified_num_unit(parse_num(n_str), cu, grp, entities=active_entities)
                    rec = {"line": line_no, "type": err_q or f"QUALIFIED_QUANTITY({grp.upper()})", "claim": m.group(0).strip()}
                    (supported if ok else unbacked).append(rec)

        if qual_spans:
            chars = list(prose_ln)
            for st, en in qual_spans:
                for i in range(st, en):
                    chars[i] = " "
            prose_ln = "".join(chars)

        rev_spans: List[Tuple[int, int]] = []
        if not is_unspecified_stmt:
            for m in REVERSE_QUALIFIED_RE.finditer(prose_ln):
                q_str, n_str, sep, u_str = m.group(1), m.group(2), m.group(3), m.group(4)
                cu = canonicalize_unit(u_str, sep)
                grp = map_qualifier_group(q_str)
                if cu and grp:
                    rev_spans.append(m.span())
                    ok, err_rq = idx.has_qualified_num_unit(parse_num(n_str), cu, grp, entities=active_entities)
                    rec = {"line": line_no, "type": err_rq or f"QUALIFIED_QUANTITY({grp.upper()})", "claim": m.group(0).strip()}
                    (supported if ok else unbacked).append(rec)

        if rev_spans:
            chars = list(prose_ln)
            for st, en in rev_spans:
                for i in range(st, en):
                    chars[i] = " "
            prose_ln = "".join(chars)

        # 7. Single Number + Unit ("70 kPa", "0.20mm", "250°C", "5,040 FT", "20AWG")
        single_unit_spans: List[Tuple[int, int]] = []
        for m in SINGLE_NUM_UNIT_RE.finditer(prose_ln):
            n_str, sep, u_str = m.group(1), m.group(2), m.group(3)
            cu = canonicalize_unit(u_str, sep)
            if not cu:
                continue
            single_unit_spans.append(m.span())
            val = parse_num(n_str)
            ok, err_u = idx.has_num_unit(val, cu, entities=active_entities)
            if not ok and ((round(val, 6), cu) in derived_num_units):
                ok = True
                err_u = None
            rec = {"line": line_no, "type": err_u or "QUANTITY_UNIT", "claim": m.group(0).strip()}
            (supported if ok else unbacked).append(rec)
        if single_unit_spans:
            chars = list(prose_ln)
            for st, en in single_unit_spans:
                for i in range(st, en):
                    chars[i] = " "
            prose_ln = "".join(chars)

        # 8. Unbackticked Count Phrases & Hyphenated Count Modifiers ("7 Custom Skills", "2,947-post", "11-Gate")
        hyph_spans: List[Tuple[int, int]] = []
        for m in HYPHENATED_COUNT_RE.finditer(prose_ln):
            if COUNT_PREFIX_EXCLUDE_RE.search(prose_ln[: m.start()]):
                continue
            hyph_spans.append(m.span())
            cval = round(parse_num(m.group(1)), 6)
            if cval == 0.0:
                continue
            cnoun = normalize_counted_noun(m.group(2))
            ok_hc, err_hc = idx.has_counted_entity(cval, cnoun, entities=active_entities)
            if not ok_hc and (cval in derived_numbers) and not err_hc:
                ok_hc = True
            rec_hc = {"line": line_no, "type": err_hc or f"COUNTED_MODIFIER({cnoun.upper()})", "claim": m.group(0).strip()}
            (supported if ok_hc else unbacked).append(rec_hc)
        if hyph_spans:
            chars = list(prose_ln)
            for st, en in hyph_spans:
                for i in range(st, en):
                    chars[i] = " "
            prose_ln = "".join(chars)

        for m in COUNTED_NOUN_RE.finditer(prose_ln):
            if COUNT_PREFIX_EXCLUDE_RE.search(prose_ln[: m.start()]):
                continue
            mods = [w.lower() for w in m.group(2).split() if w.strip()]
            if any(w in COUNT_MODIFIER_STOPWORDS for w in mods):
                continue
            cval = round(parse_num(m.group(1)), 6)
            if cval == 0.0:
                continue
            cnoun = normalize_counted_noun(m.group(3))
            ok_cn, err_cn = idx.has_counted_entity(cval, cnoun, entities=active_entities)
            if not ok_cn and (cval in derived_numbers) and not err_cn:
                ok_cn = True
            rec_cn = {
                "line": line_no,
                "type": err_cn or f"COUNTED_ENTITY({cnoun.upper()})",
                "claim": re.sub(r"\s+", " ", m.group(0).strip()),
            }
            (supported if ok_cn else unbacked).append(rec_cn)

        if (
            ambiguous_umbrella_projects
            and active_entities is None
            and not is_standard_doc
            and len(supported) > line_sup_start
        ):
            scoped_claims = [
                rec
                for rec in supported[line_sup_start:]
                if rec["type"] in ("LITERAL_ID", "FASTENER_SPEC", "QUANTITY_UNIT", "RANGE_UNIT")
                or str(rec["type"]).startswith(("QUALIFIED_", "COUNTED_"))
            ]
            if scoped_claims:
                unbacked.append(
                    {
                        "line": line_no,
                        "type": "CROSS_ENTITY_BORROWING",
                        "claim": (
                            f"Ambiguous umbrella entity '{raw_def_ent}' spans multiple indexed projects "
                            f"{sorted(ambiguous_umbrella_projects)}; attribute project explicitly on claim/heading "
                            f"({scoped_claims[0]['claim']})"
                        ),
                    }
                )

    if is_study_brief and tbd_offenders:
        for t_off in tbd_offenders:
            t_raw = str(t_off.get("marker", ""))
            if re.search(r"\bCONFLICT\b", t_raw, re.IGNORECASE) or INERT_META_TBD_RE.match(t_raw.strip()):
                continue
            m_inner = re.match(r"^\[(?:TBD|TODO|UNVERIFIED):\s*(.+)\]$", t_raw.strip(), re.IGNORECASE)
            if not m_inner:
                continue
            cand_idents = [tok.lower() for tok in re.findall(r"[A-Za-z][A-Za-z0-9_]{3,}", m_inner.group(1)) if "_" in tok]
            if not cand_idents:
                continue
            matched_src_spec = ""
            seen_s_abs: Set[str] = set()
            for s_info in idx.file_infos.values():
                if s_info.abs_fp in seen_s_abs:
                    continue
                seen_s_abs.add(s_info.abs_fp)
                q_ranges = s_info.quarantined_ranges
                fm_rng = s_info.frontmatter_range
                for s_lno, s_line in enumerate(s_info.lines, start=1):
                    if fm_rng and fm_rng[0] <= s_lno <= fm_rng[1]:
                        continue
                    if any(qs <= s_lno <= qe for qs, qe, _ in q_ranges):
                        continue
                    s_low = s_line.lower()
                    if "[tbd" in s_low:
                        continue
                    if any(cid in s_low for cid in cand_idents) and (
                        SINGLE_NUM_UNIT_RE.search(s_line) or METRIC_FASTENER_RE.search(s_line)
                    ):
                        matched_src_spec = f"{os.path.basename(s_info.fp)}#L{s_lno}"
                        break
                if matched_src_spec:
                    break
            if matched_src_spec:
                unbacked.append({
                    "line": int(t_off["line"]),
                    "type": "FALSE_TBD_KNOWN_IN_SOURCE",
                    "claim": f"{t_raw} falsely abstains on parameter already recorded in `{matched_src_spec}`",
                })

    seen_warn_lines: Set[int] = set()
    filtered_unbacked: List[Dict[str, object]] = []
    for ub in unbacked:
        utype = str(ub.get("type", ""))
        if utype == "WARNING_CONTEXT_CITATION":
            w_ln = int(ub.get("line", 0))
            if w_ln in seen_warn_lines:
                continue
            seen_warn_lines.add(w_ln)
        uclaim = str(ub.get("claim", "")).strip("`'\" ")
        if utype == "LITERAL_ID" and uclaim.lower() in idx.lesson_ids:
            supported.append(ub)
            continue
        if utype in ("QUANTITY_UNIT", "FASTENER_SPEC") or utype.startswith("QUALIFIED_QUANTITY"):
            mf_u = METRIC_FASTENER_RE.search(uclaim)
            mqu_u = SINGLE_NUM_UNIT_RE.search(uclaim)
            t5_src = ""
            act_src = ""
            if mf_u:
                nfu = normalize_fastener(mf_u.group(0))
                t5_src = idx.nonauth_tier5_fasteners.get(nfu, "")
                act_src = idx.nonauth_active_fasteners.get(nfu, "")
            elif mqu_u:
                uc_u = canonicalize_unit(mqu_u.group(3), mqu_u.group(2))
                if uc_u and uc_u not in ("s", "ms", "b", "kb", "mb", "gb"):
                    k_u = (round(parse_num(mqu_u.group(1)), 6), uc_u)
                    t5_src = idx.nonauth_tier5_hints.get(k_u, "")
                    act_src = idx.nonauth_active_hints.get(k_u, "")
            if t5_src:
                ub["nonauth_gate"] = "RETIRED_SPEC_RESURRECTION_BLOCKED"
                ub["nonauth_source"] = t5_src
            elif act_src:
                ub["nonauth_gate"] = "USER_VERIFICATION_QUERY_REQUIRED"
                ub["nonauth_source"] = act_src
        filtered_unbacked.append(ub)
    unbacked = filtered_unbacked

    raw_target_lines = target_text.splitlines()
    for ub in unbacked:
        lno = int(ub.get("line", 0))
        if 1 <= lno <= len(raw_target_lines) and "line_text" not in ub:
            ub["line_text"] = raw_target_lines[lno - 1].strip()

    return {
        "vrf_token": idx.vrf_token,
        "sources_checked": len(idx.file_hashes),
        "source_hashes": [{"file": fp, "sha256_10": h} for fp, h in idx.file_hashes],
        "excluded_circular_sources": idx.excluded_circular,
        "excluded_lessons_learned_sources": idx.excluded_lessons,
        "excluded_non_authoritative_sources": idx.excluded_nonauth,
        "provenance_warning_count": len(idx.provenance_warnings),
        "provenance_warnings": idx.provenance_warnings,
        "supported_count": len(supported),
        "unbacked_count": len(unbacked),
        "tbd_count": len(tbd_offenders),
        "unbacked_claims": unbacked,
        "tbd_offenders": tbd_offenders,
        "supported_claims": supported,
    }


def format_whitelist_summary(idx: SourceIndex) -> Dict[str, object]:
    file_entities = [
        {"file": os.path.basename(fp), "entity": idx.file_infos[os.path.abspath(fp).lower()].entity, "sha256_10": h}
        for fp, h in idx.file_hashes
        if os.path.abspath(fp).lower() in idx.file_infos
    ]
    return {
        "vrf_token": idx.vrf_token,
        "sources_checked": len(idx.file_hashes),
        "source_entities": file_entities,
        "excluded_lessons_learned_sources": idx.excluded_lessons,
        "excluded_non_authoritative_sources": idx.excluded_nonauth,
        "provenance_warning_count": len(idx.provenance_warnings),
        "provenance_warnings": idx.provenance_warnings,
        "fasteners": sorted(idx.fasteners),
        "designators": sorted(idx.designators)[:150],
        "dimensioned_quantities": [f"{v:g} {u}" for v, u in sorted(idx.num_units)][:150],
        "qualified_quantities": [f"{v:g} {u} [{q}]" for v, u, q in sorted(idx.qualified_num_units)][:100],
        "counted_entities": [f"{v:g} {n}" for v, n in sorted(idx.counted_entities)][:100],
    }


def verify_target_inprocess(
    target_path: str,
    sources: List[str],
    entity: str = "",
    *,
    use_cache: bool = True,
) -> Dict[str, object]:
    """In-process fast-path (`Pairing B`) for `teach_brief.py` and parent orchestrators (skips duplicate process startup)."""
    if not os.path.isfile(target_path):
        raise FileNotFoundError(f"[EXTRACTION BLOCKED — ABORTED] Target file not found: {target_path}")
    with homunculus_paths.acquire_file_lock(target_path, shared=True, direct_target=True):
        with open(target_path, "rb") as f:
            raw_bytes = f.read()
        pre_sha256 = hashlib.sha256(raw_bytes).hexdigest()
        target_text = raw_bytes.decode("utf-8", errors="replace")
        excluded_nonauth: List[str] = []
        source_files, excluded_circular, excluded_lessons = collect_source_files(
            sources,
            target_path,
            excluded_nonauth_out=excluded_nonauth,
        )
        if not source_files:
            raise ValueError("[EXTRACTION BLOCKED — ABORTED] Zero readable non-circular source files found.")
        idx = load_or_build_source_index(
            source_files,
            excluded_circular=excluded_circular,
            excluded_lessons=excluded_lessons,
            excluded_nonauth=excluded_nonauth,
            use_cache=use_cache,
        )
        t_dir = os.path.dirname(os.path.abspath(target_path))
        rep = audit_target(target_text, idx, target_dir=t_dir, default_entity=entity)
        with open(target_path, "rb") as f2:
            post_sha256 = hashlib.sha256(f2.read()).hexdigest()
        if post_sha256 != pre_sha256:
            raise ValueError(
                f"TOCTOU_MUTATION_BLOCKED: Target file '{target_path}' mutated during verification ({pre_sha256[:12]} != {post_sha256[:12]})."
            )
        rep["target_sha256"] = pre_sha256
        return rep


def verify_multiple_targets_inprocess(
    target_paths: List[str],
    sources: List[str],
    entity: str = "",
) -> Dict[str, Dict[str, object]]:
    """Shared-`SourceIndex` batch verifier (`Pairing B`) across multiple target files (~4.2x faster than per-file subprocesses)."""
    if not target_paths:
        return {}
    all_source_files, excluded_circular, excluded_lessons = collect_source_files(
        sources,
        target_paths[0],
    )
    target_reals = {os.path.realpath(tp) for tp in target_paths if os.path.exists(tp)}
    filtered_sources = [sf for sf in all_source_files if os.path.realpath(sf) not in target_reals]
    if not filtered_sources:
        raise ValueError("[EXTRACTION BLOCKED — ABORTED] Zero readable non-circular source files found.")
    shared_idx = load_or_build_source_index(
        filtered_sources,
        excluded_circular=excluded_circular,
        excluded_lessons=excluded_lessons,
    )
    results: Dict[str, Dict[str, object]] = {}
    for tp in target_paths:
        if not os.path.isfile(tp):
            continue
        with open(tp, "r", encoding="utf-8", errors="replace") as f:
            t_text = f.read()
        t_dir = os.path.dirname(os.path.abspath(tp))
        results[tp] = audit_target(t_text, shared_idx, target_dir=t_dir, default_entity=entity)
    return results


def _report_exit_code(report: Dict[str, object], *, strict_provenance: bool, fail_on_tbd: bool) -> int:
    has_forged_vrf = any(
        any("forged" in str(r) or "hash mismatch" in str(r) for r in pw.get("reasons", []))  # type: ignore[union-attr]
        for pw in report.get("provenance_warnings", [])  # type: ignore[attr-defined]
    )
    if has_forged_vrf:
        return 3
    if int(report["unbacked_count"]) > 0:  # type: ignore[arg-type]
        return 1
    if strict_provenance and int(report["provenance_warning_count"]) > 0:  # type: ignore[arg-type]
        return 3
    if fail_on_tbd and int(report["tbd_count"]) > 0:  # type: ignore[arg-type]
        return 2
    return 0


def _print_human_report(
    report: Dict[str, object],
    target_label: str,
    *,
    strict_provenance: bool,
    fail_on_tbd: bool,
) -> None:
    status = "PASS" if int(report["unbacked_count"]) == 0 else "FAIL — UNBACKED CLAIMS DETECTED"  # type: ignore[arg-type]
    if int(report["unbacked_count"]) == 0 and strict_provenance and int(report["provenance_warning_count"]) > 0:  # type: ignore[arg-type]
        status = "BLOCKED — UNVETTED SOURCE PROVENANCE"
    elif int(report["unbacked_count"]) == 0 and fail_on_tbd and int(report["tbd_count"]) > 0:  # type: ignore[arg-type]
        status = "BLOCKED — UNRESOLVED [TBD] OFFENDERS"
    print(f"=== Claim Verification Audit: {target_label} ===")
    print(f"Status: {status} | Receipt: {report['vrf_token']} | Sources: {report['sources_checked']}")
    print(
        f"Supported Claims: {report['supported_count']} | "
        f"Unbacked Claims: {report['unbacked_count']} | "
        f"Open [TBD] Offenders: {report['tbd_count']} | "
        f"Provenance Advisories: {report['provenance_warning_count']}"
    )
    src_hashes = report["source_hashes"]  # type: ignore[index]
    src_summary = ", ".join(
        f"{os.path.basename(s['file'])}({s['sha256_10']})" for s in src_hashes[:8]  # type: ignore[index]
    )
    if len(src_hashes) > 8:  # type: ignore[arg-type]
        src_summary += f", +{len(src_hashes) - 8} more"  # type: ignore[arg-type]
    print(f"Source Hashes: {src_summary}")

    if report["excluded_circular_sources"]:
        print(
            f"Auto-Excluded Self-Target from Directory Scan: "
            f"{', '.join(report['excluded_circular_sources'])}"  # type: ignore[arg-type]
        )
    if report.get("excluded_lessons_learned_sources"):
        print(
            f"Auto-Excluded Lessons-Learned Ledgers (Failed-Attempt Quarantine): "
            f"{', '.join(os.path.basename(fp) for fp in report['excluded_lessons_learned_sources'])}"  # type: ignore[attr-defined]
        )
    if report.get("excluded_non_authoritative_sources"):
        print(
            f"Auto-Excluded Non-Authoritative / External Sources: "
            f"{', '.join(os.path.basename(fp) for fp in report['excluded_non_authoritative_sources'])}"  # type: ignore[attr-defined]
        )

    if report["provenance_warnings"]:
        print(
            "\n[~] SOURCE PROVENANCE ADVISORIES "
            "(Alert user -> decide to SKIP source OR WORK IN PARALLEL to separate core truth):"
        )
        for pw in report["provenance_warnings"]:  # type: ignore[attr-defined]
            print(f"  - {pw['file']}: {', '.join(pw['reasons'])}")

    if report["unbacked_claims"]:
        print("\n[!] UNBACKED CLAIMS (Must bind to source, replace with [TBD: ...], or remove):")
        for item in report["unbacked_claims"]:  # type: ignore[attr-defined]
            itype = str(item["type"])
            if itype.startswith("QUALIFIED_QUANTITY"):
                hint = "Source has this number without this specific component qualifier—use neutral geometry/prose or tag [TBD: Confirm component spec]."
            elif itype.startswith(("COUNTED_ENTITY", "COUNTED_MODIFIER")):
                hint = "Count+noun pair not found in --sources; align with exact BOM/source row count or tag [TBD: <missing_count>]."
            elif itype == "WARNING_CONTEXT_CITATION":
                hint = "Cited source lines contain a hazard/warning alert; include 'warning', 'caution', 'never', or 'avoid' in the citing sentence."
            elif itype.startswith("CROSS_ENTITY_BORROWING"):
                hint = "Claim references another entity/project's source; remove cross-entity reference or attribute project explicitly."
            elif itype == "TBD_SPECULATIVE_GUESS":
                hint = "Never smuggle recommendations or pretraining guesses ('recommend', 'typically', etc.) inside [TBD: ...]; write only the missing variable name (e.g., [TBD: <missing_spec>])."
            else:
                hint = "Verify exact literal/number in --sources, or replace unverified figure with [TBD: <missing_spec>]."
            ltxt = str(item.get("line_text", ""))
            if len(ltxt) > 160:
                ltxt = ltxt[:157] + "..."
            line_ctx = f"\n    [Line Text]: {ltxt}" if ltxt else ""
            nag = item.get("nonauth_gate", "")
            nas = item.get("nonauth_source", "")
            if nag == "RETIRED_SPEC_RESURRECTION_BLOCKED":
                hint = f"[RETIRED_SPEC_RESURRECTION_BLOCKED] Matches retired TIER5/Never-Re-Add record ({nas}) — DO NOT USE; bind to active spec or remove."
            elif nag == "USER_VERIFICATION_QUERY_REQUIRED":
                hint = f"[USER_VERIFICATION_QUERY_REQUIRED] Found only in non-authoritative memory ({nas}), not primary specs — ask user to verify & promote to _Hardware.md/BOM.md, or tag [TBD: ...]."
            print(f"  - Line {item['line']} [{itype}]: {item['claim']}{line_ctx}\n    [Fix Hint]: {hint}")
        print(
            "\n[2-PASS CEILING]: Using the exact [Line Text] above (do NOT re-read the target file), resolve or replace all "
            "flagged claims with [TBD: <variable_name>] in ONE turn (batch multiple edit_file calls in parallel), then run "
            "verify_claims.py once more. Never inspect verify_claims.py source/regexes."
        )

    if report["tbd_offenders"]:
        print("\n[?] OPEN [TBD] OFFENDERS (Tracked explicitly for user resolution):")
        for item in report["tbd_offenders"]:  # type: ignore[attr-defined]
            print(f"  - Line {item['line']}: {item['marker']}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic domain-agnostic engineering claim & [TBD] verifier."
    )
    parser.add_argument(
        "--target",
        "--draft",
        dest="target",
        nargs="+",
        required=False,
        default=None,
        help="Draft/output file(s) to verify (or '-' for single stdin target). Optional when --dump-whitelist is set.",
    )
    parser.add_argument(
        "--sources", nargs="+", required=True, help="Authoritative source files or directories."
    )
    parser.add_argument(
        "--dump-whitelist",
        action="store_true",
        help="Index --sources and print verified pre-draft vocabulary (entities, fasteners, designators, quantities) without auditing a --target.",
    )
    parser.add_argument(
        "--fail-on-tbd",
        action="store_true",
        help="Return exit code 2 if any open [TBD: ...] markers exist.",
    )
    parser.add_argument(
        "--strict-provenance",
        "--require-anchors",
        "--require-git-clean-sources",
        dest="strict_provenance",
        action="store_true",
        help="Return exit code 3 if any --sources file has suspect provenance (dirty Git, unreceipted AI prose, or [TBD]). Also aliased as --require-anchors and --require-git-clean-sources.",
    )
    parser.add_argument(
        "--memory-root",
        default="",
        help="Optional explicit memory root directory (also settable via HOMUNCULUS_MEMORY_ROOT).",
    )
    parser.add_argument(
        "--project-dir",
        default="",
        help="Optional project memory directory (e.g., <memory_root>/Projects/<Project>) for entity-context resolution.",
    )
    parser.add_argument(
        "--entity",
        default="",
        help="Optional explicit entity or project context to enforce against --sources (e.g., Client_Alpha or Actuator_Module).",
    )
    parser.add_argument(
        "--transcript",
        help="Optional subagent transcript.jsonl to attest oracle execution and detect read truncations.",
    )
    parser.add_argument(
        "--skip-freshness-check",
        action="store_true",
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Bypass the pure-JSON SourceIndex cache and rebuild index freshly from disk.",
    )
    parser.add_argument(
        "--json", action="store_true", help="Emit JSON output."
    )
    args = parser.parse_args()
    if hasattr(homunculus_paths, "enforce_kernel_seal"):
        homunculus_paths.enforce_kernel_seal()
    if args.memory_root:
        os.environ["HOMUNCULUS_MEMORY_ROOT"] = os.path.abspath(os.path.expanduser(args.memory_root.replace("\\", "/")))

    targets = list(args.target) if args.target else []
    if not args.dump_whitelist and not targets:
        parser.error("the following arguments are required: --target (unless --dump-whitelist is passed)")

    use_cache = not bool(args.no_cache)
    def_ent = args.entity or (os.path.basename(os.path.normpath(args.project_dir)) if args.project_dir else "")

    if not args.dump_whitelist and len(targets) > 1:
        if "-" in targets:
            print("[EXTRACTION BLOCKED — ABORTED] Stdin target '-' is unsupported in multi-target mode.", file=sys.stderr)
            return 1
        for tp in targets:
            if not os.path.isfile(tp):
                print(f"[EXTRACTION BLOCKED — ABORTED] Target file not found: {tp}", file=sys.stderr)
                return 1
        multi_results: List[Dict[str, object]] = []
        idx_memo: Dict[Tuple[Tuple[str, ...], Tuple[str, ...], Tuple[str, ...], Tuple[str, ...]], SourceIndex] = {}
        try:
            for tp in targets:
                excl_na: List[str] = []
                with homunculus_paths.acquire_file_lock(tp, shared=True, direct_target=True):
                    with open(tp, "rb") as f_t:
                        raw_tb = f_t.read()
                    t_sha = hashlib.sha256(raw_tb).hexdigest()
                    t_text = raw_tb.decode("utf-8", errors="replace")
                    s_files, excl_c, excl_l = collect_source_files(
                        args.sources,
                        tp,
                        excluded_nonauth_out=excl_na,
                    )
                    if not s_files:
                        print("[EXTRACTION BLOCKED — ABORTED] Zero readable non-circular source files found.", file=sys.stderr)
                        return 1
                    memo_k = (tuple(s_files), tuple(excl_c), tuple(excl_l), tuple(excl_na))
                    idx_t = idx_memo.get(memo_k)
                    if idx_t is None:
                        idx_t = load_or_build_source_index(
                            s_files,
                            excluded_circular=excl_c,
                            excluded_lessons=excl_l,
                            excluded_nonauth=excl_na,
                            use_cache=use_cache,
                        )
                        idx_memo[memo_k] = idx_t
                    t_dir = os.path.dirname(os.path.abspath(tp))
                    rep_t = audit_target(t_text, idx_t, target_dir=t_dir, default_entity=def_ent)
                    with open(tp, "rb") as f_post:
                        post_sha = hashlib.sha256(f_post.read()).hexdigest()
                    if post_sha != t_sha:
                        msg_toctou = (
                            f"TOCTOU_MUTATION_BLOCKED: Target `{tp}` mutated during verification "
                            f"({t_sha[:12]} != {post_sha[:12]})."
                        )
                        if args.json:
                            print(json.dumps({"status": "FAIL", "code": "TOCTOU_MUTATION_BLOCKED", "detail": msg_toctou}, indent=2))
                        else:
                            print(f"[{msg_toctou}]", file=sys.stderr)
                        return 1
                    rep_t["target"] = tp
                    rep_t["target_sha256"] = t_sha
                    if args.transcript:
                        transcript_errs = attest_subagent_transcript(args.transcript, t_text)
                        rep_t["transcript_attestation_errors"] = transcript_errs
                        for terr in transcript_errs:
                            rep_t["unbacked_claims"].append({"line": 0, "type": "TRANSCRIPT_ATTESTATION_ERROR", "claim": terr})  # type: ignore[union-attr]
                        rep_t["unbacked_count"] = int(rep_t["unbacked_count"]) + len(transcript_errs)  # type: ignore[arg-type]
                    multi_results.append(rep_t)
        except Exception as exc:
            print(f"[EXTRACTION BLOCKED — ABORTED] {exc}", file=sys.stderr)
            return 1

        codes = [
            _report_exit_code(r, strict_provenance=args.strict_provenance, fail_on_tbd=args.fail_on_tbd)
            for r in multi_results
        ]
        overall_rc = 1 if 1 in codes else (3 if 3 in codes else (2 if 2 in codes else 0))
        if args.json:
            overall_status = "PASS" if overall_rc == 0 else ("FAIL" if overall_rc == 1 else "BLOCKED")
            print(
                json.dumps(
                    {
                        "status": overall_status,
                        "exit_code": overall_rc,
                        "target_count": len(multi_results),
                        "targets": {str(r["target"]): r for r in multi_results},
                        "results": multi_results,
                    },
                    indent=2,
                )
            )
        else:
            for i_r, r in enumerate(multi_results):
                if i_r > 0:
                    print()
                _print_human_report(
                    r,
                    str(r["target"]),
                    strict_provenance=args.strict_provenance,
                    fail_on_tbd=args.fail_on_tbd,
                )
        return overall_rc

    single_target = targets[0] if targets else ""
    try:
        target_text = ""
        target_label = "<whitelist>"
        target_sha256 = ""
        excluded_nonauth: List[str] = []

        is_file_target = bool(not args.dump_whitelist and single_target != "-")
        if is_file_target and not os.path.isfile(single_target):
            print(f"[EXTRACTION BLOCKED — ABORTED] Target file not found: {single_target}", file=sys.stderr)
            return 1

        if is_file_target:
            with homunculus_paths.acquire_file_lock(single_target, shared=True, direct_target=True):
                with open(single_target, "rb") as f:
                    raw_target_bytes = f.read()
                target_sha256 = hashlib.sha256(raw_target_bytes).hexdigest()
                target_text = raw_target_bytes.decode("utf-8", errors="replace")
                target_label = single_target

                source_files, excluded_circular, excluded_lessons = collect_source_files(
                    args.sources,
                    single_target,
                    excluded_nonauth_out=excluded_nonauth,
                )
                if not source_files:
                    print("[EXTRACTION BLOCKED — ABORTED] Zero readable non-circular source files found.", file=sys.stderr)
                    return 1
                idx = load_or_build_source_index(
                    source_files,
                    excluded_circular=excluded_circular,
                    excluded_lessons=excluded_lessons,
                    excluded_nonauth=excluded_nonauth,
                    use_cache=use_cache,
                )
                t_dir = os.path.dirname(os.path.abspath(single_target))
                report = audit_target(target_text, idx, target_dir=t_dir, default_entity=def_ent)
                with open(single_target, "rb") as f_post:
                    post_sha256 = hashlib.sha256(f_post.read()).hexdigest()
                if post_sha256 != target_sha256:
                    msg_toctou = (
                        f"TOCTOU_MUTATION_BLOCKED: Target `{single_target}` mutated during verification "
                        f"({target_sha256[:12]} != {post_sha256[:12]})."
                    )
                    if args.json:
                        print(json.dumps({"status": "FAIL", "code": "TOCTOU_MUTATION_BLOCKED", "detail": msg_toctou}, indent=2))
                    else:
                        print(f"[{msg_toctou}]", file=sys.stderr)
                    return 1
                report["target_sha256"] = target_sha256
        else:
            if not args.dump_whitelist and single_target == "-":
                target_text = sys.stdin.read()
                target_label = "<stdin>"
                target_sha256 = hashlib.sha256(target_text.encode("utf-8", errors="replace")).hexdigest()
            source_files, excluded_circular, excluded_lessons = collect_source_files(
                args.sources,
                single_target if single_target else None,
                excluded_nonauth_out=excluded_nonauth,
            )
            if not source_files:
                print("[EXTRACTION BLOCKED — ABORTED] Zero readable non-circular source files found.", file=sys.stderr)
                return 1
            idx = load_or_build_source_index(
                source_files,
                excluded_circular=excluded_circular,
                excluded_lessons=excluded_lessons,
                excluded_nonauth=excluded_nonauth,
                use_cache=use_cache,
            )
            if not args.dump_whitelist:
                report = audit_target(target_text, idx, target_dir=None, default_entity=def_ent)
                report["target_sha256"] = target_sha256
    except Exception as exc:
        print(f"[EXTRACTION BLOCKED — ABORTED] {exc}", file=sys.stderr)
        return 1

    if args.dump_whitelist:
        wl = format_whitelist_summary(idx)
        if args.json:
            print(json.dumps(wl, indent=2))
        else:
            print(f"=== Pre-Draft Verified Whitelist (Run with --target After Drafting for VRF Receipt) | Sources: {wl['sources_checked']} ===")
            ent_str = ", ".join(f"{e['file']}[entity={e['entity']}]" for e in wl["source_entities"][:12])
            if len(wl["source_entities"]) > 12:
                ent_str += f", +{len(wl['source_entities']) - 12} more"
            print(f"Indexed Sources: {ent_str}")
            if wl["fasteners"]:
                print(f"Fasteners ({len(wl['fasteners'])}): {', '.join(wl['fasteners'])}")
            if wl["designators"]:
                print(f"Designators ({len(wl['designators'])}): {', '.join(wl['designators'])}")
            if wl["qualified_quantities"]:
                print(f"Qualified Quantities ({len(wl['qualified_quantities'])}): {', '.join(wl['qualified_quantities'])}")
            if wl["dimensioned_quantities"]:
                print(f"Dimensioned Quantities ({len(wl['dimensioned_quantities'])}): {', '.join(wl['dimensioned_quantities'])}")
            if wl["counted_entities"]:
                print(f"Counted Entities ({len(wl['counted_entities'])}): {', '.join(wl['counted_entities'])}")
            if wl["provenance_warnings"]:
                print("\n[~] SOURCE PROVENANCE ADVISORIES:")
                for pw in wl["provenance_warnings"]:
                    print(f"  - {pw['file']}: {', '.join(pw['reasons'])}")
        if args.strict_provenance and wl["provenance_warning_count"] > 0:
            return 3
        return 0

    if args.transcript:
        transcript_errs = attest_subagent_transcript(args.transcript, target_text)
        report["transcript_attestation_errors"] = transcript_errs
        for terr in transcript_errs:
            report["unbacked_claims"].append({"line": 0, "type": "TRANSCRIPT_ATTESTATION_ERROR", "claim": terr})
        report["unbacked_count"] += len(transcript_errs)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        _print_human_report(
            report,
            target_label,
            strict_provenance=args.strict_provenance,
            fail_on_tbd=args.fail_on_tbd,
        )

    return _report_exit_code(
        report,
        strict_provenance=args.strict_provenance,
        fail_on_tbd=args.fail_on_tbd,
    )


if __name__ == "__main__":
    sys.exit(main())
