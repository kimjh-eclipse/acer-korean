#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Inspect original and injected DefineFontAlignZones records."""
from __future__ import annotations

import collections
import os
import struct
from importlib import import_module

from swf_font import AlignZones, Font3
import swf_shape

fs = import_module("29_fontswf")
gfx = import_module("26_gfx")

HERE = os.path.dirname(os.path.abspath(__file__))


def shape_box(data: bytes):
    _nf, _nl, records = swf_shape.decode(data)
    x = y = 0
    xs, ys = [], []
    for rec in records:
        if isinstance(rec, dict) and rec["type"] == "style" and "move" in rec:
            x, y = rec["move"]
            xs.append(x); ys.append(y)
        elif isinstance(rec, dict) and rec["type"] == "line":
            dx, dy = rec["d"]
            x += dx; y += dy
            xs.append(x); ys.append(y)
        elif isinstance(rec, dict) and rec["type"] == "curve":
            cx, cy = rec["c"]
            ax, ay = rec["a"]
            xs.append(x + cx); ys.append(y + cy)
            x += cx + ax; y += cy + ay
            xs.append(x); ys.append(y)
    return (min(xs), max(xs), min(ys), max(ys)) if xs else (0, 0, 0, 0)


def zone_values(rec: bytes):
    assert len(rec) == 10
    count = rec[0]
    try:
        values = struct.unpack("<4e", rec[1:9])
    except struct.error:
        values = ()
    return count, values, rec[9]


def font_and_zones(blob: bytes):
    plain, _ = fs.swf_inflate(blob)
    tags = gfx.walk(plain)
    font = Font3(next(plain[p:p+l] for c, p, l in tags if c == 75))
    zones = AlignZones(next(plain[p:p+l] for c, p, l in tags if c == 73))
    return font, zones


def report(name: str, blob: bytes):
    font, zones = font_and_zones(blob)
    print(f"\n=== {name}: glyphs={font.num} hint={zones.hint} records={len(zones.recs)} ===")
    print("masks", collections.Counter(rec[9] for rec in zones.recs))
    common = collections.Counter(zones.recs)
    print("common records")
    for rec, count in common.most_common(12):
        print(f"  {count:5} {rec.hex()} {zone_values(rec)}")

    samples = "Aag0.,。、あア日漢桜가세셰점졈플한"
    print("samples")
    for ch in samples:
        cp = ord(ch)
        if cp not in font.codes:
            continue
        i = font.codes.index(cp)
        print(
            f"  U+{cp:04X} {ch} i={i:5} box={shape_box(font.shapes[i])} "
            f"zone={zones.recs[i].hex()} {zone_values(zones.recs[i])}"
        )


def main():
    originals = fs.load_font_swfs()
    for name in ("font001.swf", "font002.swf"):
        report("original/" + name, originals[name])
        patched = os.path.join(HERE, "font_out", name)
        if os.path.exists(patched):
            report("patched/" + name, open(patched, "rb").read())


if __name__ == "__main__":
    main()
