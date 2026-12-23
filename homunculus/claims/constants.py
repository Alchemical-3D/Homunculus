"""Claim-verification constants, compiled regexes, unit/qualifier tables, and pure normalizers."""

from __future__ import annotations

import os
import re
from typing import Dict, List, Optional, Tuple

_SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
HOM_ROOT = os.path.abspath(os.path.join(_SCRIPT_DIR, "..", ".."))


_HOMUNCULUS_SCRIPT_BASENAMES_CACHE: Optional[frozenset[str]] = None

def installed_homunculus_script_basenames() -> frozenset[str]:
    """Return lowercase basenames of currently installed Homunculus .py scripts (bare tool name check only)."""
    global _HOMUNCULUS_SCRIPT_BASENAMES_CACHE
    if _HOMUNCULUS_SCRIPT_BASENAMES_CACHE is None:
        found: set[str] = set()
        for sub in ("scripts", "skills", "addons"):
            sub_dir = os.path.join(HOM_ROOT, sub)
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

SORTED_UNIT_PATTERNS = sorted(UNIT_ALIASES.keys(), key=len, reverse=True)

JSON_KEY_UNIT_SUFFIXES: Tuple[Tuple[str, str], ...] = tuple(
    sorted(
        (
            # Ratio / Percentage
            ("_percentage", "%"),
            ("_percent", "%"),
            ("_pct", "%"),
            # Time
            ("_milliseconds", "ms"),
            ("_millisecond", "ms"),
            ("_millis", "ms"),
            ("_ms", "ms"),
            ("_microseconds", "us"),
            ("_microsecond", "us"),
            ("_micros", "us"),
            ("_us", "us"),
            ("_nanoseconds", "ns"),
            ("_nanosecond", "ns"),
            ("_ns", "ns"),
            ("_seconds", "s"),
            ("_second", "s"),
            ("_secs", "s"),
            ("_sec", "s"),
            ("_s", "s"),
            ("_minutes", "min"),
            ("_minute", "min"),
            ("_mins", "min"),
            ("_min", "min"),
            ("_hours", "hr"),
            ("_hour", "hr"),
            ("_hrs", "hr"),
            ("_hr", "hr"),
            # Length / Area / Volume / Flow
            ("_micrometers", "um"),
            ("_micrometer", "um"),
            ("_microns", "um"),
            ("_micron", "um"),
            ("_um", "um"),
            ("_millimeters", "mm"),
            ("_millimeter", "mm"),
            ("_mm", "mm"),
            ("_centimeters", "cm"),
            ("_centimeter", "cm"),
            ("_cm", "cm"),
            ("_kilometers", "km"),
            ("_kilometer", "km"),
            ("_km", "km"),
            ("_pixels", "px"),
            ("_pixel", "px"),
            ("_px", "px"),
            ("_mm2", "mm2"),
            ("_cm2", "cm2"),
            ("_cm3", "cm3"),
            ("_mm3", "mm3"),
            ("_ml", "ml"),
            ("_lpm", "l/min"),
            ("_scfm", "scfm"),
            ("_cfm", "cfm"),
            # Mass / Torque / Pressure / Thermal / Angle
            ("_milligrams", "mg"),
            ("_mg", "mg"),
            ("_kilograms", "kg"),
            ("_kg", "kg"),
            ("_ounces", "oz"),
            ("_oz", "oz"),
            ("_pounds", "lb"),
            ("_lbs", "lb"),
            ("_lb", "lb"),
            ("_nm", "nm"),
            ("_kpa", "kpa"),
            ("_mpa", "mpa"),
            ("_gpa", "gpa"),
            ("_mbar", "mbar"),
            ("_bar", "bar"),
            ("_psi", "psi"),
            ("_pa", "pa"),
            ("_celsius", "degc"),
            ("_degc", "degc"),
            ("_fahrenheit", "degf"),
            ("_degf", "degf"),
            ("_degrees", "deg"),
            ("_deg", "deg"),
            # Electrical / RF
            ("_millivolts", "mv"),
            ("_mv", "mv"),
            ("_kv", "kv"),
            ("_volts", "v"),
            ("_volt", "v"),
            ("_vdc", "v"),
            ("_vac", "v"),
            ("_milliamps", "ma"),
            ("_ma", "ma"),
            ("_ua", "ua"),
            ("_amperes", "a"),
            ("_amps", "a"),
            ("_amp", "a"),
            ("_watts", "w"),
            ("_watt", "w"),
            ("_mw", "mw"),
            ("_kw", "kw"),
            ("_wh", "wh"),
            ("_mah", "mah"),
            ("_ah", "ah"),
            ("_megohm", "megohm"),
            ("_kohms", "kohm"),
            ("_kohm", "kohm"),
            ("_mohm", "mohm"),
            ("_ohms", "ohm"),
            ("_ohm", "ohm"),
            ("_pf", "pf"),
            ("_nf", "nf"),
            ("_uf", "uf"),
            ("_uh", "uh"),
            ("_mh", "mh"),
            ("_ghz", "ghz"),
            ("_mhz", "mhz"),
            ("_khz", "khz"),
            ("_hz", "hz"),
            ("_dbm", "dbm"),
            ("_dbi", "dbi"),
            ("_db", "db"),
            ("_awg", "awg"),
            # Speed / Data / Count
            ("_rpm", "rpm"),
            ("_gbps", "gbps"),
            ("_mbps", "mbps"),
            ("_kbps", "kbps"),
            ("_bps", "bps"),
            ("_kb", "kb"),
            ("_mb", "mb"),
            ("_gb", "gb"),
            ("_words", "words"),
        ),
        key=lambda item: len(item[0]),
        reverse=True,
    )
)

