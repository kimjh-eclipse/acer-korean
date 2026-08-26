#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""BND4 (BE) rebuild: replace inner files, recompute offsets. Verify byte-exact roundtrip."""
import struct, sys
from acer_lib import *

def detect_align(offs):
    """Largest power-of-two <= 0x800 that divides every original data offset.
    LAUNCHDATA.BND uses 0x800; inner BNDs use 0x10. Repacking at the wrong
    alignment silently changes the whole layout, so never assume 0x10."""
    a = 0x800
    while a > 1 and any(o % a for o in offs):
        a //= 2
    return max(a, 1)

def rebuild_bnd(data, replacements=None, align=None):
    """replacements: dict name -> new bytes. Returns new BND4 blob.
    Preserves header, entry order, name table; recomputes data offsets/sizes."""
    replacements = replacements or {}
    meta, entries = parse_binder(data)
    assert meta['magic'] == 'BND4'
    es = meta['entry_size']
    header_end = 0x40 + es * meta['count']
    # name table follows entries (find min nameoff)
    nameoffs = [struct.unpack('>I', data[e['entry_pos']+ (32 if es==0x28 else 32):e['entry_pos']+(36 if es==0x28 else 36)])[0] for e in entries]
    # figure data start: min data offset among entries with size>0
    data_offs = [e['off'] for e in entries if e['size'] > 0]
    data_start = min(data_offs) if data_offs else len(data)
    if align is None:
        align = detect_align(data_offs) if data_offs else 0x10
    # alignment of original entries
    out = bytearray(data[:data_start])
    new_entries = []
    pos = data_start
    for e in entries:
        payload = replacements.get(e['name'], data[e['off']:e['off']+e['size']])
        if e['size'] == 0 and e['name'] not in replacements:
            new_entries.append((e, e['off'], 0))
            continue
        # align to 0x10 like original (offsets in orig: check alignment)
        pad = (-len(out)) % align
        out += b'\x00' * pad
        off = len(out)
        out += payload
        new_entries.append((e, off, len(payload)))
    # patch entry records
    for e, off, size in new_entries:
        p = e['entry_pos']
        struct.pack_into('>Q', out, p+8, size)
        struct.pack_into('>Q', out, p+16, size)
        if es == 0x28:
            struct.pack_into('>Q', out, p+24, off)
        else:
            struct.pack_into('>I', out, p+24, off)
    return bytes(out)

if __name__ == '__main__':
    d = open(r'C:/Emul/Switch/패치유틸.xdeltaUI/work_acer/extract/menu/story/m01_030_1.bnd','rb').read()
    r = rebuild_bnd(d)
    print('identity rebuild equal:', r == d, len(d), len(r))
    if r != d:
        for i in range(min(len(d), len(r))):
            if d[i] != r[i]:
                print('diff at', hex(i))
                print('orig:', d[i-16:i+16].hex())
                print('mine:', r[i-16:i+16].hex())
                break
