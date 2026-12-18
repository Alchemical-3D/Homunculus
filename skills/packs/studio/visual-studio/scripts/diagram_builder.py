"""SVG markup primitives, semantic card builder, and Manhattan routing geometry for Visual Studio."""

from __future__ import annotations

import html
import re
from typing import Any, Dict, List, Optional, Tuple


def esc(text: Any) -> str:
    return html.escape(str(text), quote=True)

def best_header_text(bg_hex: str, dark_ink: str = "#1D2021", light_ink: str = "#FFFFFF") -> str:
    h = str(bg_hex).strip().lstrip("#")
    if len(h) == 6:
        try:
            r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            return dark_ink if lum > 0.52 else light_ink
        except ValueError:
            pass
    return light_ink

def strip_inline_markup(text: str) -> str:
    return re.sub(r"\*\*(.+?)\*\*", r"\1", str(text))

def render_inline_markup(text: str, bold_fill: str = "") -> str:
    parts = re.split(r"(\*\*.+?\*\*)", str(text))
    fill_attr = f' fill="{bold_fill}"' if bold_fill else ""
    out: List[str] = []
    for part in parts:
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            out.append(f'<tspan font-weight="bold"{fill_attr}>{esc(part[2:-2])}</tspan>')
        else:
            out.append(esc(part))
    return "".join(out)

def resolve_style_colors(
    palette: Dict[str, Any], style_name: str
) -> Tuple[str, str, str, str]:
    """
    Returns (border_hex, header_fill_hex, card_fill_hex, header_text_hex)
    for a semantic style token ('primary', 'secondary', 'tertiary', 'pass', 'warn', 'alert', 'neutral').
    """
    s = (style_name or "primary").lower()
    card_bg = palette["card_bg_primary"]
    dark_ink = palette.get("card_bg_recessed", "#1D2021") if palette.get("mode", "dark") == "dark" else "#141417"

    if s == "primary":
        hdr = palette["primary_accent"]
        return hdr, hdr, card_bg, best_header_text(hdr, dark_ink)
    if s == "secondary":
        hdr = palette["secondary_accent"]
        return hdr, hdr, card_bg, best_header_text(hdr, dark_ink)
    if s == "tertiary":
        hdr = palette["tertiary_accent"]
        return hdr, hdr, palette["card_bg_secondary"], best_header_text(hdr, dark_ink)
    if s == "pass":
        hdr = palette["status_pass"]
        return hdr, hdr, palette.get("status_pass_bg", card_bg), best_header_text(hdr, dark_ink)
    if s == "warn":
        hdr = palette["status_warn"]
        return hdr, hdr, palette.get("status_warn_bg", card_bg), best_header_text(hdr, dark_ink)
    if s == "alert":
        hdr = palette["status_alert"]
        return hdr, hdr, palette.get("status_alert_bg", card_bg), best_header_text(hdr, dark_ink)
    return (
        palette["structural_border"],
        palette["card_bg_secondary"],
        card_bg,
        palette["text_bright"],
    )

