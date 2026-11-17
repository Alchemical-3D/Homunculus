---
type: diagram-blueprint
blueprint_id: benchmark_progression
aliases: [benchmark-progression, benchmark_dashboard, graph_benchmark]
status: Active
last_verified: 2026-11-16
---

# 📊 Multi-Version Benchmark Progression Dashboard Blueprint (`benchmark_progression`)

Standardized Homunculus Visual Studio reference blueprint for **multi-version benchmark progression charts, KPI telemetry dashboards, and time-series engineering scorecards** using semantic palette tokens from `templates/diagrams/Diagram_Palettes.json` or `<memory_root>/Templates/Color_Palettes/`.

> [!NOTE]
> **Renderer Binding Status**: Auto-discovered by `skills/visual-studio/scripts/render_diagram.py --list-blueprints` via the `json diagram_spec` block below. Until a `render_benchmark_progression()` handler is wired into sealed `BUILTIN_RING1` `render_diagram.py`, generate SVGs directly using the deterministic layout geometry and vector builder pattern in Section 4, then rasterize via `rsvg-convert -w 2400 -o <chart>.png <chart>.svg` (or `format_image.py` for drop-shadow showcase cards) and visually inspect the PNG before finalizing.

---

## 1. When to Use This Archetype
- **Version-by-Version Suite Progression (`v0.Y.Z`)**: Tracking accuracy controls, unit-test coverage growth, memory/context budgets against hard ceilings, and wall-clock/cold-start speed across tagged releases.
- **Sidecar / Inference Service Scorecards**: Plotting cumulative quota/tokens saved, epoch pass/heal/fail quality stacked bars, calibration error (`MAPE %`), VRAM/RAM headroom floors, and per-task execution latency.
- **Before/After Remediation Curves**: Visualizing multi-run performance inflections alongside explicit trade-off advisories.

---

## 2. Structural Layout & Anti-Defect Rules (Locked)

### Canvas & Card Geometry (`1800 × 1140` ViewBox)
1. **Top Gradient Banner (`y=24, h=86, rx=14`)**: Full-width horizontal gradient (`banner_grad_start -> banner_grad_mid -> primary/crimson accent`), left title (`25px` bold) + subtitle (`13.5px` muted), and right pill status badge (`w=214, h=38, rx=19`).
2. **4-Card KPI Strip (`y=126, h=88, gap=18`)**: Equal-width cards (`card_bg_primary` fill, `structural_border` stroke) with a `6px` vertical accent bar along the left edge (`pass`, `cyan`, `primary_accent`, `warn`), uppercase category label (`11.5px`), monospace headline delta (`20px` bold), and 1-line context subtitle (`12px`).
3. **2×2 Plot Grid (`w=860, h=376` per panel, `gap=24/18`)**:
   - Header strip (`h=46`) with semantic status dot (`r=5.5`), panel title (`15.5px` bold), and axis/polarity hint (`11.5px` muted).
   - Inner recessed chart plot container (`card_bg_recessed`, inset `18px`, `rx=10`) with horizontal gridlines (`4–5` intervals), top-left inline legend (`y + 78`), and monospace tick labels (`11px`).
   - Supported panel chart modes:
     - `dual_line_area`: Two continuous series with subtle vertical alpha area fill (`0.28 -> 0.02`) and dashed hard ceiling/floor lines.
     - `bar_plus_line`: Vertical volume bars (`opacity=0.26`, e.g., test count) paired with a primary latency trend line on a dual Y-axis.
     - `stacked_pct_bar`: Horizontal 100%-normalized stacked bars comparing discrete epochs (`Clean %` / `Auto-Healed %` / `Corrected %` + right-aligned `Usable %`).
     - `dual_axis_comparison`: Correlated trade-off curves (e.g., calibration error `%` left axis vs. free memory headroom right axis + minimum safety floor line).
4. **Bottom Engineering Takeaway Banner (`y=1026, h=86`) + Footer (`y=1128`)**: Recessed full-width box summarizing verified zero-regression invariants and key trade-offs, followed by a `10.5px` monospace source-file provenance line (`<repo>/.../*.jsonl`).