JSON_EXACT_UNIT_KEYS: Dict[str, str] = {
    "percent": "%",
    "percentage": "%",
    "milliseconds": "ms",
    "microseconds": "us",
    "nanoseconds": "ns",
    "seconds": "s",
    "minutes": "min",
    "hours": "hr",
    "millimeters": "mm",
    "centimeters": "cm",
    "pixels": "px",
    "kilograms": "kg",
    "volts": "v",
    "amps": "a",
    "watts": "w",
    "ohms": "ohm",
    "hertz": "hz",
    "rpm": "rpm",
}

_JSON_S_EXCLUDED_PREFIX_TOKENS: Set[str] = {
    "tier",
    "size",
    "class",
    "bucket",
    "grade",
    "group",
    "type",
    "level",
    "rank",
    "mode",
    "plan",
    "sku",
    "part",
    "model",
    "version",
    "rev",
}


def json_key_to_canonical_unit(raw_key: str) -> Optional[str]:
    """Map an unambiguous unit-bearing JSON key name to its canonical unit, or None."""
    key = (raw_key or "").strip().lower().replace("-", "_")
    if not key:
        return None
    if key in JSON_EXACT_UNIT_KEYS:
        return JSON_EXACT_UNIT_KEYS[key]
    for suffix, canon_unit in JSON_KEY_UNIT_SUFFIXES:
        if key.endswith(suffix) and len(key) > len(suffix):
            if suffix == "_s":
                last_tok = key[:-2].rsplit("_", 1)[-1]
                if last_tok in _JSON_S_EXCLUDED_PREFIX_TOKENS:
                    return None
            return canon_unit
    return None

UNIT_REGEX_STR = "|".join(re.escape(u) for u in SORTED_UNIT_PATTERNS)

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

SHORE_RE = re.compile(r"\b(?:Shore\s*)?(75|80|85|90|95|98)[AD]\b|\bShore\s*\d{2}[AD]\b", re.IGNORECASE)

METRIC_FASTENER_RE = re.compile(
    r"\b(M\d+(?:\.\d+)?(?:\s*[x×]\s*\d+(?:\.\d+)?)+(?:\s*mm)?)\b", re.IGNORECASE
)

DESIGNATOR_RE = re.compile(
    r"\b(Cat(?:5e|6A?|7|8)|OS[12]|OM[1-5]|CMP|CMR|LSZH|OFNP|OFNR|RJ45|SFP\+|QSFP28|"
    r"PTFE|FEP|PEEK|PEI|Ultem|6061(?:-T6)?|7075(?:-T6)?|"
    r"TO-\d+[A-Z]*|SOT-\d+[A-Z0-9-]*|SOIC-\d+|QFN-\d+|DFN-\d+|D2?PAK|PowerPAK|"
    r"Loctite\s+\d+[A-Z]*|TPN\d+|BF\d+|(?:MB\s+)?P/N\s+[A-Za-z0-9-]+|"
    r"GPIO\d+|P[A-K]\d{1,2}|PC4-M\d+|NEMA\s*\d+|1/8[- ]NPT|"
    r"(?:2510|3010|4010|4020|5015|5020|12032|1515|2020|2040|3030|4040)(?=\s*(?:mm\s+)?(?:fan|blower|axial|extrusion|profile|frame)s?\b))\b",
    re.IGNORECASE,
)

UNDERSPECIFIED_STEP_FASTENER_RE = re.compile(
    r"\b(?:using|with|install|insert|seat|thread|fasten|secure\s+with)\s+(?:\(\d+\)\s+|\d+x?\s+)?(M\d+\s+(?:screws?|bolts?|shcs|bhcs|fhcs))\b",
    re.IGNORECASE,
)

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

BACKTICK_RE = re.compile(r"`([^`\n]{1,120})`")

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

CALC_MARKER_RE = re.compile(r"\[CALC:\s*([^\]]+?)\s*\]", re.IGNORECASE)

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

MARKDOWN_EXTENSIONS = frozenset({".md", ".markdown"})

def is_markdown_path(fp: str) -> bool:
    return os.path.splitext(fp)[1].lower() in MARKDOWN_EXTENSIONS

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

DERIVATIVE_RENDER_EXTENSIONS = {".svg", ".html"}

CODE_SOURCE_EXTENSIONS = {".py", ".sh", ".js", ".ts", ".c", ".h", ".cpp", ".hpp"}

def map_qualifier_group(raw_q: str) -> Optional[str]:
    ql = re.sub(r"\s+", " ", raw_q.lower().strip())
    for grp, syns in QUALIFIER_GROUPS:
        if ql in syns:
            return grp
    return None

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

def canonicalize_entity_token(raw_token: str) -> str:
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
