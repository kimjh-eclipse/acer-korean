#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Patch the in-game dialogue speaker-name tables in LAUNCHDATA.BND.

The engine preloads fe/FeDataSetting.bnd from LAUNCHDATA.BND.  Patching only
the similarly named GAMEDATA entry does not affect these runtime labels.
"""
import os
import shutil

from acer_lib import parse_binder, parse_fmg, build_fmg
from importlib import import_module
from kr_pilots import fe_name_table

rebuild_bnd = import_module('09_bnd_rebuild').rebuild_bnd

GAME = r'C:/Emul/PS3/Roms/ACER_KR_dev/PS3_GAME/USRDIR'
LIVE = os.path.join(GAME, 'LAUNCHDATA.BND')
ORIG = LIVE + '.orig'
FE_CONTAINER = 'fe' + chr(92) + 'FeDataSetting.bnd'

FE_TEXT = {
    12371: '게임을 종료하고 타이틀로 돌아갑니다.\n지금까지의 게임 내용은 사라집니다.\n\n게임을 종료하시겠습니까?',
    12376: '튜토리얼을 종료합니다.\n\n종료하시겠습니까?',
    12378: '게임 데이터 설치가 완료되었습니다.\n게임을 종료하고 타이틀로 돌아갑니다.\n\n게임을 종료하시겠습니까?',
    101009: '튜토리얼을 종료합니다.',
}


def patch_fe_blob(fe_blob):
    """Patch a standalone FeDataSetting.bnd and return (blob, stats)."""
    _, inner = parse_binder(fe_blob)

    replacements = {}
    stats = {}
    for suffix, short in (('FeOpeName.fmg', True),
                          ('FeOpeNameEnglish.fmg', False)):
        ent = next(e for e in inner if e['name'].endswith(suffix))
        raw = fe_blob[ent['off']:ent['off'] + ent['size']]
        items = parse_fmg(raw)
        names = fe_name_table(short)
        missing = [mid for mid, txt in items
                   if txt and any('\u3040' <= c <= '\u9fff' or '\uff66' <= c <= '\uff9d'
                                  for c in txt) and mid not in names]
        if missing:
            raise ValueError(f'{suffix}: untranslated ids without mapping: {missing}')
        patched = [(mid, names.get(mid, txt)) for mid, txt in items]
        replacements[ent['name']] = build_fmg(patched)
        stats[suffix] = sum(a != b for (_mid, a), (_mid2, b) in zip(items, patched))

    ent = next(e for e in inner if e['name'].endswith('FeInGameText.fmg'))
    raw = fe_blob[ent['off']:ent['off'] + ent['size']]
    items = parse_fmg(raw)
    patched = [(mid, FE_TEXT.get(mid, txt)) for mid, txt in items]
    replacements[ent['name']] = build_fmg(patched)
    stats['FeInGameText.fmg'] = sum(
        a != b for (_mid, a), (_mid2, b) in zip(items, patched))

    return rebuild_bnd(fe_blob, replacements), stats


def patch_blob(launch):
    _, outer = parse_binder(launch)
    fe = next(e for e in outer if e['name'] == FE_CONTAINER)
    fe_blob = launch[fe['off']:fe['off'] + fe['size']]
    new_fe, stats = patch_fe_blob(fe_blob)
    return rebuild_bnd(launch, {fe['name']: new_fe}), stats


def verify(path):
    launch = open(path, 'rb').read()
    _, outer = parse_binder(launch)
    fe = next(e for e in outer if e['name'] == FE_CONTAINER)
    fe_blob = launch[fe['off']:fe['off'] + fe['size']]
    _, inner = parse_binder(fe_blob)
    result = {}
    for suffix in ('FeOpeName.fmg', 'FeOpeNameEnglish.fmg', 'FeInGameText.fmg'):
        ent = next(e for e in inner if e['name'].endswith(suffix))
        raw = fe_blob[ent['off']:ent['off'] + ent['size']]
        result[suffix] = dict(parse_fmg(raw))
    assert result['FeOpeName.fmg'][2002] == '쿼트로'
    assert result['FeOpeNameEnglish.fmg'][2002] == '쿼트로 바지나'
    assert result['FeInGameText.fmg'][12376] == FE_TEXT[12376]
    return result


def main():
    if not os.path.exists(ORIG):
        shutil.copy2(LIVE, ORIG)
        print(f'  backup created: {ORIG}')
    source = open(ORIG, 'rb').read()
    rebuilt, stats = patch_blob(source)
    tmp = LIVE + '.tmp'
    with open(tmp, 'wb') as f:
        f.write(rebuilt)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, LIVE)
    result = verify(LIVE)
    for suffix, count in stats.items():
        print(f'  LAUNCHDATA > {suffix}: {count} translated entries')
    print(f"  speaker ID 2002: {result['FeOpeName.fmg'][2002]!r} / "
          f"{result['FeOpeNameEnglish.fmg'][2002]!r}")


if __name__ == '__main__':
    main()
