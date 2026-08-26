#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render a string from the glyph shapes actually stored in the patched font001.swf.

If the output looks correct here, the outlines/encoder are fine and the on-screen
breakage comes from the engine (hinting, glyph cache, CSM). If it looks broken
here too, the fault is in the TTF->SWF conversion.
"""
import struct, sys, os
from importlib import import_module
from PIL import Image, ImageDraw
from swf_font import Font3
import swf_shape
from acer_lib import *

g = import_module('26_gfx')
fs = import_module('29_fontswf')
EM = 20480
GAME = r"C:/Emul/PS3/Roms/ACER_KR_dev/PS3_GAME/USRDIR"


def load_patched_font(which='font001.swf'):
    """Read the font out of the PATCHED GAMEDATA - exactly what the game sees."""
    bhd = open(GAME + '/GAMEDATA.BHD', 'rb').read()
    _, ents = parse_binder(bhd)
    e = next(x for x in ents if x['name'].endswith('commonAhead.bnd'))
    with open(GAME + '/GAMEDATA.BDT', 'rb') as f:
        f.seek(e['off'])
        d = f.read(e['size'])
    cont = dcx_decompress(d) if e['flags'] & 1 else d
    _, inner = parse_binder(cont)
    x = next(i for i in inner if i['name'].endswith(which))
    plain, _ = fs.swf_inflate(cont[x['off']:x['off'] + x['size']])
    return Font3(next(plain[p:p + l] for c, p, l in g.walk(plain) if c == 75))


def contours(shape):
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
            x += r['d'][0]; y += r['d'][1]
            cur.append(('l', x, y))
        else:
            cx, cy = x + r['c'][0], y + r['c'][1]
            x, y = cx + r['a'][0], cy + r['a'][1]
            cur.append(('q', cx, cy, x, y))
    if cur:
        out.append(cur)
    return out


def flatten(cs, steps=10):
    out = []
    for c in cs:
        pts = [c[0]]
        px, py = c[0]
        for e in c[1:]:
            if e[0] == 'l':
                pts.append((e[1], e[2])); px, py = e[1], e[2]
            else:
                cx, cy, x, y = e[1], e[2], e[3], e[4]
                for i in range(1, steps + 1):
                    t = i / steps
                    a, b, d = (1 - t) ** 2, 2 * (1 - t) * t, t * t
                    pts.append((a * px + b * cx + d * x, a * py + b * cy + d * y))
                px, py = x, y
        out.append(pts)
    return out


def area(p):
    s = 0.0
    for i in range(len(p)):
        x0, y0 = p[i]; x1, y1 = p[(i + 1) % len(p)]
        s += x0 * y1 - x1 * y0
    return s / 2


def render_line(font, text, px=30, ss=4):
    W = px * (len(text) + 1)
    im = Image.new('L', (W * ss, px * ss), 0)
    d = ImageDraw.Draw(im)
    k = px * ss / EM
    pen = 0
    base = int(0.80 * px * ss)
    for ch in text:
        if ord(ch) not in font.codes:
            pen += int(px * ss * 0.5)
            continue
        i = font.codes.index(ord(ch))
        polys = flatten(contours(font.shapes[i]))
        polys.sort(key=lambda p: -abs(area(p)))
        for p in polys:
            pts = [(pen + x * k, base + y * k) for x, y in p]
            d.polygon(pts, fill=255 if area(p) > 0 else 0)
        pen += font.advance[i] * k
    return im.resize((W, px), Image.LANCZOS)


if __name__ == '__main__':
    text = sys.argv[1] if len(sys.argv) > 1 else '가장 알맞은 난이도입니다. 시리즈 경험자에게 권합니다.'
    rows = []
    for which in ('font001.swf', 'font002.swf'):
        f = load_patched_font(which)
        rows.append((which, render_line(f, text)))
    f1 = load_patched_font('font001.swf')
    rows.append(('font001 JP reference', render_line(f1, 'ゲームを初めからプレイします。')))
    pad, lh = 6, 30 + 18
    W = max(im.width for _, im in rows) + 2 * pad
    sheet = Image.new('RGB', (W, lh * len(rows) + pad), (16, 16, 18))
    d = ImageDraw.Draw(sheet)
    for i, (label, im) in enumerate(rows):
        y = pad + i * lh
        d.text((pad, y), label, fill=(140, 190, 255))
        sheet.paste(Image.merge('RGB', (im, im, im)), (pad, y + 13))
    os.makedirs('font_out', exist_ok=True)
    sheet.resize((W * 2, sheet.height * 2), Image.NEAREST).save('font_out/glyph_preview.png')
    print('saved font_out/glyph_preview.png')
