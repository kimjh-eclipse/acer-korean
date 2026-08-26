#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Convert TrueType glyph outlines to SWF DefineFont3 glyph shapes.

Both formats use quadratic Beziers, so the contours map directly. Differences:
  * TrueType Y points up, SWF Y points down  -> negate Y
  * DefineFont3 em square is 20480 units (1024 * 20); malgun.ttf is 2048 -> x10
  * TrueType allows consecutive off-curve points (implied on-curve midpoints)
"""
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen

EM_SWF = 20480


class ContourPen(BasePen):
    """Collects contours in the format swf_shape.encode expects (already scaled)."""

    def __init__(self, glyphSet, scale):
        super().__init__(glyphSet)
        self.scale = scale
        self.contours = []
        self._cur = None

    def _p(self, pt):
        return (int(round(pt[0] * self.scale)), int(round(-pt[1] * self.scale)))

    def _moveTo(self, pt):
        self._flush()
        self._cur = [self._p(pt)]

    def _lineTo(self, pt):
        x, y = self._p(pt)
        self._cur.append(('l', x, y))

    def _curveToOne(self, p1, p2, p3):
        # cubic -> two quadratics (rare in TrueType, but harmless to support)
        c1, c2, e = self._p(p1), self._p(p2), self._p(p3)
        mid = ((c1[0] + c2[0]) // 2, (c1[1] + c2[1]) // 2)
        self._cur.append(('q', c1[0], c1[1], mid[0], mid[1]))
        self._cur.append(('q', c2[0], c2[1], e[0], e[1]))

    def _qCurveToOne(self, p1, p2):
        c, e = self._p(p1), self._p(p2)
        self._cur.append(('q', c[0], c[1], e[0], e[1]))

    def _closePath(self):
        # Unlike PIL's polygon renderer, SWF SHAPE does not implicitly add the
        # final edge back to a contour's start point.  TrueType's segment-pen
        # protocol calls closePath() separately, and many Malgun Gothic Hangul
        # contours do not repeat their first point as the last segment.  Leaving
        # them open makes Scaleform tessellate an arbitrary closing edge: stems
        # disappear (e.g. 임/브) or acquire a spur (e.g. 지/합).
        if self._cur and len(self._cur) > 1:
            sx, sy = self._cur[0]
            last = self._cur[-1]
            if last[0] == 'l':
                ex, ey = last[1], last[2]
            else:
                ex, ey = last[3], last[4]
            if (ex, ey) != (sx, sy):
                self._cur.append(('l', sx, sy))
        self._flush()

    def _endPath(self):
        self._flush()

    def _flush(self):
        if self._cur and len(self._cur) > 1:
            self.contours.append(self._cur)
        self._cur = None


class Converter:
    """shape_scale shrinks the outlines without touching the advance.

    Malgun Gothic draws Hangul taller than the game's Japanese gothic: measured
    over the font, the original CJK tops sit at a median of -16580 (extreme
    -17300) while raw Malgun Hangul reaches -17490 (extreme -17760), past the
    original's range and almost at the ascent line. Scaling the glyph body only
    keeps full-width spacing while matching the optical size of the text it
    replaces.
    """

    def __init__(self, path, shape_scale=1.0):
        self.font = TTFont(path, fontNumber=0)
        self.upem = self.font['head'].unitsPerEm
        self.adv_scale = EM_SWF / self.upem
        self.scale = self.adv_scale * shape_scale
        self.gs = self.font.getGlyphSet()
        self.cmap = self.font.getBestCmap()
        self.hmtx = self.font['hmtx']

    def has(self, ch):
        return ord(ch) in self.cmap

    def glyph(self, ch):
        """-> (contours, advance, (xmin, xmax, ymin, ymax)) in SWF units."""
        name = self.cmap[ord(ch)]
        pen = ContourPen(self.gs, self.scale)
        self.gs[name].draw(pen)
        adv = int(round(self.hmtx[name][0] * self.adv_scale))
        xs, ys = [], []
        for c in pen.contours:
            for e in c:
                if isinstance(e, tuple) and e[0] in ('l', 'q'):
                    pts = [(e[1], e[2])] if e[0] == 'l' else [(e[1], e[2]), (e[3], e[4])]
                else:
                    pts = [e]
                for x, y in pts:
                    xs.append(x)
                    ys.append(y)
        box = (min(xs), max(xs), min(ys), max(ys)) if xs else (0, 0, 0, 0)
        return pen.contours, adv, box
