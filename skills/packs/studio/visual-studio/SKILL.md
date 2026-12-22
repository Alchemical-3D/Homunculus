---
name: visual-studio
description: Publication-grade SVG engineering diagrams, rounded-corner showcase image cards, and repository documentation/BOM/link audits via render_diagram.py, format_image.py, and audit_repo_docs.py.
---

# Visual & Documentation Studio (`visual-studio`)

Governs deterministic SVG engineering diagrams ([`render_diagram.py`](scripts/render_diagram.py)), showcase image cards ([`format_image.py`](scripts/format_image.py)), and repository Markdown/BOM/link audits ([`audit_repo_docs.py`](scripts/audit_repo_docs.py)) under **`1. Accuracy & Truth -> 2. Efficiency -> 3. Data Safety -> 4. Speed`**.

---

## 1. Pre-Flight Foundation Checks

1. **Verify Source Claims First:** Every pin, dimension, fastener count, print setting, or metric in a diagram, README, BOM, or Assembly Guide must trace to verified workspace sources (`homunculus_verify`) or carry an explicit `[TBD: <missing_variable>]` / `[TBD: CONFLICT — <A> vs <B>]` marker.
2. **Modular Docs & Templates:** Read [`references/doc_templates.md`](references/doc_templates.md) before drafting `README.md`, `BOM.md`, `Print_Settings.md`, or `Assembly_Guide.md`. In GFM alerts (`> [!NOTE]`, `> [!WARNING]`, etc.) with a bold title line, insert an empty `>` line between the title and body.
3. **Diagram Archetypes:** `layered_architecture`, `column_dataflow`, `hardware_pinout_pneumatic`, `comparison_matrix`, `spatial_topology`.
4. **Deferred Rendering:** Batch SVG/PNG renders and doc audits in `pre-commit-gate` unless explicitly requested during the current turn.

---

## 2. Verification Gates & Commands

### Gate 1 — SVG Diagrams (`render_diagram.py`)
```bash
python3 <HOMUNCULUS_ROOT>/skills/visual-studio/scripts/render_diagram.py --list-palettes
python3 <HOMUNCULUS_ROOT>/skills/visual-studio/scripts/render_diagram.py --list-blueprints
python3 <HOMUNCULUS_ROOT>/skills/visual-studio/scripts/render_diagram.py \
  --spec path/to/diagram_spec.json --palette default_dark --output path/to/diagram.svg --strict
# Optional 300 DPI PNG + showcase card (requires resvg/rsvg-convert/inkscape + Pillow)
python3 <HOMUNCULUS_ROOT>/skills/visual-studio/scripts/render_diagram.py \
  --spec path/to/diagram_spec.json --output path/to/diagram.svg --png --github-card
```

### Gate 2 — Showcase Image Cards (`format_image.py`)
```bash
python3 <HOMUNCULUS_ROOT>/skills/visual-studio/scripts/format_image.py input.png -o docs/images/card_Formatted.png
python3 <HOMUNCULUS_ROOT>/skills/visual-studio/scripts/format_image.py left.png right.png --combine -o docs/images/pair_Formatted.png
python3 <HOMUNCULUS_ROOT>/skills/visual-studio/scripts/format_image.py --inspect docs/images/
```

### Gate 3 — Repository Markdown & Link Audit (`audit_repo_docs.py`)
```bash
python3 <HOMUNCULUS_ROOT>/skills/visual-studio/scripts/audit_repo_docs.py /path/to/repo
python3 <HOMUNCULUS_ROOT>/skills/visual-studio/scripts/audit_repo_docs.py /path/to/repo --skip-image-check
```
*(Also callable via `homunculus_audit(mode="repo_docs", repo="<repo>")`.)*

---

## 3. Stop & Escalation Conditions

- **Diagram `--strict` warnings (`TEXT OVERFLOW`, overlap, wire collision):** Adjust JSON spec dimensions/waypoints until warnings reach `0`.
- **Doc audit `[FAIL]` (broken relative link, malformed GFM alert):** Fix before committing.
- **Missing optional `Pillow`/`numpy`:** Scripts fall back to stdlib inspection or exit cleanly with an actionable install hint.
