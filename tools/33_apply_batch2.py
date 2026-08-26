#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build helpers for the target shapes batch 2 needs, which 24_build_all did not
handle yet:

  * nested BND     - menu\\common.bnd > MissionName.bnd > info\\mission\\*.fmg
  * MISSION archive - MISSION/M*.BHD + .BDT, a separate pair of files on disk

Both are exposed as functions the unified build calls, so there is still one
build entry point.
"""
import struct, os
from importlib import import_module
from acer_lib import *

rebuild_bnd = import_module('09_bnd_rebuild').rebuild_bnd
from kr_text import align_colons
from kr_mission import tr_line
GAME = r"C:/Emul/PS3/Roms/ACER_KR_dev/PS3_GAME/USRDIR"


def replace_nested(blob, path, new_bytes):
    """Replace an inner file addressed by a list of name suffixes, rebuilding every
    BND level on the way back out."""
    _, inner = parse_binder(blob)
    suffix = path[0]
    target = next(x for x in inner if x['name'].endswith(suffix) and x['size'])
    sub = blob[target['off']:target['off'] + target['size']]
    payload = new_bytes if len(path) == 1 else replace_nested(sub, path[1:], new_bytes)
    return rebuild_bnd(blob, {target['name']: payload})


def find_nested(blob, path):
    _, inner = parse_binder(blob)
    target = next(x for x in inner if x['name'].endswith(path[0]) and x['size'])
    sub = blob[target['off']:target['off'] + target['size']]
    return sub if len(path) == 1 else find_nested(sub, path[1:])


def patch_mission_names(common_blob, line_map):
    """Translate objective / failure lines inside MissionName.bnd by source string.

    Every mission reuses a small set of lines, so matching on the Japanese text
    covers all ~100 missions from one table. Lines are newline-joined lists, so
    translate line by line and keep anything unmatched as-is.
    """
    mn = find_nested(common_blob, ['MissionName.bnd'])
    _, entries = parse_binder(mn)
    repl, hit, miss = {}, 0, set()
    for x in entries:
        if not x['size'] or not x['name'].endswith('.fmg'):
            continue
        blob = mn[x['off']:x['off'] + x['size']]
        items = parse_fmg(blob)
        new_items = []
        changed = False
        for mid, txt in items:
            if txt is None:
                new_items.append((mid, txt))
                continue
            lines = []
            for ln in txt.split('\n'):
                new = tr_line(line_map, ln)
                lines.append(new)
                if new != ln:
                    hit += 1
                    changed = True
                elif any('\u3040' <= c <= '\u9fff' for c in ln):
                    miss.add(ln)
            new_items.append((mid, '\n'.join(lines)))
        if changed:
            repl[x['name']] = build_fmg(new_items)
    new_mn = rebuild_bnd(mn, repl)
    out = replace_nested(common_blob, ['MissionName.bnd'], new_mn)
    print(f'  MissionName.bnd: {len(repl)} mission files, {hit} lines translated'
          + (f', UNMATCHED {sorted(miss)}' if miss else ''))
    return out


def patch_all_missions(line_map, id_edits=None):
    """Apply the global Japanese->Korean line map to every MISSION archive.

    id_edits maps a mission name to {inner_suffix: {id: text}} for the missions
    that have a hand-translated table; the line map fills in the boilerplate
    everywhere else. Returns (missions_touched, strings_changed).
    """
    import os as _os
    mdir = _os.path.join(GAME, 'MISSION')
    id_edits = id_edits or {}
    names = sorted({fn[:-4] for fn in _os.listdir(mdir)
                    if fn.endswith('.BHD') and '.orig' not in fn})
    touched = total = 0
    for nm in names:
        n = patch_mission_archive(nm, id_edits.get(nm, {}), line_map, quiet=True)
        if n:
            touched += 1
            total += n
    print(f'  MISSION archives: {touched}/{len(names)} touched, {total} strings translated')
    return touched, total


def patch_mission_archive(name, edits, line_map=None, quiet=False):
    """edits: {inner_name_suffix: {id: text}} for MISSION/<name>.BHD + .BDT.

    The pair is small, so both files are rewritten wholesale - no slot limit.
    Reads from .orig if present, otherwise snapshots the pristine files first.
    """
    mdir = os.path.join(GAME, 'MISSION')
    bhd_p, bdt_p = os.path.join(mdir, name + '.BHD'), os.path.join(mdir, name + '.BDT')
    for p in (bhd_p, bdt_p):
        if not os.path.exists(p + '.orig'):
            import shutil
            shutil.copyfile(p, p + '.orig')
    bhd = bytearray(open(bhd_p + '.orig', 'rb').read())
    bdt = open(bdt_p + '.orig', 'rb').read()
    meta, ents = parse_binder(bytes(bhd))
    es = meta['entry_size']
    align = 0x10
    offs = [e['off'] for e in ents if e['size'] > 0]
    while align < 0x800 and all(o % (align * 2) == 0 for o in offs):
        align *= 2
    first = min(offs)
    out = bytearray(bdt[:first])
    changed = 0
    pos = first
    new_recs = []
    for e in ents:
        if e['size'] == 0:
            new_recs.append((e, e['off'], 0, e['size2']))
            continue
        payload = bdt[e['off']:e['off'] + e['size']]
        unc = e['size2']
        suffix = next((s for s in edits if e['name'].endswith(s)), None)
        if suffix or (line_map and e['name'].endswith('.fmg')):
            plain = dcx_decompress(payload) if e['flags'] & 1 else payload
            items = parse_fmg(plain)
            mapping = edits.get(suffix, {}) if suffix else {}
            def _tr(mid, t):
                if mid in mapping:
                    return align_colons(mapping[mid])
                if line_map and t:
                    # split on chr(10) only: splitlines() would drop a trailing newline
                    lines = [tr_line(line_map, ln) for ln in t.split(chr(10))]
                    return chr(10).join(lines)
                return t
            new_items = [(m, _tr(m, t)) for m, t in items]
            new_plain = build_fmg(new_items)
            n = sum(1 for (m, a), (_, b) in zip(items, new_items) if a != b)
            payload = dcx_compress_edge(new_plain) if e['flags'] & 1 else new_plain
            unc = len(new_plain)
            changed += n
            if not quiet and n:
                print(f'  {name} > {e["name"].split(chr(92))[-1]}: {n} strings')
        pad = (-len(out)) % align
        out += b'\x00' * pad
        new_recs.append((e, len(out), len(payload), unc))
        out += payload
    for e, off, size, unc in new_recs:
        p = e['entry_pos']
        struct.pack_into('>Q', bhd, p + 8, size)
        struct.pack_into('>Q', bhd, p + 16, unc)
        if es == 0x28:
            struct.pack_into('>Q', bhd, p + 24, off)
        else:
            struct.pack_into('>I', bhd, p + 24, off)
    open(bdt_p, 'wb').write(bytes(out))
    open(bhd_p, 'wb').write(bytes(bhd))
    if not quiet:
        print(f'  {name}: BDT {len(bdt)} -> {len(out)} (align {align:#x}), {changed} strings')
    return changed


def verify_mission_archive(name, suffix, keys):
    mdir = os.path.join(GAME, 'MISSION')
    bhd = open(os.path.join(mdir, name + '.BHD'), 'rb').read()
    _, ents = parse_binder(bhd)
    with open(os.path.join(mdir, name + '.BDT'), 'rb') as f:
        e = next(x for x in ents if x['name'].endswith(suffix))
        f.seek(e['off'])
        d = f.read(e['size'])
    plain = dcx_decompress(d) if e['flags'] & 1 else d
    got = dict(parse_fmg(plain))
    for k in keys:
        print(f'  {name} {suffix} [{k}] = {got[k]!r}')
