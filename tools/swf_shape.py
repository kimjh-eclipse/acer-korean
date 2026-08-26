#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SWF glyph SHAPE decode/encode (DefineFont3 glyphs: no styles array, fill index only)."""
from swf_font import Bits

def decode(data):
    b = Bits(data)
    nfill = b.read(4)
    nline = b.read(4)
    recs = []
    while True:
        if b.read(1) == 0:                      # non-edge
            flags = b.read(5)
            if flags == 0:
                recs.append(('end',))
                break
            new_styles = flags & 0x10
            line = flags & 0x08
            f1 = flags & 0x04
            f0 = flags & 0x02
            move = flags & 0x01
            r = {'type': 'style'}
            if move:
                mb = b.read(5)
                r['move'] = (b.read(mb, True), b.read(mb, True))
            if f0:
                r['fill0'] = b.read(nfill)
            if f1:
                r['fill1'] = b.read(nfill)
            if line:
                r['line'] = b.read(nline)
            if new_styles:
                r['newstyles'] = True
            recs.append(r)
        else:
            straight = b.read(1)
            nb = b.read(4) + 2
            if straight:
                if b.read(1):
                    recs.append({'type': 'line', 'd': (b.read(nb, True), b.read(nb, True))})
                else:
                    vert = b.read(1)
                    v = b.read(nb, True)
                    recs.append({'type': 'line', 'd': (0, v) if vert else (v, 0)})
            else:
                cx, cy = b.read(nb, True), b.read(nb, True)
                ax, ay = b.read(nb, True), b.read(nb, True)
                recs.append({'type': 'curve', 'c': (cx, cy), 'a': (ax, ay)})
    return nfill, nline, recs

def _nbits_signed(vals):
    n = 1
    for v in vals:
        k = 1
        while not (-(1 << (k - 1)) <= v < (1 << (k - 1))):
            k += 1
        n = max(n, k)
    return n

def encode(contours, nfill=1, nline=0, fill_index=1):
    """contours: list of [(x0,y0), ('l',x,y) | ('q',cx,cy,x,y), ...] in font units."""
    b = Bits()
    b.write(nfill, 4)
    b.write(nline, 4)
    cx = cy = 0
    first = True
    for pts in contours:
        (sx, sy), edges = pts[0], pts[1:]
        # MoveDeltaX/Y in a StyleChangeRecord are ABSOLUTE coordinates, not deltas
        mb = max(1, _nbits_signed([sx, sy]))
        b.write(0, 1)                            # non-edge
        flags = 0x01                             # StateMoveTo
        if first:
            flags |= 0x02                        # StateFillStyle0 (matches original fonts)
        b.write(flags, 5)
        b.write(mb, 5)
        b.write(sx & ((1 << mb) - 1), mb)
        b.write(sy & ((1 << mb) - 1), mb)
        if first:
            b.write(fill_index, nfill)
            first = False
        cx, cy = sx, sy
        for e in edges:
            if e[0] == 'l':
                x, y = e[1], e[2]
                ddx, ddy = x - cx, y - cy
                if ddx == 0 and ddy == 0:
                    continue
                nb = max(2, _nbits_signed([ddx, ddy]))
                b.write(1, 1)                    # edge
                b.write(1, 1)                    # straight
                b.write(nb - 2, 4)
                if ddx and ddy:
                    b.write(1, 1)
                    b.write(ddx & ((1 << nb) - 1), nb)
                    b.write(ddy & ((1 << nb) - 1), nb)
                else:
                    b.write(0, 1)
                    b.write(1 if ddx == 0 else 0, 1)
                    b.write((ddy if ddx == 0 else ddx) & ((1 << nb) - 1), nb)
                cx, cy = x, y
            else:
                _, qx, qy, x, y = e
                c1x, c1y = qx - cx, qy - cy
                a1x, a1y = x - qx, y - qy
                nb = max(2, _nbits_signed([c1x, c1y, a1x, a1y]))
                b.write(1, 1)                    # edge
                b.write(0, 1)                    # curved
                b.write(nb - 2, 4)
                for v in (c1x, c1y, a1x, a1y):
                    b.write(v & ((1 << nb) - 1), nb)
                cx, cy = x, y
    b.write(0, 1)
    b.write(0, 5)                                # EndShapeRecord
    return b.flush()
