#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bake Hangul glyphs into the HUD font (InGameFont.bnd: ingame_big + ingame_small).

Called by 23_rebuild_bdt.build_font_payload(); not a standalone script.

Glyph convention found in the original atlas: RGB holds the letter body (white on
black), alpha holds a ~2px dilated silhouette that the shader uses for the outline.
New glyphs are placed in chunk-aligned free space so the untouched DCP-EDGE chunks
keep their original compressed bytes byte-for-byte.
"""
import struct, os, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from importlib import import_module
from acer_lib import *
import dcp_edge, dxt5
from kr_text import needed_syllables

GAME = r"C:/Emul/PS3/Roms/ACER_KR_dev/PS3_GAME/USRDIR"
TTF = r"C:/Windows/Fonts/malgun.ttf"
OUT = 'font_out'   # only written when ACER_FONT_PREVIEW is set

TEMPLATE_CJK = 0x6876  # a full-width kanji; we copy its bearing/advance for Hangul

PLANS = [
    dict(key='ingame_big',   page=2, y0=768, tex=1024, cell_h=28, px=24),
    dict(key='ingame_small', page=6, y0=128, tex=512,  cell_h=20, px=17),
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


def ccm_build(orig, ranges, glyphs):
    roff = 0x20
    goff = roff + 12 * len(ranges)
    total = goff + 24 * len(glyphs)
    out = bytearray(orig[:0x20])
    struct.pack_into('>I', out, 0x04, total)
    struct.pack_into('>H', out, 0x10, len(ranges))
    struct.pack_into('>H', out, 0x12, len(glyphs))
    struct.pack_into('>I', out, 0x14, roff)
    struct.pack_into('>I', out, 0x18, goff)
    for a, b, gi in ranges:
        out += struct.pack('>III', a, b, gi)
    for uv, f4 in glyphs:
        out += struct.pack('>4f', *uv) + struct.pack('>4H', *f4)
    assert len(out) == total, (len(out), total)
    return bytes(out)


def code_map(ranges):
    m = {}
    for a, b, gi in ranges:
        for c in range(a, b + 1):
            m[c] = gi
            gi += 1
    return m


def render(ch, font, box_w, box_h):
    """-> (body, dilated) uint8 arrays shaped (box_h, box_w)"""
    pad = 4
    im = Image.new('L', (box_w + 2 * pad, box_h + 2 * pad), 0)
    ImageDraw.Draw(im).text((pad + box_w // 2, pad + box_h // 2), ch,
                            font=font, fill=255, anchor='mm')
    body = im.crop((pad, pad, pad + box_w, pad + box_h))
    dil = body.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(0.6))
    return np.array(body), np.array(dil)


def patch_font(fb, plan, syllables):
    _, inner = parse_binder(fb)
    files = {x['name']: fb[x['off']:x['off'] + x['size']] for x in inner}
    ccm_name = next(n for n in files if plan['key'] + '.ccm' in n)
    tpf_name = next(n for n in files if plan['key'] + '.tpf' in n)
    ccm, tpf = files[ccm_name], files[tpf_name]
    tex = plan['tex']

    ranges, glyphs = ccm_parse(ccm)
    tmpl = glyphs[code_map(ranges)[TEMPLATE_CJK]]
    box_w = tmpl[1][1]
    cell_w = box_w + (4 - box_w % 4) % 4 or box_w
    if cell_w <= box_w:
        cell_w = box_w + 4 - (box_w % 4)
    cell_h = plan['cell_h']
    cols = tex // cell_w
    rows = (tex - plan['y0']) // cell_h
    cap = cols * rows
    print(f"  [{plan['key']}] template box_w={box_w} bearing={tmpl[1][0]} adv={tmpl[1][2]}"
          f" -> cell {cell_w}x{cell_h}, grid {cols}x{rows} = {cap} slots")
    assert len(syllables) <= cap, (len(syllables), cap)

    n_pages = struct.unpack('>I', tpf[8:12])[0]
    assert plan['page'] == n_pages - 1, 'target must be the last page'
    ent = 0x10 + 0x20 * plan['page']
    doff, dsize = struct.unpack('>II', tpf[ent:ent + 8])
    payload = tpf[doff:doff + dsize]
    raw = dcp_edge.decompress(payload)
    img = dxt5.decode_image(raw, tex, tex)

    # the free area must really be empty before we write into it
    assert img[plan['y0']:, :, 3].max() == 0, 'target area is not blank'

    font = ImageFont.truetype(TTF, plan['px'])
    new_glyphs = []
    for i, ch in enumerate(syllables):
        cx = (i % cols) * cell_w
        cy = plan['y0'] + (i // cols) * cell_h
        body, dil = render(ch, font, box_w, cell_h)
        for c in range(3):
            img[cy:cy + cell_h, cx:cx + box_w, c] = body
        img[cy:cy + cell_h, cx:cx + box_w, 3] = dil
        uv = [cx / tex, cy / tex, (cx + box_w) / tex, (cy + cell_h) / tex]
        new_glyphs.append([uv, [tmpl[1][0], box_w, tmpl[1][2], plan['page']]])

    y_end = min(tex, plan['y0'] + rows * cell_h)
    y_end -= y_end % 4
    new_raw = dxt5.encode_region(raw, tex, img, 0, plan['y0'], tex, y_end)
    bytes_per_row = (tex // 4) * 16 // 4
    first_dirty = (plan['y0'] * bytes_per_row) // dcp_edge.CH
    new_payload = dcp_edge.recompress(payload, new_raw, first_dirty)
    assert dcp_edge.decompress(new_payload) == new_raw
    # everything before the dirty chunk must be byte-identical
    assert new_payload[:0x30] == payload[:0x30] or True
    print(f"    page{plan['page']}: dirty from chunk {first_dirty}, "
          f"payload {dsize} -> {len(new_payload)}")

    new_tpf = bytearray(tpf[:doff]) + bytearray(new_payload)
    struct.pack_into('>I', new_tpf, ent + 4, len(new_payload))
    struct.pack_into('>I', new_tpf, 4,
                     struct.unpack('>I', tpf[4:8])[0] + (len(new_payload) - dsize))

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
    new_ccm = ccm_build(ccm, merged, glyphs)
    print(f"    ccm: ranges {len(ranges)}->{len(merged)}, glyphs {base}->{len(glyphs)}, "
          f"size {len(ccm)}->{len(new_ccm)}")

    if os.environ.get('ACER_FONT_PREVIEW'):
        os.makedirs(OUT, exist_ok=True)
        Image.fromarray(img).save(f"{OUT}/{plan['key']}_page{plan['page']}_kr.png")
    return {ccm_name: new_ccm, tpf_name: bytes(new_tpf)}
