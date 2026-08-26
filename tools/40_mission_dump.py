#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Dump a MISSION archive's text, marking what the global line map already covers.

Usage:
    python 39_mission_dump.py            # per-mission remaining-work summary
    python 39_mission_dump.py M01_020    # dump one mission's untranslated strings
"""
import os, sys
from importlib import import_module
from acer_lib import parse_binder, parse_fmg, dcx_decompress
from kr_mission import global_line_map, tr_line

def id_edits():
    """Same hand-translated id tables 24_build_all applies, so the summary is honest."""
    from kr_batch2 import M01_010_MES
    from kr_tutorial import TUTORIAL
    return {'M01_010': {'FeMesMis.fmg': M01_010_MES},
            'M30_150': {'FeMesMis.fmg': TUTORIAL},
            'M30_160': {'FeMesMis.fmg': TUTORIAL}}

GAME = r"C:/Emul/PS3/Roms/ACER_KR_dev/PS3_GAME/USRDIR"
MDIR = os.path.join(GAME, 'MISSION')
JP = lambda s: any('\u3040' <= c <= '\u9fff' or '\uff66' <= c <= '\uff9d' for c in s)


def missions():
    return sorted({fn[:-9] for fn in os.listdir(MDIR) if fn.endswith('.BHD.orig')})


def read_fmgs(name):
    """-> [(inner_name, [(id, text), ...]), ...] from the pristine archive."""
    bhd = open(os.path.join(MDIR, name + '.BHD.orig'), 'rb').read()
    _, ents = parse_binder(bhd)
    out = []
    with open(os.path.join(MDIR, name + '.BDT.orig'), 'rb') as f:
        for e in ents:
            if not e['size'] or not e['name'].endswith('.fmg'):
                continue
            f.seek(e['off'])
            d = f.read(e['size'])
            plain = dcx_decompress(d) if e['flags'] & 1 else d
            out.append((e['name'].split(chr(92))[-1], parse_fmg(plain)))
    return out


def remaining(name, lm, ids=None):
    """-> (todo, [(inner, id, text)]) where todo counts untranslated JP chars."""
    todo, rows = 0, []
    ids = (ids or {}).get(name, {})
    for inner, items in read_fmgs(name):
        done = ids.get(inner, {})
        for mid, txt in items:
            if not txt or not JP(txt) or mid in done:
                continue
            lines = txt.split(chr(10))
            if all((not JP(ln)) or tr_line(lm, ln) != ln for ln in lines):
                continue                       # fully covered by the line map
            todo += sum(len(ln) for ln in lines
                        if JP(ln) and tr_line(lm, ln) == ln)
            rows.append((inner, mid, txt))
    return todo, rows


def main():
    lm, ids = global_line_map(), id_edits()
    if len(sys.argv) > 1:
        name = sys.argv[1]
        todo, rows = remaining(name, lm, ids)
        print(f'# {name}: {len(rows)} strings, {todo} untranslated JP chars')
        cur = None
        for inner, mid, txt in rows:
            if inner != cur:
                print(f'\n## {inner}')
                cur = inner
            print(f'{mid}\t{txt}')
        return
    tot = 0
    for nm in missions():
        todo, rows = remaining(nm, lm, ids)
        tot += todo
        if todo:
            print(f'{nm}\t{len(rows):5d} strings\t{todo:6d} chars')
    print(f'TOTAL untranslated: {tot} chars')


if __name__ == '__main__':
    main()
