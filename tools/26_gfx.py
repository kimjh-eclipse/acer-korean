#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Walk the SWF/GFX tag stream of a Scaleform .gfx file and report font-related tags."""
import struct, sys
from collections import Counter

TAGS = {
    0: 'End', 1: 'ShowFrame', 9: 'SetBackgroundColor', 10: 'DefineFont',
    13: 'DefineFontInfo', 26: 'PlaceObject2', 39: 'DefineSprite',
    43: 'FrameLabel', 48: 'DefineFont2', 62: 'DefineFontInfo2',
    73: 'DefineFontAlignZones', 75: 'DefineFont3', 88: 'DefineFontName',
    91: 'DefineFont4', 37: 'DefineEditText', 33: 'DefineText2', 11: 'DefineText',
    69: 'FileAttributes', 77: 'Metadata', 1000: 'GFX_ExporterInfo',
    1001: 'GFX_DefineExternalImage', 1002: 'GFX_FontTextureInfo',
    1003: 'GFX_DefineExternalGradientImage', 1004: 'GFX_DefineGradientMap',
    1005: 'GFX_DefineCompactedFont', 1006: 'GFX_DefineExternalSound',
    1007: 'GFX_DefineExternalStreamSound', 1008: 'GFX_DefineSubImage',
    1009: 'GFX_DefineExternalImage2',
}

def rect_bits(data, pos):
    nbits = data[pos] >> 3
    total = 5 + nbits * 4
    return pos + (total + 7) // 8

def walk(data):
    assert data[:3] in (b'GFX', b'CFX', b'FWS'), data[:4]
    pos = 8
    pos = rect_bits(data, pos)
    pos += 4  # framerate + framecount
    out = []
    while pos < len(data):
        if pos + 2 > len(data):
            break
        th = struct.unpack('<H', data[pos:pos+2])[0]
        pos += 2
        code, length = th >> 6, th & 0x3F
        if length == 0x3F:
            length = struct.unpack('<I', data[pos:pos+4])[0]
            pos += 4
        out.append((code, pos, length))
        if code == 0:
            break
        pos += length
    return out

def main(path_desc, data):
    tags = walk(data)
    c = Counter(t[0] for t in tags)
    print(f'=== {path_desc}: {len(tags)} tags ===')
    for code, n in sorted(c.items()):
        print(f'   {code:>5} {TAGS.get(code, "?"):<32} x{n}')
    for code, pos, length in tags:
        if code in (10, 48, 75, 91, 1005, 88, 13, 62, 1002):
            body = data[pos:pos+length]
            fid = struct.unpack('<H', body[:2])[0] if length >= 2 else -1
            name = ''
            if code in (48, 75):
                flags = body[2]
                nlen = body[4]
                name = body[5:5+nlen].decode('latin-1', 'replace')
            elif code == 88:
                z = body.index(b'\x00', 2)
                name = body[2:z].decode('latin-1', 'replace')
            elif code == 1005:
                name = f'(compacted font, {length} B)'
            print(f'   -> {TAGS.get(code, code)} id={fid} len={length} {name!r}')

if __name__ == '__main__':
    from acer_lib import *
    GAME = r"C:/Emul/PS3/Roms/ACER_KR_dev/PS3_GAME/USRDIR"
    bhd = open(GAME+'/GAMEDATA.BHD.orig','rb').read()
    _, ents = parse_binder(bhd)
    by = {e['name']: e for e in ents}
    src = open(GAME+'/GAMEDATA.BDT.orig','rb')
    def load(e):
        src.seek(e['off']); d = src.read(e['size'])
        return dcx_decompress(d) if e['flags'] & 1 else d
    for cname, inner_key in (('menu\select\se001.bnd', 'se001.gfx'),
                             ('menu\select\se011.bnd', 'se011.gfx')):
        cont = load(by[cname])
        _, inner = parse_binder(cont)
        x = next(i for i in inner if i['name'].endswith(inner_key))
        main(inner_key, cont[x['off']:x['off']+x['size']])
    for n in ('menu\story\gfx\template\t000.gfx',):
        main(n, load(by[n]))
    src.close()
