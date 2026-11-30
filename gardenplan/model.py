"""Data model and geometry helpers for site surveys.

A survey is a list of shapes (house, terrace, lawn, boundary...) and spot
levels. Coordinates are in metres, in a local frame (x to the right, y up),
as produced by a tape, a laser or a survey device export.
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field
from pathlib import Path

# Layers drawn as open lines instead of closed polygons.
OPEN_LAYERS = {"line", "path", "edge", "fence", "hedge"}
# Layer used for isolated spot levels.
LEVEL_LAYER = "level"


class SurveyError(ValueError):
    """Raised when a survey file is malformed."""


@dataclass
class Point:
    x: float
    y: float
    z: float | None = None
    label: str = ""


@dataclass
class Shape:
    name: str
    layer: str
    points: list[Point] = field(default_factory=list)

    @property
    def closed(self) -> bool:
        return self.layer not in OPEN_LAYERS and len(self.points) >= 3

    def edges(self) -> list[tuple[Point, Point]]:
        pts = self.points
        pairs = list(zip(pts, pts[1:]))
        if self.closed:
            pairs.append((pts[-1], pts[0]))
        return pairs

    def perimeter(self) -> float:
        return sum(distance(a, b) for a, b in self.edges())

    def area(self) -> float:
        """Area in m² (shoelace formula). 0 for open shapes."""
        if not self.closed:
            return 0.0
        pts = self.points
        s = 0.0
        for a, b in zip(pts, pts[1:] + pts[:1]):
            s += a.x * b.y - b.x * a.y
        return abs(s) / 2.0

    def centroid(self) -> Point:
        n = len(self.points)
        return Point(sum(p.x for p in self.points) / n, sum(p.y for p in self.points) / n)


@dataclass
class Survey:
    title: str = "Garden plan"
    shapes: list[Shape] = field(default_factory=list)
    levels: list[Point] = field(default_factory=list)

    def all_points(self) -> list[Point]:
        pts = [p for s in self.shapes for p in s.points]
        return pts + list(self.levels)

    def bounds(self) -> tuple[float, float, float, float]:
        pts = self.all_points()
        if not pts:
            raise SurveyError("survey contains no points")
        xs = [p.x for p in pts]
        ys = [p.y for p in pts]
        return min(xs), min(ys), max(xs), max(ys)


def distance(a: Point, b: Point) -> float:
    """Horizontal distance between two points, in metres."""
    return math.hypot(b.x - a.x, b.y - a.y)


def slope_percent(a: Point, b: Point) -> float | None:
    """Slope between two points in %, or None if a level is missing."""
    if a.z is None or b.z is None:
        return None
    d = distance(a, b)
    if d == 0:
        return None
    return (b.z - a.z) / d * 100.0


def _parse_float(value: str, line: int, column: str, required: bool) -> float | None:
    value = (value or "").strip().replace(",", ".")
    if value == "":
        if required:
            raise SurveyError(f"line {line}: missing value for '{column}'")
        return None
    try:
        return float(value)
    except ValueError:
        raise SurveyError(f"line {line}: '{value}' is not a number ('{column}')") from None


REQUIRED_COLUMNS = {"layer", "shape", "x", "y"}


def load_csv(path: str | Path, title: str | None = None) -> Survey:
    """Load a survey from a CSV file.

    Columns: layer, shape, x, y, z (optional), label (optional).
    Rows sharing the same `shape` value form one shape, in file order.
    Rows on the `level` layer are isolated spot levels.
    Separator `,` or `;` (French Excel) is detected automatically.
    """
    path = Path(path)
    text = path.read_text(encoding="utf-8-sig")
    try:
        dialect = csv.Sniffer().sniff(text.splitlines()[0], delimiters=",;\t")
    except (csv.Error, IndexError):
        raise SurveyError("cannot read header line") from None
    reader = csv.DictReader(text.splitlines(), dialect=dialect)
    headers = {h.strip().lower() for h in (reader.fieldnames or [])}
    missing = REQUIRED_COLUMNS - headers
    if missing:
        raise SurveyError(f"missing columns: {', '.join(sorted(missing))}")

    survey = Survey(title=title or path.stem.replace("_", " ").capitalize())
    by_name: dict[str, Shape] = {}
    for i, raw in enumerate(reader, start=2):
        row = {(k or "").strip().lower(): (v or "").strip() for k, v in raw.items()}
        if not any(row.values()):
            continue
        layer = row.get("layer", "").lower() or "other"
        point = Point(
            x=_parse_float(row.get("x", ""), i, "x", True),
            y=_parse_float(row.get("y", ""), i, "y", True),
            z=_parse_float(row.get("z", ""), i, "z", False),
            label=row.get("label", ""),
        )
        if layer == LEVEL_LAYER:
            survey.levels.append(point)
            continue
        name = row.get("shape") or f"{layer}-{i}"
        shape = by_name.get(name)
        if shape is None:
            shape = Shape(name=name, layer=layer)
            by_name[name] = shape
            survey.shapes.append(shape)
        elif shape.layer != layer:
            raise SurveyError(f"line {i}: shape '{name}' is on two layers ({shape.layer}, {layer})")
        shape.points.append(point)

    for shape in survey.shapes:
        if len(shape.points) < 2:
            raise SurveyError(f"shape '{shape.name}' needs at least 2 points")
    return survey
