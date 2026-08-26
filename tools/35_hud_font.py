#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bake the full KS X 1001 Hangul set into the in-mission HUD font (InGameFont.bnd).

The HUD font is a CCM index plus a TPF texture atlas. The original atlas has room
for only ~400 more glyphs, so this adds texture pages as needed.

TPF layout (verified): header 0x10, entries 0x20 each, then 16-byte-aligned name
slots, then payloads at 0x80 alignment. Field 0x04 is the sum of payload sizes.

Glyph convention: RGB carries the letter body, alpha a ~2px dilated silhouette
that the shader turns into the outline. Metrics (bearing/advance) are copied from
a full-width kanji so Hangul lines up with the Japanese text it replaces.
"""
import struct, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from importlib import import_module
from acer_lib import *
import dcp_edge, dxt5

TTF = r"C:/Windows/Fonts/malgun.ttf"
TEMPLATE_CJK = 0x6876
OUT = 'font_out'

PLANS = [
    dict(key='ingame_big',   tex=1024, cell_h=28, px=24),
    dict(key='ingame_small', tex=512,  cell_h=20, px=17),
]


def ccm_parse(ccm):
    u16 = lambda o: struct.unpack('>H', ccm[o:o + 2])[0]
    u32 = lambda o: struct.unpack('>I', ccm[o:o + 4])[0]
    nr, ng, roff, goff = u16(0x10), u16(0x12), u32(0x14), u32(0x18)
    ranges = [list(struct.unpack('>III', ccm[roff + 12 * i: roff + 12 * i + 12]))
              for i in range(nr)]
    glyphs = []
    for i in range(ng):
        r = ccm[goff + 24 * i: goff + 24 * i + 24]
        glyphs.append([list(struct.unpack('>4f', r[:16])),
                       list(struct.unpack('>4H', r[16:24]))])
    return ranges, glyphs


def ccm_build(orig, ranges, glyphs, page_count):
    roff = 0x20
    goff = roff + 12 * len(ranges)
    total = goff + 24 * len(glyphs)
    out = bytearray(orig[:0x20])
    struct.pack_into('>I', out, 0x04, total)
    struct.pack_into('>H', out, 0x10, len(ranges))
    struct.pack_into('>H', out, 0x12, len(glyphs))
    struct.pack_into('>I', out, 0x14, roff)
    struct.pack_into('>I', out, 0x18, goff)
    out[0x1E] = page_count          # byte 0x1E is the texture page count
    for a, b, gi in ranges:
        out += struct.pack('>III', a, b, gi)
    for uv, f4 in glyphs:
        out += struct.pack('>4f', *uv) + struct.pack('>4H', *f4)
    assert len(out) == total
    return bytes(out)


def code_map(ranges):
    m = {}
    for a, b, gi in ranges:
        for c in range(a, b + 1):
            m[c] = gi
            gi += 1
    return m


def tpf_parse(t):
    n = struct.unpack('>I', t[8:12])[0]
    pages = []
    for i in range(n):
        p = 0x10 + 0x20 * i
        doff, dsize = struct.unpack('>II', t[p:p + 8])
        meta = t[p + 8:p + 12]
        w, h = struct.unpack('>HH', t[p + 12:p + 16])
        noff = struct.unpack('>I', t[p + 24:p + 28])[0]
        name = t[noff:t.index(b'\x00', noff)].decode()
        pages.append(dict(payload=t[doff:doff + dsize], meta=meta, w=w, h=h,
                          name=name, name_off=noff))
    # name slot size: spacing between consecutive name offsets, else align up to 16
    if n >= 2:
        slot = pages[1]['name_off'] - pages[0]['name_off']
    else:
        slot = ((len(pages[0]['name']) + 1 + 15) // 16) * 16
    first_off = min(pg_off for pg_off in
                    [struct.unpack('>I', t[0x10 + 0x20 * i:0x10 + 0x20 * i + 4])[0]
                     for i in range(n)])
    return t[:0x10], pages, slot, first_off


def tpf_build(head, pages, name_slot, first_off=0):
    """Mirrors the original layout, including the 0x80 tail padding."""
    n = len(pages)
    ent_end = 0x10 + 0x20 * n
    name_off0 = ent_end
    # the original's own first-payload offset is the floor; different fonts use
    # different amounts of slack after the name table, so never shrink it
    payload_off = max(first_off, (name_off0 + name_slot * n + 0x7F) & ~0x7F)
    names = bytearray()
    offs = []
    pos = payload_off
    for pg in pages:
        offs.append(pos)
        pos = (pos + len(pg['payload']) + 0x7F) & ~0x7F
    out = bytearray(head)
    struct.pack_into('>I', out, 4, sum(len(p['payload']) for p in pages))
    struct.pack_into('>I', out, 8, n)
    for i, pg in enumerate(pages):
        rec = bytearray(0x20)
        struct.pack_into('>II', rec, 0, offs[i], len(pg['payload']))
        rec[8:12] = pg['meta']
        struct.pack_into('>HH', rec, 12, pg['w'], pg['h'])
        struct.pack_into('>I', rec, 24, name_off0 + name_slot * i)
        out += rec
    for i, pg in enumerate(pages):
        nm = pg['name'].encode()
        assert len(nm) + 1 <= name_slot, (pg['name'], name_slot)
        names += nm + b'\x00' * (name_slot - len(nm))
    out += names
    out += b'\x00' * (payload_off - len(out))
    for i, pg in enumerate(pages):
        out += b'\x00' * (offs[i] - len(out))
        out += pg['payload']
    out += b'\x00' * ((-len(out)) % 0x80)   # the original pads its tail to 0x80
    return bytes(out)


PROBE = '유특선를힣가읡뷁'          # tall/dense syllables, for measuring ink extent


def _ink_rows(im):
    a = np.array(im)
    r = np.where(a.any(axis=1))[0]
    return (int(r.min()), int(r.max())) if len(r) else (0, 0)


def _draw(ch, font, box_w, box_h, pad, dy=0):
    im = Image.new('L', (box_w + 2 * pad, box_h + 2 * pad), 0)
    ImageDraw.Draw(im).text((pad + box_w // 2, pad + box_h // 2 + dy), ch,
                            font=font, fill=255, anchor='mm')
    return im.crop((pad, pad, pad + box_w, pad + box_h))


def calibrate(box_w, box_h, target_top=2, margin=1):
    """Pick a pixel size and vertical shift so the ink lands where the original
    font puts it, and the dilated alpha never reaches the cell edge.

    PIL's 'mm' anchor centres on font metrics, not on ink, which pushed Hangul
    low and let the dilated alpha spill into the neighbouring cell - that is what
    made the glyph tops look clipped in game.
    """
    pad = 8
    for px in range(box_h, 8, -1):
        font = ImageFont.truetype(TTF, px)
        tops, bots = [], []
        for ch in PROBE:
            im = _draw(ch, font, box_w, box_h, pad)
            t, b = _ink_rows(im.filter(ImageFilter.MaxFilter(3)))
            tops.append(t)
            bots.append(b)
        dy = target_top - min(tops)
        # the dilated alpha must stay off the cell edges or it bleeds into the
        # neighbouring glyph and the outline looks cut off in game
        if min(tops) + dy >= margin and max(bots) + dy <= box_h - 1 - margin:
            return px, dy
    raise RuntimeError('no usable size found')


def render(ch, font, box_w, box_h, dy=0):
    pad = 8
    body = _draw(ch, font, box_w, box_h, pad, dy)
    dil = body.filter(ImageFilter.MaxFilter(3))   # ~1px border, no blur: blur
                                                  # spreads past the cell edge
    return np.array(body), np.array(dil)


def encode_page(img, tex, orig_payload=None, dirty_from_y=0):
    """DXT5-encode an RGBA page and wrap it as a DCP-EDGE payload."""
    if orig_payload is not None:
        raw = dcp_edge.decompress(orig_payload)
        new_raw = dxt5.encode_region(raw, tex, img, 0, dirty_from_y, tex, tex)
        bytes_per_row = (tex // 4) * 16 // 4
        first_dirty = (dirty_from_y * bytes_per_row) // dcp_edge.CH
        return dcp_edge.recompress(orig_payload, new_raw, first_dirty)
    blank = bytes(tex * tex)          # DXT5 is 1 byte per pixel
    raw = dxt5.encode_region(blank, tex, img, 0, 0, tex, tex)
    unc = len(raw)
    chunks = [dcp_edge.deflate(raw[i:i + dcp_edge.CH])
              for i in range(0, unc, dcp_edge.CH)]
    return dcp_edge.build(unc, chunks)


def patch_font(fb, plan, syllables, verbose=True):
    _, inner = parse_binder(fb)
    files = {x['name']: fb[x['off']:x['off'] + x['size']] for x in inner}
    ccm_name = next(n for n in files if plan['key'] + '.ccm' in n)
    tpf_name = next(n for n in files if plan['key'] + '.tpf' in n)
    ccm, tpf = files[ccm_name], files[tpf_name]
    tex, cell_h = plan['tex'], plan['cell_h']

    ranges, glyphs = ccm_parse(ccm)
    tmpl = glyphs[code_map(ranges)[TEMPLATE_CJK]]
    box_w = tmpl[1][1]
    cell_w = box_w + (4 - box_w % 4) % 4
    if cell_w <= box_w:
        cell_w += 4
    cols = tex // cell_w
    head, pages, name_slot, first_off = tpf_parse(tpf)
    rasters = {}

    # free rows on the last existing page, rounded up to a DCP-EDGE chunk boundary
    last = len(pages) - 1
    raw = dcp_edge.decompress(pages[last]['payload'])
    img_last = dxt5.decode_image(raw, tex, tex)
    used = np.where(img_last[..., 3].any(axis=1))[0]
    bytes_per_row = (tex // 4) * 16 // 4
    rows_per_chunk = dcp_edge.CH // bytes_per_row
    y0 = int(((used.max() + 1 + rows_per_chunk - 1) // rows_per_chunk) * rows_per_chunk) if len(used) else 0
    free_rows = max(0, (tex - y0) // cell_h)
    slots = [(last, y0 + r * cell_h) for r in range(free_rows)]
    rows_per_page = tex // cell_h
    extra = 0
    while len(slots) * cols < len(syllables):
        extra += 1
        pi = len(pages) + extra - 1
        slots += [(pi, r * cell_h) for r in range(rows_per_page)]
    if verbose:
        print(f"  [{plan['key']}] cell {cell_w}x{cell_h}, {cols} cols, page{last} free from "
              f"y={y0} ({free_rows} rows), +{extra} new page(s) -> capacity "
              f"{len(slots) * cols} >= {len(syllables)}")

    for i in range(extra):
        pages.append(dict(payload=None, meta=pages[last]['meta'], w=tex, h=tex,
                          name=f"{plan['key']}_{len(pages):04d}"))
    rasters[last] = img_last
    for i in range(extra):
        rasters[last + 1 + i] = np.zeros((tex, tex, 4), np.uint8)

    px, dy = calibrate(box_w, cell_h)
    if verbose:
        print(f"    calibrated: px={px}, vertical shift={dy:+d} "
              f"(plan hint was {plan['px']})")
    font = ImageFont.truetype(TTF, px)
    new_glyphs = []
    for i, ch in enumerate(syllables):
        pi, cy = slots[i // cols]
        cx = (i % cols) * cell_w
        body, dil = render(ch, font, box_w, cell_h, dy)
        im = rasters[pi]
        for c in range(3):
            im[cy:cy + cell_h, cx:cx + box_w, c] = body
        im[cy:cy + cell_h, cx:cx + box_w, 3] = dil
        uv = [cx / tex, cy / tex, (cx + box_w) / tex, (cy + cell_h) / tex]
        new_glyphs.append([uv, [tmpl[1][0], box_w, tmpl[1][2], pi]])

    pages[last]['payload'] = encode_page(rasters[last], tex,
                                         orig_payload=dcp_edge.build(
                                             len(raw),
                                             [dcp_edge.deflate(raw[j:j + dcp_edge.CH])
                                              for j in range(0, len(raw), dcp_edge.CH)]),
                                         dirty_from_y=y0)
    for i in range(extra):
        pi = last + 1 + i
        pages[pi]['payload'] = encode_page(rasters[pi], tex)
    new_tpf = tpf_build(head, pages, name_slot, first_off)

    base = len(glyphs)
    glyphs = glyphs + new_glyphs
    runs = []
    for i, ch in enumerate(syllables):
        c = ord(ch)
        if runs and c == runs[-1][1] + 1:
            runs[-1][1] = c
        else:
            runs.append([c, c, base + i])
    merged = sorted(ranges + runs, key=lambda r: r[0])
    new_ccm = ccm_build(ccm, merged, glyphs, len(pages))
    if verbose:
        print(f"    ccm ranges {len(ranges)}->{len(merged)}, glyphs {base}->{len(glyphs)}; "
              f"tpf pages {len(pages) - extra}->{len(pages)}, {len(tpf)}->{len(new_tpf)} B")
    if os.environ.get('ACER_FONT_PREVIEW'):
        os.makedirs(OUT, exist_ok=True)
        for pi, im in rasters.items():
            Image.fromarray(im).save(f"{OUT}/{plan['key']}_p{pi}_kr.png")
    return {ccm_name: new_ccm, tpf_name: new_tpf}


def build(fb, syllables, verbose=True):
    rebuild_bnd = import_module('09_bnd_rebuild').rebuild_bnd
    repl = {}
    for plan in PLANS:
        repl.update(patch_font(fb, plan, syllables, verbose))
    return rebuild_bnd(fb, repl)
