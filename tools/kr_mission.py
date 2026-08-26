#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Global string-match table applied to every MISSION archive.

Mission text is highly repetitive: 8,345 string occurrences across 123 .fmg files
collapse to 6,087 distinct strings, and a small set of boilerplate lines accounts
for hundreds of occurrences. Matching on the Japanese source therefore translates
the same line everywhere at once, and it also lets the tutorial translation
(already 15,000 chars) cover the copies that other missions carry.
"""
from importlib import import_module

# Lines that recur across many missions. Counts are occurrences measured over all
# MISSION archives.
COMMON_LINES = {
    '自機の死亡': '자기 기체 파괴',                       # 11x
    'アンノウン': '언노운',                               # 60x
    'テスト': '테스트',                                   # 18x (dev placeholder)
    '了解！': '알았다!',                                  # 41x
    '了解。': '알았다.',                                  # 12x
    '了解！！': '알았다!!',                               # 3x
    '了解だ。雑魚の相手は任せるぜ。': '알았다. 잡졸은 맡기지.',
    'おぉぉぉぉぉぉっ！': '오오오오오오옷!',               # 12x
    '制限時間終了です。': '제한 시간 종료입니다.',         # 6x
    'な、何だ！？': '뭐, 뭐야!?',                          # 8x
    '遊びは終わりだ。': '장난은 끝이다.',                  # 6x
    'やっと出てきたな。': '드디어 나왔군.',                # 6x
    'えっ！？': '엇!?',
    'え！？': '엣!?',
    'くっ……！': '큭……!',
    'そうだ。': '그렇다.',
    'ほう……。': '호오…….',
    'ほう？': '호오?',
    'わかりました。': '알겠습니다.',
    'は、はい！': '네, 네!',
    'はい……！': '네……!',
    'すまない！': '미안하다!',
    'そんな……！': '그럴 수가……!',
    'あります……！': '있습니다……!',
    '何だと……？': '뭐라고……?',
    '何なの？': '뭐야?',
    '図星か。': '정곡이군.',
    '我は命ずる。': '나는 명한다.',
    '我が前に頭を垂れよ。': '내 앞에 머리를 숙여라.',
    '奴を止めることが出来たの！？': '저놈을 멈춘 거야!?',
    'ＡＣＥコアの攻撃が止んだ……！': 'ACE 코어의 공격이 멈췄다……!',
    '施設': '시설',
    'グローマ': '그로마',
    'ナイキック': '나이키크',
    'バジュラ準女王': '바주라 준여왕',
    'コマンダーズクルーザー': '커맨더스 크루저',
    'アガメムノン級宇宙戦艦': '아가멤논급 우주전함',
    'オータムプラントメカ(代役)': '오텀 플랜트 메카(대역)',
}


def _tutorial_pairs():
    """Japanese -> Korean pairs derived from the tutorial translation.

    Several missions embed copies of the tutorial control lines, so reusing the
    id-keyed tutorial table as a string map translates those for free.
    """
    from acer_lib import parse_binder, parse_fmg, dcx_decompress
    import os
    tut = import_module('kr_tutorial').TUTORIAL
    game = r"C:/Emul/PS3/Roms/ACER_KR_dev/PS3_GAME/USRDIR"
    mdir = os.path.join(game, 'MISSION')
    hdr = os.path.join(mdir, 'M30_150.BHD.orig')
    src = os.path.join(mdir, 'M30_150.BDT.orig')
    if not (os.path.exists(hdr) and os.path.exists(src)):
        return {}
    _, ents = parse_binder(open(hdr, 'rb').read())
    with open(src, 'rb') as f:
        e = next(x for x in ents if x['name'].endswith('FeMesMis.fmg'))
        f.seek(e['off'])
        d = f.read(e['size'])
    plain = dcx_decompress(d) if e['flags'] & 1 else d
    out = {}
    for mid, jp in parse_fmg(plain):
        if jp and mid in tut and tut[mid] != jp:
            out[jp] = tut[mid]
    return out


def tr_line(line_map, ln):
    """Translate one line, tolerating a trailing CR.

    Most MISSION strings separate lines with a bare LF, but some files (e.g.
    M03_035) use CRLF, which leaves a trailing CR on every line but the last
    after splitting on LF. Matching would silently miss those, so strip the CR
    for the lookup and put it back on the result.
    """
    if ln.endswith(chr(13)):
        body = ln[:-1]
        return line_map[body] + chr(13) if body in line_map else ln
    return line_map.get(ln, ln)


def global_line_map():
    """tutorial pairs + COMMON_LINES + per-mission tables + OBJECTIVE_LINES."""
    b2 = import_module('kr_batch2')
    m = dict(_tutorial_pairs())
    m.update(COMMON_LINES)
    m.update(import_module('kr_mis_lines').lines())
    m.update(b2.OBJECTIVE_LINES)      # objectives win over anything else
    return m


if __name__ == '__main__':
    m = global_line_map()
    print(f'global line map: {len(m)} entries '
          f'({len(COMMON_LINES)} common + {len(_tutorial_pairs())} from the tutorial '
          f'+ objectives)')