class DiagramBuilder:
    def __init__(self, width: int, height: int, palette: Dict[str, Any]):
        self.width = width
        self.height = height
        self.p = palette
        self.warnings: List[str] = []
        self.schema_errors: List[str] = []
        self.layer_bg: List[str] = []
        self.layer_cards: List[str] = []
        self.layer_connectors: List[str] = []
        self.layer_pills: List[str] = []

    def check_fit(self, text: str, max_px: float, font_size: int, context: str) -> None:
        clean = strip_inline_markup(text)
        avg_char_px = font_size * 0.56
        est_px = len(clean) * avg_char_px
        if est_px > max_px:
            self.warnings.append(
                f"[LAYOUT WARNING] {context}: text ({len(clean)} chars, ~{int(est_px)}px) "
                f"exceeds available width ({int(max_px)}px): '{clean[:48]}...'"
            )

    def build_defs(self) -> str:
        p = self.p
        markers = {
            "primary": p["primary_accent"],
            "secondary": p["secondary_accent"],
            "tertiary": p["tertiary_accent"],
            "pass": p["status_pass"],
            "warn": p["status_warn"],
            "alert": p["status_alert"],
            "neutral": p["structural_border"],
        }
        marker_xml = []
        for name, color in markers.items():
            marker_xml.append(
                f'    <marker id="arrow-{name}" viewBox="0 0 12 12" refX="10" refY="6" '
                f'markerWidth="8" markerHeight="8" orient="auto-start-reverse">\n'
                f'      <path d="M 1 2 L 10 6 L 1 10 z" fill="{color}"/>\n'
                f"    </marker>"
            )
        return f"""  <defs>
    <linearGradient id="banner-grad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{p['banner_grad_start']}"/>
      <stop offset="55%" stop-color="{p['banner_grad_mid']}"/>
      <stop offset="100%" stop-color="{p['banner_grad_end']}"/>
    </linearGradient>
    <filter id="card-shadow" x="-4%" y="-4%" width="108%" height="112%">
      <feDropShadow dx="0" dy="3" stdDeviation="4" flood-color="#000000" flood-opacity="0.22"/>
    </filter>
    <filter id="pill-shadow" x="-8%" y="-8%" width="116%" height="120%">
      <feDropShadow dx="0" dy="1" stdDeviation="2" flood-color="#000000" flood-opacity="0.28"/>
    </filter>
{chr(10).join(marker_xml)}
  </defs>"""

    def add_banner(self, title: str, subtitle: str, badge: str = "") -> int:
        p = self.p
        banner_h = 84
        self.layer_bg.append(
            f'    <rect x="0" y="0" width="{self.width}" height="{self.height}" fill="{p["canvas_bg"]}"/>'
        )
        self.layer_bg.append(
            f'    <rect x="24" y="18" width="{self.width - 48}" height="{banner_h}" rx="10" '
            f'fill="url(#banner-grad)" stroke="{p["primary_accent"]}" stroke-width="1.5" filter="url(#card-shadow)"/>'
        )
        self.layer_bg.append(
            f'    <text x="48" y="54" font-family="{p["font_stack"]}" font-size="23" '
            f'font-weight="bold" fill="{p["banner_text"]}">{esc(title)}</text>'
        )
        self.layer_bg.append(
            f'    <text x="48" y="82" font-family="{p["font_stack"]}" font-size="14" '
            f'fill="{p["banner_subtext"]}">{esc(subtitle)}</text>'
        )
        if badge:
            bw = max(140, len(badge) * 9 + 34)
            bx = self.width - 48 - bw
            self.layer_bg.append(
                f'    <rect x="{bx}" y="38" width="{bw}" height="36" rx="18" '
                f'fill="{p["card_bg_recessed"]}" stroke="{p["primary_accent"]}" stroke-width="1.5"/>'
            )
            self.layer_bg.append(
                f'    <text x="{bx + bw / 2}" y="61" text-anchor="middle" '
                f'font-family="{p["mono_stack"]}" font-size="13" font-weight="bold" '
                f'fill="{p["text_bright"]}">{esc(badge)}</text>'
            )
        return 18 + banner_h + 22

    def add_footer(self, left_text: str, right_text: str) -> None:
        p = self.p
        fy = self.height - 16
        self.layer_bg.append(
            f'    <text x="32" y="{fy}" font-family="{p["font_stack"]}" font-size="12" '
            f'fill="{p["text_muted"]}">{esc(left_text)}</text>'
        )
        self.layer_bg.append(
            f'    <text x="{self.width - 32}" y="{fy}" text-anchor="end" '
            f'font-family="{p["font_stack"]}" font-size="12" '
            f'fill="{p["text_muted"]}">{esc(right_text)}</text>'
        )

    def add_pill(self, cx: float, cy: float, label: str, style: str = "primary") -> None:
        if not label:
            return
        p = self.p
        border_col, _, _, _ = resolve_style_colors(p, style)
        pw = max(84, len(label) * 7.6 + 24)
        ph = 24
        px = cx - pw / 2
        py = cy - ph / 2
        self.layer_pills.append(
            f'    <rect x="{px:.1f}" y="{py:.1f}" width="{pw:.1f}" height="{ph}" rx="12" '
            f'fill="{p["pill_bg"]}" stroke="{border_col}" stroke-width="1.5" filter="url(#pill-shadow)"/>'
        )
        self.layer_pills.append(
            f'    <text x="{cx:.1f}" y="{cy + 4.5:.1f}" text-anchor="middle" '
            f'font-family="{p["font_stack"]}" font-size="12" font-weight="bold" '
            f'fill="{p["pill_text"]}">{esc(label)}</text>'
        )

    def add_connector(
        self,
        points: List[Tuple[float, float]],
        style: str = "primary",
        label: str = "",
        dashed: bool = False,
        pill_pos: Optional[Tuple[float, float]] = None,
    ) -> None:
        p = self.p
        border_col, _, _, _ = resolve_style_colors(p, style)
        marker_key = style.lower() if style.lower() in (
            "primary", "secondary", "tertiary", "pass", "warn", "alert"
        ) else "neutral"
        pts_str = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
        dash_attr = ' stroke-dasharray="6,4"' if dashed else ""
        self.layer_connectors.append(
            f'    <polyline points="{pts_str}" fill="none" stroke="{border_col}" '
            f'stroke-width="2.4"{dash_attr} marker-end="url(#arrow-{marker_key})"/>'
        )
        if label:
            if pill_pos:
                cx, cy = pill_pos
            elif len(points) >= 4:
                cx = (points[1][0] + points[2][0]) / 2
                cy = (points[1][1] + points[2][1]) / 2
            else:
                cx = (points[0][0] + points[-1][0]) / 2
                cy = (points[0][1] + points[-1][1]) / 2
            self.add_pill(cx, cy, label, style)

    def render_card(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        title: str,
        lines: List[str],
        badge: str = "",
        style: str = "primary",
        subtitle: str = "",
    ) -> None:
        p = self.p
        border_col, hdr_fill, card_fill, hdr_text = resolve_style_colors(p, style)
        hdr_h = 44 if subtitle else 34
        self.layer_cards.append(
            f'    <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="8" '
            f'fill="{card_fill}" stroke="{border_col}" stroke-width="1.8" filter="url(#card-shadow)"/>'
        )
        self.layer_cards.append(
            f'    <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{hdr_h}" rx="8" fill="{hdr_fill}"/>'
        )
        self.layer_cards.append(
            f'    <rect x="{x:.1f}" y="{y + hdr_h - 8:.1f}" width="{w:.1f}" height="8" fill="{hdr_fill}"/>'
        )

        badge_reserve = (len(badge) * 7.5 + 28) if badge else 0
        self.check_fit(title, w - 28 - badge_reserve, 14, f"Card '{title}' header")

        self.layer_cards.append(
            f'    <text x="{x + 14:.1f}" y="{y + 22:.1f}" font-family="{p["font_stack"]}" '
            f'font-size="14" font-weight="bold" fill="{hdr_text}">{esc(title)}</text>'
        )
        if subtitle:
            self.layer_cards.append(
                f'    <text x="{x + 14:.1f}" y="{y + 38:.1f}" font-family="{p["font_stack"]}" '
                f'font-size="11.5" fill="{hdr_text}" opacity="0.92">{esc(subtitle)}</text>'
            )

        if badge:
            bw = max(58, len(badge) * 7.2 + 18)
            bx = x + w - bw - 10
            by = y + 7
            self.layer_cards.append(
                f'    <rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="20" rx="10" '
                f'fill="{p["card_bg_recessed"]}" stroke="{border_col}" stroke-width="1"/>'
            )
            self.layer_cards.append(
                f'    <text x="{bx + bw / 2:.1f}" y="{by + 14:.1f}" text-anchor="middle" '
                f'font-family="{p["mono_stack"]}" font-size="10.5" font-weight="bold" '
                f'fill="{p["text_bright"]}">{esc(badge)}</text>'
            )

        ty = y + hdr_h + 22
        for line in lines:
            self.check_fit(line, w - 28, 12, f"Card '{title}' line")
            if ty > y + h - 8:
                self.warnings.append(
                    f"[LAYOUT WARNING] Card '{title}': vertical line overflow (y={int(ty)} > card_bottom={int(y+h)})."
                )
            markup = render_inline_markup(line, bold_fill=p["text_bright"])
            self.layer_cards.append(
                f'    <text x="{x + 14:.1f}" y="{ty:.1f}" font-family="{p["font_stack"]}" '
                f'font-size="12.5" fill="{p["text_primary"]}">{markup}</text>'
            )
            ty += 21

    def to_svg(self) -> str:
        return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {self.height}" width="{self.width}" height="{self.height}">
{self.build_defs()}
  <g id="layer-backgrounds">
{chr(10).join(self.layer_bg)}
  </g>
  <g id="layer-cards">
{chr(10).join(self.layer_cards)}
  </g>
  <g id="layer-connectors">
{chr(10).join(self.layer_connectors)}
  </g>
  <g id="layer-pills">
{chr(10).join(self.layer_pills)}
  </g>
