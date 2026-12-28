#!/usr/bin/env python3
"""Build monochrome fill outlines for GTK symbolic SVG's color-mask loader."""
from pathlib import Path
import json
import sys

sys.dont_write_bytecode = True
from fontTools.svgLib.path import parse_path
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
import pathops
from icons import PATHS, SYMBOLS


def filled(shape):
    p=pathops.Path()
    parse_path(PATHS[shape], TransformPen(p.getPen(), (100,0,0,100,0,0)))
    p.stroke(196, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
    p.convertConicsToQuads(1)
    p.simplify()
    pen=SVGPathPen(None, ntos=lambda value:str(round(value)))
    p.draw(pen)
    return pen.getCommands()


data={shape:filled(shape) for shape in sorted(set(SYMBOLS.values()))}
Path(__file__).with_name("symbolic.json").write_text(json.dumps(data,separators=(",",":"))+"\n")
