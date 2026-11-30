"""Render a survey as a clean, dimensioned SVG plan (A4 or A3 landscape)."""

from __future__ import annotations

import math
from xml.sax.saxutils import escape

from .model import Point, Survey, distance

PAPER_MM = {"A4": (297, 210), "A3": (420, 297)}
STANDARD_SCALES = [20, 25, 50, 75, 100, 125, 200, 250, 500, 1000]

# Fill / stroke per layer. Unknown layers fall back to "other".
STYLES = {
    "boundary": ("none", "#555555", 0.5, "4 2"),
    "house": ("#d9d4cc", "#333333", 0.7, None),
    "building": ("#d9d4cc", "#333333", 0.7, None),
    "terrace": ("#e8dcc4", "#8a7350", 0.4, None),
    "pool": ("#cfe8f3", "#2f7fa8", 0.5, None),
    "lawn": ("#d8ecc8", "#5d8a3a", 0.35, None),
    "bed": ("#c9dfb0", "#4a7a2a", 0.35, None),
    "path": ("none", "#8a7350", 0.6, None),
    "hedge": ("none", "#3d6b22", 1.2, None),
    "fence": ("none", "#333333", 0.4, "2 1"),
    "other": ("#eeeeee", "#666666", 0.35, None),
}
MARGIN_MM = 12
TITLE_BLOCK_MM = 18


def choose_scale(width_m: float, height_m: float, paper: str = "A4") -> int:
    """Smallest standard scale (1:N) that fits the site on the paper."""
    pw, ph = PAPER_MM[paper]
    usable_w = pw - 2 * MARGIN_MM
    usable_h = ph - 2 * MARGIN_MM - TITLE_BLOCK_MM
    for n in STANDARD_SCALES:
        if width_m * 1000 / n <= usable_w and height_m * 1000 / n <= usable_h:
            return n
    return STANDARD_SCALES[-1]


def _fmt(value: float) -> str:
    return f"{value:.2f}".replace(".", ",")


