import math
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from gardenplan import (Point, Shape, SurveyError, choose_scale, distance, load_csv,
                        render_dxf, render_svg, slope_percent)
from gardenplan.__main__ import main

EXAMPLE = Path(__file__).parent.parent / "examples" / "garden_survey.csv"


def square(layer="lawn", size=10.0):
    return Shape("sq", layer, [Point(0, 0), Point(size, 0), Point(size, size), Point(0, size)])


def test_distance_and_slope():
    a, b = Point(0, 0, 0.0), Point(3, 4, -0.5)
    assert distance(a, b) == 5
    assert slope_percent(a, b) == pytest.approx(-10.0)
    assert slope_percent(Point(0, 0), b) is None


def test_area_and_perimeter():
    sq = square(size=10)
    assert sq.area() == pytest.approx(100)
    assert sq.perimeter() == pytest.approx(40)
    assert len(sq.edges()) == 4


def test_open_layers_have_no_area():
    line = square(layer="hedge")
    assert not line.closed
    assert line.area() == 0
    assert len(line.edges()) == 3


def test_load_example():
    s = load_csv(EXAMPLE)
    names = {sh.name for sh in s.shapes}
    assert {"Plot", "House", "Terrace", "Pool", "Lawn", "East hedge", "Path"} <= names
    assert len(s.levels) == 3
    house = next(sh for sh in s.shapes if sh.name == "House")
    assert house.area() == pytest.approx(12 * 9)
    assert s.bounds() == (0, 0, 32, 24)


def test_semicolon_and_decimal_comma(tmp_path):
    f = tmp_path / "fr.csv"
    f.write_text("layer;shape;x;y;z\nlawn;A;0;0;1,5\nlawn;A;2,5;0;\nlawn;A;2,5;2;\n", encoding="utf-8")
    s = load_csv(f)
    assert s.shapes[0].points[0].z == 1.5
    assert s.shapes[0].area() == pytest.approx(2.5)


@pytest.mark.parametrize("content, message", [
    ("layer,shape,x\nlawn,A,1\n", "missing columns"),
    ("layer,shape,x,y\nlawn,A,abc,1\nlawn,A,1,1\n", "not a number"),
    ("layer,shape,x,y\nlawn,A,1,1\n", "at least 2 points"),
    ("layer,shape,x,y\nlawn,A,0,0\nbed,A,1,1\n", "two layers"),
])
def test_bad_files(tmp_path, content, message):
    f = tmp_path / "bad.csv"
    f.write_text(content, encoding="utf-8")
    with pytest.raises(SurveyError, match=message):
        load_csv(f)


def test_choose_scale():
    assert choose_scale(32, 24, "A4") == 200
    assert choose_scale(10, 8, "A4") == 50
    assert choose_scale(32, 24, "A3") == 100


def test_svg_is_valid_xml_and_annotated():
    svg = render_svg(load_csv(EXAMPLE, title="Test garden"))
    root = ET.fromstring(svg)
    assert root.tag.endswith("svg")
    assert "Test garden" in svg
    assert "108,00 m²" in svg          # house area
    assert "Scale 1:200" in svg
    assert "-0,85" in svg              # spot level
    assert "12,00" in svg              # edge dimension


def test_svg_decimal_point_option():
    svg = render_svg(load_csv(EXAMPLE), decimal_comma=False)
    assert "108.00 m²" in svg


def test_dxf_structure():
    dxf = render_dxf(load_csv(EXAMPLE))
    lines = dxf.splitlines()
    assert lines[:2] == ["0", "SECTION"]
    assert lines[-2:] == ["0", "EOF"]
    assert dxf.count("\nLINE\n") == 4 + 4 + 4 + 4 + 4 + 1 + 2  # closed shapes + hedge + path
    assert "HOUSE" in dxf and "LEVEL" in dxf


def test_cli(tmp_path, capsys):
    out_svg, out_dxf = tmp_path / "plan.svg", tmp_path / "plan.dxf"
    assert main([str(EXAMPLE), "-o", str(out_svg), "--dxf", str(out_dxf)]) == 0
    assert out_svg.read_text().startswith("<svg")
    assert out_dxf.exists()
    assert "House" in capsys.readouterr().out


def test_cli_error(tmp_path, capsys):
    assert main([str(tmp_path / "missing.csv")]) == 1
    assert "error" in capsys.readouterr().err