### Anti-Collision & Visual Polish Laws
1. **Anchor Bar Value Labels Near Bar Base (`py + ph - 8`)**: In `bar_plus_line` panels, place bar integers near the bottom axis instead of bar tops (`by - 6` or `by + 16`) so trend lines crossing bar tops never intersect bar labels.
2. **Keep Trend Labels Off Curves & Y-Axes**:
   - Offset the first X-point label `+18px` to `+24px` right when near a left Y-axis tick label (`0` / `120%`).
   - Alternate above/below (`dy=-12` vs `dy=+17`) or shift horizontally (`dx=-16..-24`) on steep slopes and final X-points so multi-series annotations stay separated.
3. **No Hand-Typed Extrapolation**: Populate every plotted point and KPI delta directly from recorded JSON/JSONL benchmark artifacts; omit missing series points (`null` -> broken line segment gap) rather than interpolating unmeasured runs.
4. **Post-Render Inspection Gate**: Always view the rasterized PNG (`2400px` wide via `rsvg-convert`) before delivery to verify zero label clipping or line-over-text collisions.

---

## 3. Semantic Palette Token Mapping

Read tokens dynamically from `templates/diagrams/Diagram_Palettes.json` (or `<memory_root>/Templates/Color_Palettes/*.md`). Avoid hardcoding raw hex values inside data specs—reference semantic roles (`primary`, `cyan`, `pass`, `warn`, `alert`, `purple`, `orange`):

| Visual Element | `default_dark` | Custom Brand Dark (`alchemical_dark`) | `default_light` |
| :--- | :--- | :--- | :--- |
| Canvas Background (`canvas_bg`) | `#0F141C` | `#1E1E24` | `#F8FAFC` |
| Panel Card Surface (`card_bg_primary` / `_alt`) | `#1D2636` / `#18202E` | `#282830` / `#24242C` | `#FFFFFF` / `#E2E8F0` |
| Recessed Plot Backdrop (`card_bg_recessed`) | `#111722` | `#141417` | `#F8FAFC` |
| Primary Series / Highlight (`primary_accent`) | `#38BDF8` | `#FF3985` | `#0284C7` |
| Secondary / Contrast Series (`secondary_accent`) | `#A78BFA` | `#38BDF8` / `#4DA3FF` | `#7C3AED` |
| Pass / Growth Metric (`status_pass`) | `#34D399` | `#2ECC71` / `#68A888` | `#059669` |
| Ceiling / Warning / Calibration (`status_warn`) | `#FBBF24` | `#F2C258` / `#E0AC3E` | `#D97706` |
| Alert / Regression (`status_alert`) | `#F87171` | `#C90448` / `#D63855` | `#DC2626` |

---

## 4. Declarative JSON Spec Skeleton (`diagram_spec`)

*(Illustrative schema skeleton showing required fields and chart panel variants — substitute live source-backed metrics from your benchmark history JSONL.)*

