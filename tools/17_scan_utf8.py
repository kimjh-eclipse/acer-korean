#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Scan GAMEDATA containers for a UTF-8 needle (catches .hmg, which the UTF-16 census missed)."""
import sys
from acer_lib import *

needles = sys.argv[1:] or ['キングゲイナー', 'プレイするタイトルを選んでください']
pats = [(n, n.encode('utf-8')) for n in needles]
entries = load_gamedata_entries()
cands = [n for n in entries if entries[n]['size']]
print(f'{len(cands)} containers')
for cn in cands:
    try:
        data = read_gamedata(entries[cn])
    except Exception:
        continue
    if not any(p in data for _, p in pats):
        continue
    inner_hits = []
    if data[:4] == b'BND4':
        try:
            _, ie = parse_binder(data)
            for e in ie:
                if not e['size']:
                    continue
                seg = data[e['off']:e['off']+e['size']]
                for label, p in pats:
                    if p in seg:
                        inner_hits.append((e['name'], label, seg[:8]))
        except Exception:
            pass
    if inner_hits:
        for nm, label, magic in inner_hits:
            print(f'  {cn} > {nm}  [{label}]  magic={magic[:8].hex()}')
    else:
        for label, p in pats:
            if p in data:
                print(f'  {cn}  [{label}]  magic={data[:8].hex()}')
