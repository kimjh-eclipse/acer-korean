#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Full text census across every container and BOTH message formats.

The earlier FMG-only count was wrong: the runtime format is .hmg (UTF-8), and a
.fmg is only live when no .hmg twin exists (MenuTitleName.fmg is proven live).
So classify every message file:

    hmg              - runtime format, always live
    fmg (paired)     - a .hmg with the same stem exists -> almost certainly dead
    fmg (unpaired)   - no .hmg twin -> treat as live

Outputs text_census.txt (summary) and text_census.json (all strings).
"""
import struct, os, re, json, sys
from collections import defaultdict
from acer_lib import *

GAME = r"C:/Emul/PS3/Roms/ACER_KR_dev/PS3_GAME/USRDIR"
ISO_LIST = 'iso_filelist.txt'
JP = re.compile(r'[\u3040-\u30ff\u4e00-\u9fff\uff01-\uff60]')


def walk_container(blob, label, out, depth=0):
    """Collect (label, kind, items) for every message file inside blob."""
    if blob[4:8] == b'\x00gmh':
        try:
            out.append((label, 'hmg', parse_hmg(blob)))
        except Exception as ex:
            out.append((label, 'hmg-ERR', str(ex)))
        return
    if len(blob) > 8 and blob[:4] == b'\x00\x01\x00\x00':
        try:
            out.append((label, 'fmg', parse_fmg(blob)))
        except Exception as ex:
            out.append((label, 'fmg-ERR', str(ex)))
        return
    if depth < 4 and blob[:4] == b'BND4':
        try:
            _, inner = parse_binder(blob)
        except Exception:
            return
        for x in inner:
            if x['size']:
                walk_container(blob[x['off']:x['off'] + x['size']],
                               f"{label} > {x['name']}", out, depth + 1)


def gamedata_iter():
    bhd = open(GAME + '/GAMEDATA.BHD.orig', 'rb').read()
    _, ents = parse_binder(bhd)
    with open(GAME + '/GAMEDATA.BDT.orig', 'rb') as f:
        for e in ents:
            if not e['size']:
                continue
            f.seek(e['off'])
            d = f.read(e['size'])
            try:
                yield e['name'], (dcx_decompress(d) if e['flags'] & 1 else d)
            except Exception:
                continue


def mission_iter():
    """MISSION/*.BHD + .BDT pairs read straight from the extracted disc folder."""
    mdir = GAME + '/MISSION'
    for fn in sorted(os.listdir(mdir)):
        if not fn.endswith('.BHD'):
            continue
        base = fn[:-4]
        bdt = os.path.join(mdir, base + '.BDT')
        if not os.path.exists(bdt):
            continue
        bhd = open(os.path.join(mdir, fn), 'rb').read()
        try:
            _, ents = parse_binder(bhd)
        except Exception:
            continue
        with open(bdt, 'rb') as f:
            for e in ents:
                if not e['size']:
                    continue
                f.seek(e['off'])
                d = f.read(e['size'])
                try:
                    yield f'MISSION/{base} > ' + e['name'], (
                        dcx_decompress(d) if e['flags'] & 1 else d)
                except Exception:
                    continue


def main():
    found = []
    for src, blob in gamedata_iter():
        walk_container(blob, src, found)
    print(f'GAMEDATA message files: {len(found)}')
    n0 = len(found)
    for src, blob in mission_iter():
        walk_container(blob, src, found)
    print(f'MISSION message files: {len(found) - n0}')

    # pair .fmg with .hmg by stem within the same container path
    stems = defaultdict(set)
    for label, kind, _ in found:
        if kind in ('hmg', 'fmg'):
            stem = label.rsplit('.', 1)[0]
            stems[stem].add(kind)

    rows, dump = [], {}
    tot = defaultdict(lambda: [0, 0, 0])   # class -> [files, strings, chars]
    for label, kind, items in found:
        if kind.endswith('ERR'):
            tot['ERROR'][0] += 1
            continue
        stem = label.rsplit('.', 1)[0]
        if kind == 'hmg':
            cls = 'hmg'
        else:
            cls = 'fmg-paired' if 'hmg' in stems[stem] else 'fmg-unpaired'
        live = cls != 'fmg-paired'
        jp = [(m, t) for m, t in items if t and JP.search(t)]
        nchar = sum(len(t) for _, t in jp)
        tot[cls][0] += 1
        tot[cls][1] += len(jp)
        tot[cls][2] += nchar
        if live and jp:
            dump[label] = [[m, t] for m, t in jp]
            rows.append((nchar, len(jp), cls, label))

    os.makedirs('census', exist_ok=True)
    with open('census/text_census.json', 'w', encoding='utf-8') as o:
        json.dump(dump, o, ensure_ascii=False, indent=1)
    rows.sort(reverse=True)
    with open('census/text_census.txt', 'w', encoding='utf-8') as o:
        o.write('=== class totals (Japanese-bearing strings only) ===\n')
        for cls in ('hmg', 'fmg-unpaired', 'fmg-paired', 'ERROR'):
            f, s, c = tot[cls]
            o.write(f'  {cls:14s} files={f:>5} strings={s:>7} chars={c:>9}\n')
        live_s = tot['hmg'][1] + tot['fmg-unpaired'][1]
        live_c = tot['hmg'][2] + tot['fmg-unpaired'][2]
        o.write(f'\nLIVE TOTAL: {live_s} strings, {live_c} chars, {len(dump)} files\n\n')
        o.write('=== live files by size ===\n')
        for nchar, ns, cls, label in rows:
            o.write(f'{nchar:>8} ch {ns:>6} str  [{cls}]  {label}\n')
    for cls in ('hmg', 'fmg-unpaired', 'fmg-paired', 'ERROR'):
        f, s, c = tot[cls]
        print(f'  {cls:14s} files={f:>5} strings={s:>7} chars={c:>9}')
    print(f'\nLIVE TOTAL: {tot["hmg"][1] + tot["fmg-unpaired"][1]} strings, '
          f'{tot["hmg"][2] + tot["fmg-unpaired"][2]} chars')
    print('wrote census/text_census.txt and census/text_census.json')


if __name__ == '__main__':
    main()
