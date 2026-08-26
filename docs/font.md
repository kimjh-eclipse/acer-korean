# Scaleform 폰트 한글화

메뉴/전투 화면은 서로 다른 두 종류의 폰트 엔진을 쓰기 때문에, 한글을 넣는 방법도 둘로 나뉩니다.

## 1. 메뉴/UI — Scaleform 벡터 폰트 (SWF)

```text
GAMEDATA
  └─ menu\commonAhead.bnd
       ├─ font001.swf  → gfxfontlib.swf :: $NormalFont
       └─ font002.swf  → gfxfontlib.swf :: $ListFont
```

| 파일 | 원본 폰트 | 한글 소스 |
|---|---|---|
| `font001.swf` | DFP Heisei Gothic W5 | `malgun.ttf` (맑은 고딕) |
| `font002.swf` | DFP Souge W5 | `malgunbd.ttf` (맑은 고딕 Bold) |

두 파일 모두 SWF의 `DefineFont3` + `DefineFontAlignZones` 태그를 사용하는 벡터 폰트이며,
KS X 1001 완성형 한글 2,350자를 새 글리프로 삽입합니다. 메뉴 선택 화면과 스토리 GFX는
`ImportAssets2`로 `gfxfontlib.swf`의 `$NormalFont`/`$ListFont`를 가져다 씁니다.

### 파이프라인

| 파일 | 역할 |
|---|---|
| `29_fontswf.py` | 원본 폰트 SWF 추출·조사 |
| `ttf_to_swf.py` | TrueType 윤곽선을 SWF 좌표/contour로 변환 |
| `swf_shape.py` | SWF `SHAPE` 레코드 인코드·디코드 |
| `swf_font.py` | `DefineFont3`/`DefineFontAlignZones` 파싱·재빌드 |
| `30_inject_hangul_swf.py` | 원본 SWF에 한글 글리프 삽입 |
| `34_glyph_preview.py` | 패치된 SWF 글리프의 오프라인 미리보기 |
| `38_analyze_gfx_text.py` | 화면별 `DefineEditText` 및 외부 폰트 매핑 조사 |
| `39_analyze_align_zones.py` | 원본/패치 SWF 정렬 존(CSM) 비교 |

### 핵심 버그: 열린 contour

이 프로젝트는 정적 분석·파이프라인 구축을 Claude가, 실기 렌더러 비교 등 동적 분석을
Codex가 맡아 진행했습니다. 아래 버그의 근본 원인은 Codex가 실제 SWF 렌더러 동작을
추적해 규명했습니다.

초기 빌드에서 메뉴 글꼴 일부가 파손되어 보였습니다 (`게임`의 `임`에서 ㅁ 오른쪽 획 소실,
`세이브`의 `브`에서 ㅂ 왼쪽 획 소실 등). CSM 힌팅 문제로 의심했으나, 실제 원인은
`ttf_to_swf.py`의 contour 처리기가 TrueType `closePath()` 호출 시 시작점으로 돌아가는
edge를 만들지 않아 **열린 polygon**을 그대로 저장하고 있었기 때문입니다.

PIL의 `ImageDraw.polygon`은 열린 polygon을 자동으로 닫아 그리기 때문에 오프라인
미리보기(`34_glyph_preview.py`)에서는 정상처럼 보였지만, Scaleform의 SWF SHAPE
렌더러는 누락된 edge를 그대로 렌더링해 획이 사라지거나 불필요한 삐침이 생겼습니다.

```python
# ttf_to_swf.py ContourPen._closePath()
if (ex, ey) != (sx, sy):
    self._cur.append(('l', sx, sy))
```

수정 후 KS X 1001 한글 2,350자 전체에서 열린 contour 0개를 확인했고, GAMEDATA에서
다시 추출한 SWF에서도 동일하게 재검증했습니다. 오프라인 렌더링만으로 글리프를
검증하면 이런 종류의 버그를 놓칠 수 있다는 것이 이번 작업에서 확인한 함정입니다.

### CSM(정렬 존) 처리

원본 폰트는 대부분(`font001` 7,565/7,648자, `font002` 7,484/7,517자)이 `mask=3`
정렬 존을 갖고 있지만, 위 글리프 파손은 CSM이 아니라 contour 문제였습니다.
현재 빌드는 기존 동작을 유지하기 위해 한글 글리프의 정렬 존을 `mask=0`으로 둡니다.

## 2. 전투 HUD — CCM + TPF 비트맵 폰트

```text
GAMEDATA
  └─ font\InGameFont.bnd
       ├─ ingame_big    (CCM + TPF, 28×28 셀)
       └─ ingame_small  (CCM + TPF, 24×20 셀)
```

HUD 폰트는 벡터가 아니라 비트맵(TPF 텍스처 페이지 + CCM 문자 코드 맵) 방식입니다.
한글 2,350자를 수용하기 위해 TPF 페이지를 추가했고, `ingame_big`은 24px, `ingame_small`은
15px 렌더 크기로 삽입했습니다(수직 보정 -1). 텍스처 페이지는 DXT5로 압축되고,
페이지 자체는 다시 DCP-EDGE로 압축됩니다.

| 파일 | 역할 |
|---|---|
| `35_hud_font.py` | CCM/TPF 한글 삽입 및 페이지 추가 |
| `dxt5.py` | DXT5 디코드·인코드 |
| `dcp_edge.py` | TPF 내부 DCP-EDGE 압축·해제 |
| `23_rebuild_bdt.py` | HUD 폰트 페이로드 생성 및 GAMEDATA 재작성 지원 |

## 회귀 검사

폰트 변환 코드를 수정할 때마다 다음을 확인합니다.

```text
font001.swf embedded_hangul=2350 open_contours=0
font002.swf embedded_hangul=2350 open_contours=0
HUD font ccm: ranges=4086 glyphs=6219
```

- 오프라인 렌더링(PIL)만으로 판정하지 않고, `34_glyph_preview.contours()`로 각
  SHAPE의 첫 점과 마지막 edge의 끝점이 일치하는지 코드로 검사합니다.
- `font_out`의 산출물뿐 아니라 완성된 GAMEDATA에서 **다시 추출한** SWF도 동일하게
  검사합니다 — 재조립 과정에서 손상될 수 있기 때문입니다.