```json diagram_spec
{
  "archetype": "benchmark_progression",
  "title": "SYSTEM BENCHMARK PROGRESSION (v0.1.0 -> v0.3.0)",
  "subtitle": "Full-Suite Telemetry Across Tagged Baselines • Zero Regressions",
  "badge": "3 VERSIONS PINNED",
  "width": 1800,
  "height": 1140,
  "kpi_cards": [
    {
      "label": "Accuracy & Safety",
      "value": "100% Controls · 0 FP",
      "sub": "All safety and claim gates passing across versions",
      "style": "pass"
    },
    {
      "label": "Automated Unit Tests",
      "value": "40 -> 80 (+100.0%)",
      "sub": "100% pass rate with zero skipped assertions",
      "style": "cyan"
    },
    {
      "label": "Context Footprint",
      "value": "20,000 -> 13,500 B (-32.5%)",
      "sub": "Expanded prompt headroom beneath ceiling",
      "style": "primary"
    },
    {
      "label": "Suite Wall-Clock",
      "value": "24.0s -> 8.0s (-66.7%)",
      "sub": "Lower end-to-end runtime at higher test volume",
      "style": "warn"
    }
  ],
  "x_labels": ["v0.1.0", "v0.2.0", "v0.3.0"],
  "panels": [
    {
      "id": "panel_a",
      "title": "A. Context Footprint vs. Ceiling",
      "subtitle": "Measured Bytes Across Versions (Lower = More Headroom)",
      "chart_type": "dual_line_area",
      "style": "primary",
      "y_left": {"min": 10000, "max": 24000, "unit": "B"},
      "ceilings": [{"value": 22000, "label": "Hard Cap: 22.0k B", "style": "warn"}],
      "series": [
        {"name": "Primary Manifest (B)", "style": "cyan", "values": [21000, 20500, 14800]},
        {"name": "Combined Rules (B)", "style": "primary", "values": [20000, 19500, 13500]}
      ]
    },
    {
      "id": "panel_b",
      "title": "B. Wall-Clock Speed vs. Unit Test Growth",
      "subtitle": "Suite Seconds (Left) vs. 100%-Pass Tests (Right)",
      "chart_type": "bar_plus_line",
      "style": "warn",
      "y_left": {"min": 0, "max": 30, "unit": "s"},
      "y_right": {"min": 0, "max": 100, "unit": "tests"},
      "bars": {"name": "Unit Tests (100% PASS)", "style": "pass", "values": [40, 60, 80]},
      "series": [{"name": "Wall-Clock (s)", "style": "warn", "values": [24.0, 14.5, 8.0]}]
    },
    {
      "id": "panel_c",
      "title": "C. Offload Quality Across Epochs",
      "subtitle": "Clean + Auto-Healed = Usable Output Rate",
      "chart_type": "stacked_pct_bar",
      "style": "cyan",
      "epochs": [
        {"label": "Epoch 1", "n": 50, "clean_pct": 70.0, "healed_pct": 6.0, "corr_pct": 24.0, "usable_pct": 76.0},
        {"label": "Epoch 2", "n": 80, "clean_pct": 66.0, "healed_pct": 20.0, "corr_pct": 14.0, "usable_pct": 86.0}
      ]
    },
    {
      "id": "panel_d",
      "title": "D. Calibration Error & Memory Headroom",
      "subtitle": "MAPE % (Left, Lower=Better) vs. Free VRAM (Right)",
      "chart_type": "dual_axis_comparison",
      "style": "pass",
      "y_left": {"min": 0, "max": 120, "unit": "%"},
      "y_right": {"min": 0, "max": 8, "unit": "GiB"},
      "floors": [{"axis": "right", "value": 2.0, "label": "Min Floor: 2.0 GiB", "style": "pass"}],
      "series": [
        {"name": "ETA MAPE (%)", "axis": "left", "style": "orange", "values": [95.0, 28.0, 18.0]},
        {"name": "Free VRAM (GiB)", "axis": "right", "style": "pass", "values": [2.2, 3.1, 6.0]}
      ]
    }
  ],
  "takeaway_title": "ARCHITECTURE TAKEAWAY",
  "takeaway_lines": [
    "1. Quality & Safety Invariant: Zero regressions across controls while doubling test volume.",
    "2. Efficiency Inflection: Context overhead fell 32.5% and suite runtime fell 66.7%."
  ],
  "footer_source": "Source: benchmark_history.jsonl (latest tagged release)"
}
```

---

## 5. Vector SVG Generation & Rasterization Pattern

1. **SVG Coordinate Primitives (`1800 × 1140`)**:
   - Linear X mapping: `map_x(i, n, px, pw) = px + (i / max(n - 1, 1)) * pw`
   - Inverted SVG Y mapping: `map_y(v, vmin, vmax, py, ph) = py + ph - ((v - vmin) / (vmax - vmin)) * ph`
   - Area fill polygon: polyline points plus `({last_x}, {py + ph})` and `({first_x}, {py + ph})` referencing `<linearGradient>` alpha fade (`0.26 -> 0.02`).
   - Hollow point markers: `<circle r="5.5" fill="{card_bg_recessed}" stroke="{series_color}" stroke-width="2.4"/>` drawn above path segments so curves never bleed into marker interiors.
2. **Raster Export Command (`2400px` crisp PNG)**:
   ```bash
   rsvg-convert -w 2400 -o chart.png chart.svg
   # Optional rounded drop-shadow GitHub/doc card wrapper:
   python3 <HOMUNCULUS_ROOT>/skills/doc-and-card-studio/scripts/format_image.py chart.png -o chart_card.png
   ```
