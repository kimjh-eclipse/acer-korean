#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rasterize SWF glyph outlines to compare stroke weight against the game's own font.

The game's face is DFP Heisei Gothic W5 (medium). Malgun Gothic Regular is lighter,
which is the likely reason the Hangul looks thin/rough on screen. This renders the
same sample at the same pixel size from every candidate so the weight can be chosen
by eye rather than guessed.
"""
import struct, os
from importlib import import_module
from PIL import Image, ImageDraw
from swf_font import Font3
import swf_shape
from ttf_to_swf import Converter

fs = import_module('29_fontswf')
g = import_module('26_gfx')
EM = 20480
OUT = 'font_out'
os.makedirs(OUT, exist_ok=True)

CANDIDATES = [
    ('malgun (Regular)', r'C:/Windows/Fonts/malgun.ttf'),
    ('malgunbd (Bold)', r'C:/Windows/Fonts/malgunbd.ttf'),
    ('gulim.ttc #0', (r'C:/Windows/Fonts/gulim.ttc', 0)),
    ('gulim.ttc #2 (Dotum)', (r'C:/Windows/Fonts/gulim.ttc', 2)),
]
SAMPLE = '게임을 처음부터'
JP_SAMPLE = 'ゲームを初めから'


def flatten(contours, steps=8):
    """contours in encoder format -> list of point lists"""
    out = []
    for c in contours:
        pts = [c[0]]
        px, py = c[0]
        for e in c[1:]:
            if e[0] == 'l':
                pts.append((e[1], e[2]))
                px, py = e[1], e[2]
            else:
                cx, cy, x, y = e[1], e[2], e[3], e[4]
                for i in range(1, steps + 1):
                    t = i / steps
                    a = (1 - t) ** 2
                    b = 2 * (1 - t) * t
                    d = t * t
                    pts.append((a * px + b * cx + d * x, a * py + b * cy + d * y))
                px, py = x, y
        out.append(pts)
    return out


def signed_area(pts):
    s = 0.0
    for i in range(len(pts)):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % len(pts)]
        s += x0 * y1 - x1 * y0
    return s / 2


def raster(contours, px, ss=4):
    """Render one glyph into an (px, px) L image. Baseline at 0.8*px, y is down."""
    size = px * ss
    im = Image.new('L', (size, size), 0)
    d = ImageDraw.Draw(im)
    k = size / EM
    base_y = int(0.82 * size)
    polys = flatten(contours)
    polys.sort(key=lambda p: -abs(signed_area(p)))
    for p in polys:
        pts = [(x * k, base_y + y * k) for x, y in p]
        d.polygon(pts, fill=255 if signed_area(p) > 0 else 0)
    return im.resize((px, px), Image.LANCZOS)


def swf_contours(shape):
    out, cur, x, y = [], None, 0, 0
    for r in swf_shape.decode(shape)[2]:
        if r == ('end',):
            break
        if r['type'] == 'style':
            if 'move' in r:
                if cur:
                    out.append(cur)
                x, y = r['move']
                cur = [(x, y)]
        elif r['type'] == 'line':
            x += r['d'][0]
            y += r['d'][1]
            cur.append(('l', x, y))
        else:
            cx, cy = x + r['c'][0], y + r['c'][1]
            x, y = cx + r['a'][0], cy + r['a'][1]
            cur.append(('q', cx, cy, x, y))
    if cur:
        out.append(cur)
    return out


def ink(im):
    px = list(im.getdata())
    return sum(px) / (255 * len(px))


def main():
    PX = 28
    rows = []
    plain, _ = fs.swf_inflate(fs.load_font_swfs()['font001.swf'])
    f = Font3(next(plain[p:p + l] for c, p, l in g.walk(plain) if c == 75))
    jp = Image.new('L', (PX * len(JP_SAMPLE), PX), 0)
    inks = []
    for i, ch in enumerate(JP_SAMPLE):
        if ord(ch) not in f.codes:
            continue
        gimg = raster(swf_contours(f.shapes[f.codes.index(ord(ch))]), PX)
        jp.paste(gimg, (i * PX, 0))
        inks.append(ink(gimg))
    rows.append((f'GAME FONT (DFP Heisei Gothic W5)  ink={sum(inks)/len(inks):.3f}', jp))

    for label, src in CANDIDATES:
        path, num = (src, 0) if isinstance(src, str) else src
        try:
            cv = Converter.__new__(Converter)
            from fontTools.ttLib import TTFont
            cv.font = TTFont(path, fontNumber=num)
            cv.upem = cv.font['head'].unitsPerEm
            cv.scale = EM / cv.upem
            cv.gs = cv.font.getGlyphSet()
            cv.cmap = cv.font.getBestCmap()
            cv.hmtx = cv.font['hmtx']
        except Exception as ex:
            print(f'  skip {label}: {ex}')
            continue
        im = Image.new('L', (PX * len(SAMPLE), PX), 0)
        inks = []
        for i, ch in enumerate(SAMPLE):
            if ch == ' ' or not cv.has(ch):
                continue
            cont, _, _ = cv.glyph(ch)
            gimg = raster(cont, PX)
            im.paste(gimg, (i * PX, 0))
            inks.append(ink(gimg))
        rows.append((f'{label}  upem={cv.upem}  ink={sum(inks)/len(inks):.3f}', im))
        print(f'  {label}: upem={cv.upem} ink={sum(inks)/len(inks):.3f}')

    pad, lh = 8, PX + 22
    W = max(im.width for _, im in rows) + 2 * pad
    H = lh * len(rows) + pad
    sheet = Image.new('RGB', (W, H), (18, 18, 20))
    d = ImageDraw.Draw(sheet)
    for i, (label, im) in enumerate(rows):
        y = pad + i * lh
        d.text((pad, y), label, fill=(150, 190, 255))
        sheet.paste(Image.merge('RGB', (im, im, im)), (pad, y + 14))
    sheet = sheet.resize((W * 2, H * 2), Image.NEAREST)
    p = f'{OUT}/weight_compare.png'
    sheet.save(p)
    print('saved', p)


if __name__ == '__main__':
    main()
