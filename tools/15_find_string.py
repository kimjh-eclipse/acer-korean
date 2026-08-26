#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Locate a UTF-16BE string inside GAMEDATA containers (one level into BND4)."""
import sys
from acer_lib import *

needle = (sys.argv[1] if len(sys.argv) > 1 else 'セーブデータを作成します').encode('utf-16-be')
prefixes = ('menu\\', 'fe\\', 'system\\', 'com\\')
entries = load_gamedata_entries()
cands = [n for n in entries if n.startswith(prefixes) and entries[n]['size']]
print(f'{len(cands)} containers to scan')
hits = 0
for n in cands:
    try:
        data = read_gamedata(entries[n])
    except Exception:
        continue
    if needle not in data:
        continue
    hits += 1
    shown = False
    if data[:4] == b'BND4':
        try:
            _, ie = parse_binder(data)
            for e in ie:
                if e['size'] and needle in data[e['off']:e['off']+e['size']]:
                    print(f'  {n} > {e["name"]}')
                    shown = True
        except Exception:
            pass
    if not shown:
        print(f'  {n}')
print(f'containers with hit: {hits}')
