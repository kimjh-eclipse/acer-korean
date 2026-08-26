#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Full GAMEDATA.BHD/BDT rewriter - removes the per-entry slot size limit.

Layout rules verified against the original (10,211 data entries, 0 mismatches):
  - payloads are written in ascending original-offset order, aligned to 0x800
  - entries with size 0 carry the offset of the end of the preceding payload

Usage:
    python 23_rebuild_bdt.py --verify          # dry run: recompute the BHD with no
                                               # replacements, require byte equality
    python 23_rebuild_bdt.py --font            # rewrite with the Korean font baked in
"""
import struct, os, sys, hashlib, time
from acer_lib import *

GAME = r"C:/Emul/PS3/Roms/ACER_KR_dev/PS3_GAME/USRDIR"
BHD_P, BDT_P = GAME + '/GAMEDATA.BHD', GAME + '/GAMEDATA.BDT'
ALIGN = 0x800
CHUNK = 32 * 1024 * 1024


def plan(replacements):
    """-> (new_bhd_bytes, [(entry, new_off, payload_or_None, orig_off, size)])"""
    bhd = bytearray(open(BHD_P + '.orig', 'rb').read())
    _, ents = parse_binder(bytes(bhd))
    order = sorted(ents, key=lambda e: (e['off'], 0 if e['size'] else 1))
    steps, pos, end = [], None, None
    first = min(e['off'] for e in ents if e['size'] > 0)
    pos = first
    for e in order:
        if e['size'] == 0 and e['name'] not in replacements:
            steps.append((e, end if end is not None else e['off'], None, 0))
            continue
        payload = replacements.get(e['name'])
        size = len(payload) if payload is not None else e['size']
        pos = (pos + ALIGN - 1) // ALIGN * ALIGN
        steps.append((e, pos, payload, size))
        end = pos + size
        pos = end
    for e, off, payload, size in steps:
        p = e['entry_pos']
        struct.pack_into('>Q', bhd, p + 8, size)
        if payload is not None:
            struct.pack_into('>Q', bhd, p + 16, replacements['__unc__'][e['name']])
        struct.pack_into('>Q', bhd, p + 24, off)
    return bytes(bhd), steps


def verify():
    orig_bhd = open(BHD_P + '.orig', 'rb').read()
    new_bhd, steps = plan({})
    same = new_bhd == orig_bhd
    print(f'dry-run BHD identical to original: {same}')
    if not same:
        for i in range(len(orig_bhd)):
            if orig_bhd[i] != new_bhd[i]:
                print(f'  first diff at {i:#x} (entry {(i-0x40)//0x28})')
                break
    total = max(off + size for _, off, _, size in steps)
    print(f'planned BDT size: {total} ({total/1e9:.3f} GB), '
          f'original: {os.path.getsize(BDT_P + ".orig")}')
    return same


def rewrite(replacements, in_place=True):
    """in_place writes straight to GAMEDATA.BDT (truncating first, so it needs no
    extra free space). The source is always GAMEDATA.BDT.orig, so an interrupted
    write is recoverable by re-running the build."""
    new_bhd, steps = plan(replacements)
    total = max(off + size for _, off, _, size in steps)
    free = os.statvfs('/c') if hasattr(os, 'statvfs') else None
    print(f'writing {total/1e9:.3f} GB ...')
    t0 = time.time()
    src = open(BDT_P + '.orig', 'rb')
    tmp = BDT_P if in_place else BDT_P + '.new'
    with open(tmp, 'wb') as out:
        for e, off, payload, size in steps:
            if size == 0:
                continue
            if out.tell() < off:
                out.write(b'\x00' * (off - out.tell()))
            assert out.tell() == off, (out.tell(), off)
            if payload is not None:
                out.write(payload)
            else:
                src.seek(e['off'])
                left = size
                while left:
                    b = src.read(min(left, CHUNK))
                    out.write(b)
                    left -= len(b)
        # keep the original tail padding so the file length stays 0x800-aligned
        pad = (-out.tell()) % ALIGN
        if pad:
            out.write(b'\x00' * pad)
    src.close()
    print(f'  wrote {os.path.getsize(tmp)} bytes in {time.time()-t0:.0f}s')
    if tmp != BDT_P:
        os.replace(tmp, BDT_P)
    open(BHD_P, 'wb').write(new_bhd)
    print('GAMEDATA.BHD / .BDT replaced')


def build_font_payload():
    """Bake the Korean HUD font (CCM/TPF) straight from GAMEDATA.orig.

    This used to read the patched LAUNCHDATA.BND, but the game never opens that
    file, so depending on it was pointless coupling. Everything now derives from
    the pristine GAMEDATA pair.
    """
    from importlib import import_module
    hf = import_module('35_hud_font')
    rebuild_bnd = import_module('09_bnd_rebuild').rebuild_bnd
    inj = import_module('30_inject_hangul_swf')

    bhd = open(BHD_P + '.orig', 'rb').read()
    _, ents = parse_binder(bhd)
    e = next(x for x in ents if x['name'] == 'font' + chr(92) + 'InGameFont.bnd')
    with open(BDT_P + '.orig', 'rb') as f:
        f.seek(e['off'])
        d = f.read(e['size'])
    fb0 = dcx_decompress(d) if e['flags'] & 1 else d

    # full KS X 1001 coverage - in-mission HUD text needs the same set as the menus
    syl = inj.ks_x_1001_syllables()
    fb = hf.build(fb0, syl)
    blob = dcx_compress_edge(fb)
    assert dcx_decompress(blob) == fb
    print(f'HUD font: unc {len(fb0)}->{len(fb)} dcx {e["size"]}->{len(blob)}')
    return fb, blob


if __name__ == '__main__':
    if '--verify' in sys.argv:
        sys.exit(0 if verify() else 1)
    if '--font' in sys.argv:
        assert verify(), 'dry-run verification failed; refusing to rewrite'
        fb, blob = build_font_payload()
        name = 'font\\InGameFont.bnd'
        rewrite({name: blob, '__unc__': {name: len(fb)}})
    else:
        print(__doc__)
