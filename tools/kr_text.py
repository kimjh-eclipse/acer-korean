#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Korean text for the first localization slice (translated directly, no MT).

Placeholder tokens the engine substitutes at runtime (%セーブデータ量%, %ゲームデータ量%,
%必要量%, %残量%) and <img src='...'> markup MUST stay byte-identical to the original.
"""

# menu\common.bnd > MenuTitleName.fmg  (the global copy the game actually reads)
TITLE_NAME = {
    2:  '기동전사 Z 건담',
    3:  '기동전사 건담 역습의 샤아',
    5:  '기동전사 크로스본 건담',
    10: '기동전사 건담 SEED DESTINY',
    15: '마크로스 제로',
    19: '마크로스 F',
    21: '코드기아스 반역의 를르슈 R2',
    25: '풀메탈 패닉!',
    26: '오버맨 킹게이너',
    27: '초시공세기 오거스',
    32: '창성의 아쿠에리온',
    90: "Another Century's Episode R 오리지널",
    91: '슈퍼로봇대전 OG',
    92: '아머드 코어',
    502: 'Z 건담',
    505: '크로스본 건담',
    510: '건담 SEED DESTINY',
    515: '마크로스 제로',
    519: '마크로스 F',
    521: '코드기아스 R2',
    525: '풀메탈 패닉!',
    526: '킹게이너',
    527: '오거스',
    532: '아쿠에리온',
    591: '슈퍼로봇대전 OG',
}

# menu\select\se011.bnd > selectMessage.hmg  (title-select screen)
SE011_MSG = {
    1:   '작품 선택',
    201: '게임 튜토리얼을 플레이합니다.',
    202: '플레이할 작품을 선택하세요.',
    901: ('게임을 플레이하기 전에 튜토리얼을\n진행할 수 있습니다.\n\n'
          '튜토리얼을 시작하시겠습니까?\n\n'
          '게임 중에도 튜토리얼은\n【SELECT MISSION】 메뉴에서\n언제든지 플레이할 수 있습니다.'),
}

# menu\select\se001.bnd > selectMessage.hmg  (start menu, difficulty, system dialogs)
SE001_MSG = {
    201: '게임을 처음부터 플레이합니다.',
    202: '게임을 세이브한 지점부터 플레이합니다.',
    203: '게임 데이터를 HDD에 설치합니다.',
    204: '초보자에게 적합한 난이도입니다.',
    205: '가장 알맞은 난이도입니다. 시리즈 경험자에게 권합니다.',
    206: '상급자에게 적합한 난이도입니다.',
    207: '최상급자에게 적합한 난이도입니다.',
    901: ('HDD 여유 공간이 부족합니다.\n\n이 게임을 플레이하려면 HDD에\n'
          ' %必要量%KB 이상이 필요합니다.\n\n게임을 종료하고 필요한 여유 공간을\n확보해 주십시오.'),
    902: ("Another Century's Episode R을\n새로 시작하기 위해 세이브 데이터를 만듭니다.\n\n"
          '이 게임을 세이브하려면\n%セーブデータ量% KB 가 필요합니다.\n\n계속하시겠습니까?'),
    903: ("Another Century's Episode R은\n오토 세이브 기능을 지원합니다.\n\n"
          '오토 세이브 기능을 켜시겠습니까?\n\n게임 중 오토 세이브 설정은\n'
          '【INTERMISSION】 메뉴의 【OPTIONs】에서도\n바꿀 수 있습니다.'),
    904: ('이 게임의 세이브 데이터를 만들려면\nHDD에 %セーブデータ量% KB 이상의 여유 공간이 필요합니다.\n\n'
          '세이브 데이터를 만들지 않고 게임을 플레이하시겠습니까?'),
    905: ('이 세이브 데이터는 버전이 새로워\n이 제품 버전에서는 쓸 수 없습니다.\n\n'
          '같은 버전의 세이브 데이터를 골라 주십시오.'),
    906: ('이 세이브 데이터는 이전 버전입니다.\n\n이 세이브 데이터를 다음에 세이브하면\n'
          '버전이 새로 갱신됩니다.\n\n버전이 갱신된 세이브 데이터는\n'
          '이전 버전에서 로드할 수 없으니\n세이브할 때 주의해 주십시오.'),
    911: ('이 게임의 게임 데이터를 설치하려면\n%ゲームデータ量% MB 가 필요합니다.\n\n'
          '게임 데이터를 설치하시겠습니까?'),
    912: ("Another Century's Episode R 의\n게임 데이터가 이미 설치되어 있습니다.\n\n"
          '다시 HDD에 게임 데이터를\n설치하시겠습니까?'),
    913: ('HDD 여유 공간이 부족합니다.\n\n게임 데이터를 설치하려면 HDD에\n'
          '%残量% MB 이상이 더 필요합니다.\n\n게임을 종료하고 필요한 여유 공간을\n확보해 주십시오.'),
    914: ('설치된 게임 데이터가 손상되었습니다.\n\n이 게임을 플레이하려면 게임을 종료하고\n'
          '설치된 게임 데이터를 지워 주십시오.'),
    915: ('다운로드 콘텐츠 데이터가 손상되었습니다.\n\n이 게임을 플레이하려면 게임을 종료하고\n'
          '다운로드 콘텐츠 데이터를 지워 주십시오.'),
    916: '게임 로드에 실패했습니다.\n다시 세이브 데이터를 골라 주십시오.',
}

ALL = [TITLE_NAME, SE011_MSG, SE001_MSG]


def needed_syllables():
    """Every Hangul syllable used above - the glyphs we must bake into the atlas."""
    s = set()
    for d in ALL:
        for v in d.values():
            s |= {c for c in v if 0xAC00 <= ord(c) <= 0xD7A3}
    return sorted(s)


if __name__ == '__main__':
    syl = needed_syllables()
    print(f'distinct Hangul syllables needed: {len(syl)}')
    print(''.join(syl))


import unicodedata as _ud


def _disp_w(s):
    return sum(2 if _ud.east_asian_width(c) in 'WF' else 1 for c in s)


def align_colons(text):
    """Pad the part before '：' so every colon in a multi-line string lines up.

    The Japanese originals use full-width spaces to align these columns; Korean
    labels have different widths, so the padding has to be recomputed or the
    columns come out ragged (30 tutorial strings were affected).
    """
    lines = text.split('\n')
    idx = [i for i, ln in enumerate(lines) if '：' in ln]
    if len(idx) < 2:
        return text
    heads = [lines[i].split('：', 1)[0] for i in idx]
    target = max(_disp_w(h) for h in heads)
    for i, h in zip(idx, heads):
        gap = target - _disp_w(h)
        if gap <= 0:
            continue
        pad = '\u3000' * (gap // 2) + (' ' if gap % 2 else '')
        rest = lines[i].split('：', 1)[1]
        lines[i] = h + pad + '：' + rest
    return '\n'.join(lines)
