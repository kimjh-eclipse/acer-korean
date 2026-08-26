#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Inject Hangul glyphs into the Scaleform font libraries.

config.xml FontMap (menu\\commonAhead.bnd) maps:
    $NormalFont -> DFP Heisei Gothic W5   = font001.swf
    $ListFont   -> DFP Souge W5 (italic)  = font002.swf
Both are DefineFont3 with 0 Hangul glyphs, so both need injecting.

Writes the rebuilt SWFs to font_out/ and returns them for the GAMEDATA build.
"""
import struct, zlib, os, sys
from collections import Counter
from importlib import import_module
from acer_lib import *
from swf_font import Font3, AlignZones, pack_rect
import swf_shape
from ttf_to_swf import Converter

g = import_module('26_gfx')
fs = import_module('29_fontswf')
rebuild_bnd = import_module('09_bnd_rebuild').rebuild_bnd

GAME = r"C:/Emul/PS3/Roms/ACER_KR_dev/PS3_GAME/USRDIR"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'font_out')
os.makedirs(OUT, exist_ok=True)

# Matches the median CJK cap height of the game's own font (see Converter docstring)
HANGUL_SHAPE_SCALE = 0.948

# font file -> TrueType face to source Hangul outlines from
FONT_SRC = {
    'font001.swf': r'C:/Windows/Fonts/malgun.ttf',     # $NormalFont (regular)
    'font002.swf': r'C:/Windows/Fonts/malgunbd.ttf',   # $ListFont (bold-ish display face)
}


def ks_x_1001_syllables():
    """The 2,350 precomposed syllables of the KS X 1001 Hangul block.

    Python's 'euc-kr' codec is really CP949, which covers all 11,172 syllables and
    would bloat the font by ~2.5 MB, so enumerate the KS X 1001 block directly:
    lead bytes 0xB0-0xC8, trail bytes 0xA1-0xFE.
    """
    out = []
    for lead in range(0xB0, 0xC9):
        for trail in range(0xA1, 0xFF):
            try:
                ch = bytes([lead, trail]).decode('euc-kr')
            except UnicodeDecodeError:
                continue
            if 0xAC00 <= ord(ch) <= 0xD7A3:
                out.append(ch)
    return out


def swf_deflate(plain):
    """plain is a full FWS file; emit the CWS equivalent."""
    assert plain[:3] == b'FWS'
    body = plain[8:]
    return b'CWS' + plain[3:4] + struct.pack('<I', len(plain)) + zlib.compress(body, 9)


def rebuild_swf(plain, new_tags):
    """new_tags: {tag_code: new_body}. Rebuilds the tag stream and fixes FileLength."""
    tags = g.walk(plain)
    head_end = tags[0][1] - 2
    # recover the exact header length (tag headers are variable), walk() gives body pos
    first_code, first_pos, first_len = tags[0]
    hdr_len = first_pos - 2 - (4 if first_len >= 0x3F else 0)
    out = bytearray(plain[:hdr_len])
    for code, pos, length in tags:
        body = new_tags.get(code, plain[pos:pos + length])
        if len(body) >= 0x3F:
            out += struct.pack('<H', (code << 6) | 0x3F) + struct.pack('<I', len(body))
        else:
            out += struct.pack('<H', (code << 6) | len(body))
        out += body
    struct.pack_into('<I', out, 4, len(out))
    return bytes(out)


def inject(name, blob, syllables):
    plain, _ = fs.swf_inflate(blob)
    tags = g.walk(plain)
    fbody = next(plain[p:p + l] for c, p, l in tags if c == 75)
    zbody = next((plain[p:p + l] for c, p, l in tags if c == 73), None)
    f = Font3(fbody)
    z = AlignZones(zbody) if zbody else None
    print(f'  {name}: {f.num} glyphs, name={f.name.decode("utf-8", "replace")!r}')

    cv = Converter(FONT_SRC[name], shape_scale=HANGUL_SHAPE_SCALE)
    have = set(f.codes)
    added = 0
    bounds_tmpl = pack_rect(0, 0, 0, 0)
    if f.has_layout:
        seen = {b for b in f.bounds}
        assert bounds_tmpl in seen, 'original does not use empty bounds'
    # Align zones (CSM hinting).  Keep the established mask=0 behavior by default.
    # The visible missing stems/spurs were caused by open SWF contours, not by CSM.
    # ACER_ZONE=dominant enables the original font's modal mask=3 record for a
    # separate A/B experiment without mixing that variable into the contour fix.
    import os as _os
    zone_tmpl = None
    if z is not None:
        if _os.environ.get('ACER_ZONE', '').lower() not in ('dominant', 'on', '3'):
            zone_tmpl = AlignZones.blank()
            print('    align zones: mask=0 (hinting off) for the new glyphs')
        else:
            candidates = [rec for rec in z.recs if rec[9] == 0b11]
            assert candidates, 'original font has no X+Y alignment-zone records'
            zone_tmpl, frequency = Counter(candidates).most_common(1)[0]
            print('    align zones: dominant original record %s mask=%#04x (%d/%d mask=3 glyphs)'
                  % (zone_tmpl.hex(), zone_tmpl[9], frequency, len(candidates)))
    for ch in syllables:
        cp = ord(ch)
        if cp in have or not cv.has(ch):
            continue
        contours, adv, _box = cv.glyph(ch)
        f.shapes.append(swf_shape.encode(contours))
        f.codes.append(cp)
        if f.has_layout:
            f.advance.append(adv)
            # Every one of the 7,648 original glyphs stores an EMPTY bounds rect
            # (bytes 08 00). Writing real outline bounds is non-conformant here and
            # made Scaleform render the glyphs distorted, so match the original.
            f.bounds.append(bounds_tmpl)
        if z is not None:
            z.recs.append(zone_tmpl)
        added += 1
    idx = f.sort_by_code()
    if z is not None:
        z.reorder(idx)
    assert f.codes == sorted(f.codes)
    assert len(f.shapes) == len(f.codes) == len(f.advance) == len(f.bounds)
    if z is not None:
        assert len(z.recs) == len(f.codes), (len(z.recs), len(f.codes))
    print(f'    added {added} Hangul glyphs -> {len(f.codes)} total')

    new_tags = {75: f.build()}
    if z is not None:
        new_tags[73] = z.build()
    new_plain = rebuild_swf(plain, new_tags)
    # verify by re-parsing what we just produced
    t2 = g.walk(new_plain)
    f2 = Font3(next(new_plain[p:p + l] for c, p, l in t2 if c == 75))
    assert f2.num == len(f.codes) and f2.codes == f.codes
    for ch in ('가', '기', '한', 'A'):
        assert ord(ch) in f2.codes, ch
    cws = swf_deflate(new_plain)
    print(f'    swf {len(plain)} -> {len(new_plain)} unc, {len(blob)} -> {len(cws)} CWS')
    open(f'{OUT}/{name}', 'wb').write(cws)
    return cws


def build_font_swfs():
    syl = ks_x_1001_syllables()
    extra = import_module('kr_text').needed_syllables()
    missing = [c for c in extra if c not in syl]
    if missing:
        syl = sorted(set(syl) | set(missing))
    print(f'Hangul syllables to inject: {len(syl)} (KS X 1001 + {len(missing)} extra)')
    swfs = fs.load_font_swfs()
    return {n: inject(n, swfs[n], syl) for n in FONT_SRC}


def main():
    new = build_font_swfs()
    bhd = open(GAME + '/GAMEDATA.BHD.orig', 'rb').read()
    _, ents = parse_binder(bhd)
    e = next(x for x in ents if x['name'] == 'menu\\commonAhead.bnd')
    with open(GAME + '/GAMEDATA.BDT.orig', 'rb') as fh:
        fh.seek(e['off'])
        d = fh.read(e['size'])
    cont = dcx_decompress(d) if e['flags'] & 1 else d
    _, inner = parse_binder(cont)
    repl = {}
    for x in inner:
        base = x['name'].split('\\')[-1]
        if base in new:
            repl[x['name']] = new[base]
    assert len(repl) == len(new), repl.keys()
    nc = rebuild_bnd(cont, repl)
    print(f'commonAhead.bnd {len(cont)} -> {len(nc)}')
    open(f'{OUT}/commonAhead.bnd', 'wb').write(nc)
    print('saved font_out/commonAhead.bnd for the GAMEDATA build')


if __name__ == '__main__':
    main()