</svg>
"""

def rect_port(
    rect: Tuple[float, float, float, float], side: str, offset: float = 0.0
) -> Tuple[float, float]:
    x, y, w, h = rect
    s = (side or "bottom").lower()
    if s == "top":
        return (x + w / 2.0 + offset, y)
    if s == "bottom":
        return (x + w / 2.0 + offset, y + h)
    if s == "left":
        return (x, y + h / 2.0 + offset)
    if s == "right":
        return (x + w, y + h / 2.0 + offset)
    return (x + w / 2.0 + offset, y + h / 2.0)

def segment_hits_rect(
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    rect: Tuple[float, float, float, float],
    pad: float = 2.0,
) -> bool:
    rx, ry, rw, rh = rect
    x_min, x_max = rx + pad, rx + rw - pad
    y_min, y_max = ry + pad, ry + rh - pad
    if x_min >= x_max or y_min >= y_max:
        return False
    x1, y1 = p1
    x2, y2 = p2
    if abs(x1 - x2) < 0.5:
        x = (x1 + x2) / 2.0
        if x_min < x < x_max:
            sy1, sy2 = min(y1, y2), max(y1, y2)
            if max(sy1, y_min) < min(sy2, y_max):
                return True
    elif abs(y1 - y2) < 0.5:
        y = (y1 + y2) / 2.0
        if y_min < y < y_max:
            sx1, sx2 = min(x1, x2), max(x1, x2)
            if max(sx1, x_min) < min(sx2, x_max):
                return True
    return False
