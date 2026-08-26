#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Temporary diagnostic: put a discriminating string on the title screen.

The CONTINUE description reads '게임을 세이브한 지점부터...' in game but looks like
'셰이브'/'지졈'. Offline rendering of the very glyphs stored in font001.swf is
correct, so either the engine picks a neighbouring glyph (mapping) or it distorts
the raster (hinting / cache). Printing the confusable pairs side by side settles it:

  * 세 and 셰 look identical on screen        -> wrong glyph is being selected
  * 세 renders as 셰 and 셰 as something else -> systematic index shift
  * both render correctly here               -> the artifact is context dependent
"""
from importlib import import_module

TEST = '세세 셰셰 점점 졈졈 게게 계계'

rb = import_module('23_rebuild_bdt')
b24 = import_module('24_build_all')
import kr_text

kr_text.SE001_MSG[202] = TEST
print(f'diagnostic string installed into se001 selectMessage.hmg [202]: {TEST}')
b24.main()
