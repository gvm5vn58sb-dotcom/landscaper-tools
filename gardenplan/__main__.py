"""Command line: python -m gardenplan survey.csv -o plan.svg [--dxf plan.dxf]"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .dxf import render_dxf
from .model import SurveyError, load_csv
from .svg import PAPER_MM, render_svg


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="gardenplan",
                                     description="Turn a site survey CSV into a dimensioned plan.")
    parser.add_argument("survey", help="CSV file: layer, shape, x, y, z, label")
    parser.add_argument("-o", "--output", help="SVG output (default: <survey>.svg)")
    parser.add_argument("--dxf", help="also write a DXF file for CAD tools")
    parser.add_argument("--title", help="plan title (default: file name)")
    parser.add_argument("--paper", choices=sorted(PAPER_MM), default="A4")
    parser.add_argument("--scale", type=int, help="force scale 1:N (default: automatic)")
    parser.add_argument("--no-dimensions", action="store_true", help="hide edge lengths")
    parser.add_argument("--decimal-point", action="store_true", help="use 1.50 instead of 1,50")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    try:
        survey = load_csv(args.survey, title=args.title)
    except (SurveyError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    svg_path = Path(args.output or Path(args.survey).with_suffix(".svg"))
    svg_path.write_text(render_svg(survey, paper=args.paper, scale=args.scale,
                                   dimensions=not args.no_dimensions,
                                   decimal_comma=not args.decimal_point), encoding="utf-8")
    print(f"plan written to {svg_path}")
    if args.dxf:
        Path(args.dxf).write_text(render_dxf(survey), encoding="utf-8")
        print(f"DXF written to {args.dxf}")
    for shape in survey.shapes:
        if shape.closed:
            print(f"  {shape.name:<20} {shape.area():8.2f} m²   perimeter {shape.perimeter():7.2f} m")
    return 0


if __name__ == "__main__":
    sys.exit(main())
