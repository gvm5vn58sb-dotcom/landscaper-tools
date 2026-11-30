"""Minimal DXF (R12, ASCII) export, readable by most CAD tools.

Units are metres. Each survey layer becomes a DXF layer. No dependency.
"""

from __future__ import annotations

from .model import Survey, distance

# AutoCAD color index per layer.
ACI = {"boundary": 8, "house": 7, "building": 7, "terrace": 30, "pool": 5,
       "lawn": 3, "bed": 3, "path": 30, "hedge": 94, "fence": 8, "level": 150}


def _pair(code: int, value) -> str:
    return f"{code}\n{value}\n"


def _layer_name(name: str) -> str:
    cleaned = "".join(c if c.isalnum() or c in "-_" else "_" for c in name.upper())
    return cleaned or "0"


def render_dxf(survey: Survey, text_height: float = 0.15) -> str:
    layers = sorted({s.layer for s in survey.shapes} | ({"level"} if survey.levels else set()))
    out = [_pair(0, "SECTION"), _pair(2, "HEADER"),
           _pair(9, "$INSUNITS"), _pair(70, 6),  # 6 = metres
           _pair(0, "ENDSEC"),
           _pair(0, "SECTION"), _pair(2, "TABLES"),
           _pair(0, "TABLE"), _pair(2, "LAYER"), _pair(70, len(layers))]
    for layer in layers:
        out += [_pair(0, "LAYER"), _pair(2, _layer_name(layer)), _pair(70, 0),
                _pair(62, ACI.get(layer, 7)), _pair(6, "CONTINUOUS")]
    out += [_pair(0, "ENDTAB"), _pair(0, "ENDSEC"),
            _pair(0, "SECTION"), _pair(2, "ENTITIES")]

    for shape in survey.shapes:
        layer = _layer_name(shape.layer)
        for a, b in shape.edges():
            out += [_pair(0, "LINE"), _pair(8, layer),
                    _pair(10, f"{a.x:.4f}"), _pair(20, f"{a.y:.4f}"), _pair(30, f"{a.z or 0:.4f}"),
                    _pair(11, f"{b.x:.4f}"), _pair(21, f"{b.y:.4f}"), _pair(31, f"{b.z or 0:.4f}")]
            mx, my = (a.x + b.x) / 2, (a.y + b.y) / 2
            out += [_pair(0, "TEXT"), _pair(8, "DIMENSIONS"),
                    _pair(10, f"{mx:.4f}"), _pair(20, f"{my:.4f}"), _pair(30, "0.0"),
                    _pair(40, text_height), _pair(1, f"{distance(a, b):.2f}")]

    for p in survey.levels + [p for s in survey.shapes for p in s.points]:
        if p.z is None:
            continue
        out += [_pair(0, "POINT"), _pair(8, "LEVEL"),
                _pair(10, f"{p.x:.4f}"), _pair(20, f"{p.y:.4f}"), _pair(30, f"{p.z:.4f}"),
                _pair(0, "TEXT"), _pair(8, "LEVEL"),
                _pair(10, f"{p.x + 0.1:.4f}"), _pair(20, f"{p.y + 0.1:.4f}"), _pair(30, "0.0"),
                _pair(40, text_height), _pair(1, f"{(p.label + ' ') if p.label else ''}{p.z:+.2f}")]

    out += [_pair(0, "ENDSEC"), _pair(0, "EOF")]
    return "".join(out)
