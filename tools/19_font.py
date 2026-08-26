#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Full CCM parse + atlas decode for InGameFont.bnd. Reports code coverage and free space."""
import struct, os, zlib, sys
from collections import Counter
from acer_lib import *

GAME = r"C:/Emul/PS3/Roms/ACER_KR_dev/PS3_GAME/USRDIR"
OUT = 'font_out'
os.makedirs(OUT, exist_ok=True)

def dcp_edge_decompress(buf):
    """TPF texture payload: 'DCP\0EDGE' + DCS(unc,comp) then raw-deflate chunks
    separated by zero padding (no chunk table)."""
    assert buf[:8] == b'DCP\x00EDGE', buf[:8]
    i = buf.index(b'DCS\x00')
    unc, comp = struct.unpack('>II', buf[i+4:i+12])
    p, out = i + 12, bytearray()
    while len(out) < unc:
        while p < len(buf) and buf[p] == 0:
            p += 1
        do = zlib.decompressobj(-15)
        out += do.decompress(buf[p:])
        p = len(buf) - len(do.unused_data)
    assert len(out) == unc, (len(out), unc)
    return bytes(out)

def dds(w, h, data, fourcc=b'DXT5'):
    h_ = bytearray(128)
    h_[0:4] = b'DDS '
    struct.pack_into('<I', h_, 4, 124)
    struct.pack_into('<I', h_, 8, 0x1 | 0x2 | 0x4 | 0x1000 | 0x80000)
    struct.pack_into('<I', h_, 12, h)
    struct.pack_into('<I', h_, 16, w)
    struct.pack_into('<I', h_, 20, len(data))
    struct.pack_into('<I', h_, 76, 32)
    struct.pack_into('<I', h_, 80, 0x4)
    h_[84:88] = fourcc
    struct.pack_into('<I', h_, 108, 0x1000)
    return bytes(h_) + data

# ---- load InGameFont.bnd from GAMEDATA (.orig) ----
bhd = open(GAME + '/GAMEDATA.BHD.orig', 'rb').read()
_, ents = parse_binder(bhd)
e = next(x for x in ents if x['name'] == 'font\InGameFont.bnd')
with open(GAME + '/GAMEDATA.BDT.orig', 'rb') as f:
    f.seek(e['off'])
    fb = dcx_decompress(f.read(e['size']))
_, inner = parse_binder(fb)
files = {x['name']: fb[x['off']:x['off']+x['size']] for x in inner}
print('=== InGameFont.bnd ===')
for n, d in files.items():
    print(f'  {len(d):>9} {n}')

ccm = next(d for n, d in files.items() if n.endswith('ingame_big.ccm'))
u16 = lambda o: struct.unpack('>H', ccm[o:o+2])[0]
u32 = lambda o: struct.unpack('>I', ccm[o:o+4])[0]
print(f'\n=== ingame_big.ccm ===')
print(f'  size={u32(4)} (len {len(ccm)})  tex={u16(0x0a)}x{u16(0x0c)}  f0e={u16(0x0e)}')
nrange, nglyph = u16(0x10), u16(0x12)
roff, goff = u32(0x14), u32(0x18)
print(f'  ranges={nrange} @{roff:#x}   glyphs={nglyph} @{goff:#x}   f1c={ccm[0x1c:0x20].hex()}')
print(f'  range table end = {roff + 12*nrange:#x} (glyph off {goff:#x})')
print(f'  glyph table end = {goff + 24*nglyph:#x} (file {len(ccm):#x})')

# ---- ranges ----
ranges = []
for i in range(nrange):
    a, b, gi = struct.unpack('>III', ccm[roff+12*i: roff+12*i+12])
    ranges.append((a, b, gi))
covered = sum(b - a + 1 for a, b, _ in ranges)
print(f'\n  code points covered = {covered}')
BLOCKS = [(0x20,0x7f,'ASCII'), (0xa0,0x2ff,'Latin-1/ext'), (0x370,0x3ff,'Greek'),
          (0x400,0x4ff,'Cyrillic'), (0x2000,0x206f,'Punct'), (0x2100,0x23ff,'Symbols'),
          (0x2500,0x27bf,'Box/Dingbat'), (0x3000,0x303f,'CJK punct'),
          (0x3040,0x309f,'Hiragana'), (0x30a0,0x30ff,'Katakana'),
          (0x4e00,0x9fff,'CJK ideographs'), (0xac00,0xd7a3,'Hangul syllables'),
          (0x1100,0x11ff,'Hangul jamo'), (0xe000,0xf8ff,'PUA'),
          (0xff00,0xffef,'Fullwidth')]
tally = Counter()
for a, b, _ in ranges:
    for lo, hi, nm in BLOCKS:
        ov = max(0, min(b, hi) - max(a, lo) + 1)
        if ov:
            tally[nm] += ov
print('  unicode block coverage:')
for nm, c in tally.most_common():
    print(f'    {nm:18s} {c}')
print(f'  HANGUL PRESENT: {tally["Hangul syllables"] + tally["Hangul jamo"]} code points')

# ---- glyphs ----
tex_use = Counter()
maxv = [0.0, 0.0, 0.0]
for i in range(nglyph):
    r = ccm[goff+24*i: goff+24*i+24]
    u0, v0, u1, v1 = struct.unpack('>4f', r[:16])
    tid, pre, wid, adv = struct.unpack('>4H', r[16:24])
    tex_use[tid] += 1
    if tid < 3:
        maxv[tid] = max(maxv[tid], v1)
print(f'\n  glyphs per texture page: {dict(sorted(tex_use.items()))}')
for i in range(3):
    print(f'    page{i}: max v = {maxv[i]:.4f} -> lowest used row = {maxv[i]*1024:.0f}px '
          f'/ 1024  (free rows below: {1024 - maxv[i]*1024:.0f}px)')

# ---- decode atlas pages ----
tpf = next(d for n, d in files.items() if 'ingame_big.tpf' in n)
cnt = struct.unpack('>I', tpf[8:12])[0]
print(f'\n=== ingame_big.tpf: {cnt} pages ===')
try:
    from PIL import Image
    have_pil = True
except ImportError:
    have_pil = False
for i in range(cnt):
    p = 0x10 + 0x20*i
    doff, dsize = struct.unpack('>II', tpf[p:p+8])
    w, h = struct.unpack('>HH', tpf[p+12:p+16])
    raw = dcp_edge_decompress(tpf[doff:doff+dsize])
    path = f'{OUT}/big_page{i}'
    open(path + '.dds', 'wb').write(dds(w, h, raw))
    print(f'  page{i}: {w}x{h} comp={dsize} unc={len(raw)}')
    if have_pil:
        Image.open(path + '.dds').save(path + '.png')
print('PIL png export:', have_pil)