def render_svg(survey: Survey, paper: str = "A4", scale: int | None = None,
               dimensions: bool = True, decimal_comma: bool = True) -> str:
    if paper not in PAPER_MM:
        raise ValueError(f"unknown paper size {paper!r}")
    fmt = _fmt if decimal_comma else (lambda v: f"{v:.2f}")
    minx, miny, maxx, maxy = survey.bounds()
    w_m, h_m = max(maxx - minx, 0.01), max(maxy - miny, 0.01)
    n = scale or choose_scale(w_m, h_m, paper)
    k = 1000.0 / n  # mm on paper per metre on site
    pw, ph = PAPER_MM[paper]
    draw_h = ph - TITLE_BLOCK_MM
    ox = (pw - w_m * k) / 2
    oy = draw_h / 2 + h_m * k / 2  # vertically centred, y axis flipped

    def tx(p: Point) -> tuple[float, float]:
        return ox + (p.x - minx) * k, oy - (p.y - miny) * k

    out: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{pw}mm" height="{ph}mm" '
        f'viewBox="0 0 {pw} {ph}" font-family="Helvetica, Arial, sans-serif">',
        f'<rect width="{pw}" height="{ph}" fill="white"/>',
    ]

    # Shapes: filled areas first, then lines, so lines stay visible.
    ordered = sorted(survey.shapes, key=lambda s: (not s.closed, s.layer == "house"))
    for shape in ordered:
        fill, stroke, sw, dash = STYLES.get(shape.layer, STYLES["other"])
        coords = " ".join(f"{x:.2f},{y:.2f}" for x, y in map(tx, shape.points))
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        tag = "polygon" if shape.closed else "polyline"
        fill_attr = fill if shape.closed else "none"
        out.append(f'<{tag} points="{coords}" fill="{fill_attr}" stroke="{stroke}" '
                   f'stroke-width="{sw}"{dash_attr}><title>{escape(shape.name)}</title></{tag}>')

    # Labels with area for closed shapes.
    for shape in survey.shapes:
        if not shape.closed or shape.layer == "boundary":
            continue
        cx, cy = tx(shape.centroid())
        out.append(f'<text x="{cx:.2f}" y="{cy:.2f}" font-size="3" text-anchor="middle" '
                   f'fill="#222">{escape(shape.name)}</text>')
        out.append(f'<text x="{cx:.2f}" y="{cy + 3.5:.2f}" font-size="2.4" text-anchor="middle" '
                   f'fill="#444">{fmt(shape.area())} m²</text>')

    # Edge dimensions.
    if dimensions:
        for shape in survey.shapes:
            for a, b in shape.edges():
                length = distance(a, b)
                if length * k < 6:  # too short to annotate legibly
                    continue
                (x1, y1), (x2, y2) = tx(a), tx(b)
                angle = math.degrees(math.atan2(y2 - y1, x2 - x1))
                if angle > 90 or angle < -90:
                    angle += 180
                mx, my = (x1 + x2) / 2, (y1 + y2) / 2
                out.append(f'<text x="{mx:.2f}" y="{my - 0.8:.2f}" font-size="2.2" fill="#b03a2e" '
                           f'text-anchor="middle" transform="rotate({angle:.1f} {mx:.2f} {my:.2f})">'
                           f'{fmt(length)}</text>')

    # Spot levels: shape vertices with z, plus isolated levels.
    level_points = [p for s in survey.shapes for p in s.points if p.z is not None]
    level_points += [p for p in survey.levels if p.z is not None]
    for p in level_points:
        x, y = tx(p)
        out.append(f'<path d="M{x - 1:.2f},{y:.2f} L{x + 1:.2f},{y:.2f} M{x:.2f},{y - 1:.2f} '
                   f'L{x:.2f},{y + 1:.2f}" stroke="#1f5f8b" stroke-width="0.25"/>')
        label = f"{p.label} " if p.label else ""
        out.append(f'<text x="{x + 1.3:.2f}" y="{y - 1:.2f}" font-size="2" fill="#1f5f8b">'
                   f'{escape(label)}{"+" if p.z >= 0 else ""}{fmt(p.z)}</text>')

    # North arrow (survey frame: y axis = north unless the user rotated it).
    nx, ny = pw - MARGIN_MM - 4, MARGIN_MM + 6
    out.append(f'<path d="M{nx},{ny - 5} L{nx + 2},{ny + 1} L{nx},{ny} L{nx - 2},{ny + 1} Z" fill="#222"/>')
    out.append(f'<text x="{nx}" y="{ny - 6}" font-size="3" text-anchor="middle">N</text>')

    # Scale bar: a round length close to 40 mm on paper.
    bar_m = next((m for m in (1, 2, 5, 10, 20, 50, 100) if m * k >= 25), 100)
    bx, by = MARGIN_MM, ph - TITLE_BLOCK_MM + 4
    out.append(f'<rect x="{bx}" y="{by}" width="{bar_m * k / 2:.2f}" height="1.5" fill="#222"/>')
    out.append(f'<rect x="{bx + bar_m * k / 2:.2f}" y="{by}" width="{bar_m * k / 2:.2f}" height="1.5" '
               f'fill="white" stroke="#222" stroke-width="0.2"/>')
    out.append(f'<text x="{bx}" y="{by + 5}" font-size="2.4">0</text>')
    out.append(f'<text x="{bx + bar_m * k:.2f}" y="{by + 5}" font-size="2.4" text-anchor="end">{bar_m} m</text>')

    # Title block.
    out.append(f'<line x1="{MARGIN_MM}" y1="{ph - TITLE_BLOCK_MM}" x2="{pw - MARGIN_MM}" '
               f'y2="{ph - TITLE_BLOCK_MM}" stroke="#999" stroke-width="0.2"/>')
    out.append(f'<text x="{pw - MARGIN_MM}" y="{ph - TITLE_BLOCK_MM + 7}" font-size="4.5" '
               f'text-anchor="end" font-weight="bold">{escape(survey.title)}</text>')
    out.append(f'<text x="{pw - MARGIN_MM}" y="{ph - TITLE_BLOCK_MM + 12}" font-size="2.6" '
               f'text-anchor="end" fill="#444">Scale 1:{n} ({paper}) — dimensions and levels in metres</text>')
    out.append("</svg>")
    return "\n".join(out)
