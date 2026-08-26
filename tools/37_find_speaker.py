#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Exhaustive search for a string across GAMEDATA and every MISSION archive,
in both UTF-16BE (.fmg) and UTF-8 (.hmg), recursing into nested BNDs."""
import os, sys
from acer_lib import *

GAME = r"C:/Emul/PS3/Roms/ACER_KR_dev/PS3_GAME/USRDIR"
args = sys.argv[1:]
detail = '--detail' in args
args = [x for x in args if x != '--detail']
needle = args[0] if args else 'クワトロ'
PATS = [('utf-16-be', needle.encode('utf-16-be')),
        ('utf-8', needle.encode('utf-8')),
        ('shift_jis', needle.encode('shift_jis')),
        ('utf-16-le', needle.encode('utf-16-le'))]


def scan(blob, label, hits, depth=0):
    for enc, pat in PATS:
        if pat in blob:
            if blob[4:8] == b'\x00gmh' or blob[:4] == b'\x00\x01\x00\x00':
                rows = []
                if detail:
                    try:
                        items = parse_hmg(blob) if blob[4:8] == b'\x00gmh' else parse_fmg(blob)
                        rows = [(mid, txt) for mid, txt in items if txt and needle in txt]
                    except Exception as ex:
                        rows = [('parse-error', repr(ex))]
                hits.append((label, enc, rows))
                return
    if depth < 4 and blob[:4] == b'BND4':
        try:
            _, inner = parse_binder(blob)
        except Exception:
            return
        for x in inner:
            if x['size']:
                scan(blob[x['off']:x['off'] + x['size']],
                     f"{label} > {x['name'].split(chr(92))[-1]}", hits, depth + 1)


def main():
    hits = []
    bhd = open(GAME + '/GAMEDATA.BHD.orig', 'rb').read()
    _, ents = parse_binder(bhd)
    with open(GAME + '/GAMEDATA.BDT.orig', 'rb') as f:
        for e in ents:
            if not e['size']:
                continue
            f.seek(e['off'])
            d = f.read(e['size'])
            try:
                d = dcx_decompress(d) if e['flags'] & 1 else d
            except Exception:
                continue
            scan(d, e['name'], hits)
    print(f'GAMEDATA hits: {len(hits)}')

    mdir = os.path.join(GAME, 'MISSION')
    mhits = []
    for fn in sorted(os.listdir(mdir)):
        if not fn.endswith('.BHD') or fn.endswith('.BHD.orig'):
            continue
        base = fn[:-4]
        src = os.path.join(mdir, base + '.BDT.orig')
        hdr = os.path.join(mdir, base + '.BHD.orig')
        if not os.path.exists(src):
            src = os.path.join(mdir, base + '.BDT')
            hdr = os.path.join(mdir, fn)
        try:
            _, ents2 = parse_binder(open(hdr, 'rb').read())
        except Exception:
            continue
        with open(src, 'rb') as f:
            for e in ents2:
                if not e['size']:
                    continue
                f.seek(e['off'])
                d = f.read(e['size'])
                try:
                    d = dcx_decompress(d) if e['flags'] & 1 else d
                except Exception:
                    continue
                scan(d, f'MISSION/{base} > ' + e['name'].split(chr(92))[-1], mhits)
    print(f'MISSION hits: {len(mhits)}')
    for label, enc, rows in (hits + mhits):
        print(f'  [{enc}] {label}')
        for mid, txt in rows:
            print(f'      ID {mid}: {txt!r}')


if __name__ == '__main__':
    main()
