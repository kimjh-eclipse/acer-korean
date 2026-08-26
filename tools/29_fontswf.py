#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Inspect the real Scaleform font libraries: menu\\commonAhead.bnd > font00*.swf.

CWS = zlib-compressed SWF: 'CWS' + version + u32 uncompressed length, then the
remainder is a zlib stream that inflates to the tag body.
"""
import struct, zlib, sys
from collections import Counter
from acer_lib import *
from importlib import import_module

g = import_module('26_gfx')
GAME = r"C:/Emul/PS3/Roms/ACER_KR_dev/PS3_GAME/USRDIR"


def load_font_swfs():
    bhd = open(GAME + '/GAMEDATA.BHD.orig', 'rb').read()
    _, ents = parse_binder(bhd)
    e = next(x for x in ents if x['name'] == 'menu\\commonAhead.bnd')
    with open(GAME + '/GAMEDATA.BDT.orig', 'rb') as f:
        f.seek(e['off'])
        d = f.read(e['size'])
    c = dcx_decompress(d) if e['flags'] & 1 else d
    _, inner = parse_binder(c)
    return {x['name'].split('\\')[-1]: c[x['off']:x['off'] + x['size']]
            for x in inner if x['name'].endswith('.swf')}


def swf_inflate(b):
    assert b[:3] == b'CWS', b[:4]
    unc = struct.unpack('<I', b[4:8])[0]
    body = zlib.decompress(b[8:])
    return b'FWS' + b[3:4] + struct.pack('<I', unc) + body, unc


def cstr(b, p):
    z = b.index(b'\x00', p)
    return b[p:z].decode('latin-1', 'replace'), z + 1


def main():
    swfs = load_font_swfs()
    for name, blob in swfs.items():
        plain, unc = swf_inflate(blob)
        print(f'=== {name}: {len(blob)} -> {len(plain)} (declared {unc}) ===')
        tags = g.walk(plain)
        c = Counter(t[0] for t in tags)
        for code, n in sorted(c.items()):
            print(f'    {code:>5} {g.TAGS.get(code, "?"):<30} x{n}')
        for code, pos, length in tags:
            body = plain[pos:pos + length]
            if code in (48, 75):          # DefineFont2 / DefineFont3
                fid = struct.unpack('<H', body[:2])[0]
                flags = body[2]
                nlen = body[4]
                fname = body[5:5 + nlen].decode('latin-1', 'replace')
                ng = struct.unpack('<H', body[5 + nlen:7 + nlen])[0]
                wide_off = bool(flags & 0x08)
                print(f'    -> {g.TAGS[code]} id={fid} flags={flags:#04x} '
                      f'glyphs={ng} wideOffsets={wide_off} name={fname!r}')
            elif code == 56:              # ExportAssets
                cnt = struct.unpack('<H', body[:2])[0]
                p, items = 2, []
                for _ in range(cnt):
                    cid = struct.unpack('<H', body[p:p + 2])[0]
                    p += 2
                    nm, p = cstr(body, p)
                    items.append((cid, nm))
                print(f'    -> EXPORT {items}')
            elif code == 1005:
                print(f'    -> GFX_DefineCompactedFont len={length}')
            elif code == 88:
                fid = struct.unpack('<H', body[:2])[0]
                nm, _ = cstr(body, 2)
                print(f'    -> DefineFontName id={fid} {nm!r}')


if __name__ == '__main__':
    main()
