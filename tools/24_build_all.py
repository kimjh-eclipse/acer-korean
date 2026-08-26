#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Single source of truth for the GAMEDATA build: Korean font + Korean text in one
full BHD/BDT rewrite. Always reads GAMEDATA.*.orig, so it is idempotent.

The per-entry slot limit does not apply here, so text may grow freely.
"""
import struct, sys
from importlib import import_module
from acer_lib import *
from kr_text import TITLE_NAME, SE011_MSG, SE001_MSG, align_colons
from kr_batch2 import SE021_MSG, OBJECTIVE_LINES, M01_010_MES
from kr_tutorial import TUTORIAL
from kr_batch3 import (SE031_MSG, SE041_MSG, SE051_MSG,
                       SE061_MSG, SE071_MSG, SE081_MSG)
from kr_pilots import name_table
from kr_prologue import PROLOGUES
from kr_mission import global_line_map

rb = import_module('23_rebuild_bdt')
rebuild_bnd = import_module('09_bnd_rebuild').rebuild_bnd

GAME = rb.GAME
TEXT_JOBS = [
    ('menu\\common.bnd',        'menu\\MenuTitleName.fmg',   'fmg', TITLE_NAME),
    ('menu\\select\\se011.bnd', 'se011\\selectMessage.hmg',  'hmg', SE011_MSG),
    ('menu\\select\\se001.bnd', 'se001\\selectMessage.hmg',  'hmg', SE001_MSG),
    ('menu\\select\\se021.bnd', 'se021\\selectMessage.hmg',  'hmg', SE021_MSG),
    ('menu\\select\\se031.bnd', 'se031\\selectMessage.hmg',  'hmg', SE031_MSG),
    ('menu\\select\\se041.bnd', 'se041\\selectMessage.hmg',  'hmg', SE041_MSG),
    ('menu\\select\\se051.bnd', 'se051\\selectMessage.hmg',  'hmg', SE051_MSG),
    ('menu\\select\\se061.bnd', 'se061\\selectMessage.hmg',  'hmg', SE061_MSG),
    ('menu\\select\\se071.bnd', 'se071\\selectMessage.hmg',  'hmg', SE071_MSG),
    ('menu\\select\\se081.bnd', 'se081\\selectMessage.hmg',  'hmg', SE081_MSG),
]


def main():
    assert rb.verify(), 'dry-run layout verification failed'
    bhd = open(rb.BHD_P + '.orig', 'rb').read()
    _, ents = parse_binder(bhd)
    by = {e['name']: e for e in ents}
    src = open(rb.BDT_P + '.orig', 'rb')

    def load(e):
        src.seek(e['off'])
        d = src.read(e['size'])
        return dcx_decompress(d) if e['flags'] & 1 else d

    repl, unc = {}, {}

    # 1) font
    fb, blob = rb.build_font_payload()
    repl['font\\InGameFont.bnd'] = blob
    unc['font\\InGameFont.bnd'] = len(fb)

    # 2) Scaleform font libraries (menu/UI text) - the copies the engine really uses
    inj = import_module('30_inject_hangul_swf')
    new_swfs = inj.build_font_swfs()
    e = by['menu' + chr(92) + 'commonAhead.bnd']
    cont = load(e)
    _, inner = parse_binder(cont)
    swf_repl = {x['name']: new_swfs[x['name'].split(chr(92))[-1]]
                for x in inner if x['name'].split(chr(92))[-1] in new_swfs}
    assert len(swf_repl) == len(new_swfs), swf_repl.keys()
    nc = rebuild_bnd(cont, swf_repl)
    b = dcx_compress_edge(nc) if e['flags'] & 1 else nc
    assert (dcx_decompress(b) if e['flags'] & 1 else b) == nc
    repl['menu' + chr(92) + 'commonAhead.bnd'] = b
    unc['menu' + chr(92) + 'commonAhead.bnd'] = len(nc)
    print('  commonAhead.bnd: unc %d->%d, dcx %d->%d' % (e['size2'], len(nc), e['size'], len(b)))

    # 2b) In-game dialogue speaker names.  The same FeDataSetting container is
    # also preloaded from LAUNCHDATA.BND (patched at the end of this build), but
    # keep the GAMEDATA copy synchronized for every load path.
    speaker = import_module('38_patch_launchdata_names')
    fe_name = 'fe' + chr(92) + 'FeDataSetting.bnd'
    e = by[fe_name]
    cont = load(e)
    nc, speaker_stats = speaker.patch_fe_blob(cont)
    b = dcx_compress_edge(nc) if e['flags'] & 1 else nc
    assert (dcx_decompress(b) if e['flags'] & 1 else b) == nc
    repl[fe_name] = b
    unc[fe_name] = len(nc)
    print('  %s: %s' % (fe_name, speaker_stats))

    # 2c) Series introduction crawl text (the right-hand text in each prologue).
    for prologue_name, mapping in PROLOGUES.items():
        e = by[prologue_name]
        cont = load(e)
        _, inner = parse_binder(cont)
        t = next(x for x in inner if x['name'].endswith('prologue.fmg'))
        raw = cont[t['off']:t['off'] + t['size']]
        items = parse_fmg(raw)
        new = build_fmg([(mid, mapping.get(mid, txt)) for mid, txt in items])
        nc = rebuild_bnd(cont, {t['name']: new})
        b = dcx_compress_edge(nc) if e['flags'] & 1 else nc
        assert (dcx_decompress(b) if e['flags'] & 1 else b) == nc
        repl[prologue_name] = b
        unc[prologue_name] = len(nc)
        changed = sum(mid in mapping and mapping[mid] != txt for mid, txt in items)
        print('  %s > prologue.fmg: %d lines' % (prologue_name, changed))

    # 3) text containers
    for cname, suffix, kind, mapping in TEXT_JOBS:
        e = by[cname]
        cont = load(e)
        _, inner = parse_binder(cont)
        t = next(x for x in inner if x['name'].endswith(suffix))
        raw = cont[t['off']:t['off'] + t['size']]
        if kind == 'fmg':
            items = parse_fmg(raw)
            new = build_fmg([(m, align_colons(mapping[m]) if m in mapping else tx)
                             for m, tx in items])
        else:
            items = parse_hmg(raw)
            new = build_hmg(raw, [(m, mapping.get(m, tx)) for m, tx in items])
        changed = sum(1 for m, tx in items if m in mapping and mapping[m] != tx)
        extra = {}
        if cname.endswith('common.bnd'):
            for sfx, short in (('MenuOpeName.fmg', True),
                               ('MenuOpeListName.fmg', False),
                               ('MenuOpeFullName.fmg', False)):
                y = next((i for i in inner if i['name'].endswith(sfx) and i['size']), None)
                if y is None:
                    continue
                raw_y = cont[y['off']:y['off'] + y['size']]
                tbl = name_table(short)
                its = parse_fmg(raw_y)
                extra[y['name']] = build_fmg([(m, tbl.get(m, tx)) for m, tx in its])
                n = sum(1 for m, tx in its if m in tbl and tbl[m] != tx)
                print('  %s > %s: %d names' % (cname, sfx, n))
        new_cont = rebuild_bnd(cont, dict({t['name']: new}, **extra))
        if cname.endswith('common.bnd'):
            b2 = import_module('33_apply_batch2')
            new_cont = b2.patch_mission_names(new_cont, OBJECTIVE_LINES)
        b = dcx_compress_edge(new_cont) if e['flags'] & 1 else new_cont
        assert (dcx_decompress(b) if e['flags'] & 1 else b) == new_cont
        repl[cname] = b
        unc[cname] = len(new_cont)
        print(f'  {cname} > {suffix}: {changed} strings, unc {e["size2"]}->{len(new_cont)}, '
              f'dcx {e["size"]}->{len(b)}')
    src.close()

    repl['__unc__'] = unc
    rb.rewrite(repl)

    # verify from the files the game will read
    print('--- verification ---')
    bhd2 = open(rb.BHD_P, 'rb').read()
    _, e2 = parse_binder(bhd2)
    b2 = {e['name']: e for e in e2}
    with open(rb.BDT_P, 'rb') as f:
        def read(name):
            e = b2[name]
            f.seek(e['off'])
            d = f.read(e['size'])
            return dcx_decompress(d) if e['flags'] & 1 else d

        fbin = read('font\\InGameFont.bnd')
        _, fi = parse_binder(fbin)
        ccm = next(fbin[x['off']:x['off'] + x['size']] for x in fi if 'ingame_big.ccm' in x['name'])
        nr, ng = struct.unpack('>HH', ccm[0x10:0x14])
        print(f'  HUD font ccm: ranges={nr} glyphs={ng} (original 2473/3869)')
        ca = read('menu' + chr(92) + 'commonAhead.bnd')
        _, ci = parse_binder(ca)
        from swf_font import Font3
        gg = import_module('26_gfx')
        ff = import_module('29_fontswf')
        for x in ci:
            base = x['name'].split(chr(92))[-1]
            if base in ('font001.swf', 'font002.swf'):
                pl, _ = ff.swf_inflate(ca[x['off']:x['off'] + x['size']])
                fo = Font3(next(pl[p:p + l] for c, p, l in gg.walk(pl) if c == 75))
                han = sum(1 for c in fo.codes if 0xAC00 <= c <= 0xD7A3)
                print(f'  {base}: {fo.num} glyphs, Hangul={han}, '
                      f'sorted={fo.codes == sorted(fo.codes)}')
        for cname, suffix, kind, mapping in TEXT_JOBS:
            cont = read(cname)
            _, inner = parse_binder(cont)
            t = next(x for x in inner if x['name'].endswith(suffix))
            raw = cont[t['off']:t['off'] + t['size']]
            d = dict(parse_fmg(raw) if kind == 'fmg' else parse_hmg(raw))
            k = sorted(mapping)[0]
            print(f'  {suffix}: [{k}] = {d[k]!r}')
    print('--- MISSION archive ---')
    b2 = import_module('33_apply_batch2')
    # one pass over every archive: hand-translated id tables where they exist,
    # the global Japanese->Korean line map everywhere else
    id_edits = {
        'M01_010': {'FeMesMis.fmg': M01_010_MES},
        'M30_150': {'FeMesMis.fmg': TUTORIAL},
        'M30_160': {'FeMesMis.fmg': TUTORIAL},
    }
    b2.patch_all_missions(global_line_map(), id_edits)
    b2.verify_mission_archive('M01_010', 'FeMesMis.fmg', [11, 100, 3002])
    b2.verify_mission_archive('M30_150', 'FeMesMis.fmg', [100])
    b2.verify_mission_archive('M02_010', 'FeMesMis.fmg', [41])
    print('--- LAUNCHDATA speaker names ---')
    import_module('38_patch_launchdata_names').main()
    print('DONE')


if __name__ == '__main__':
    main()
