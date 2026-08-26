# ACE:R (PS3) 한글 폰트 작업 핸드오프

**대상 게임**: Another Century's Episode R  
**실제 타이틀 ID**: BLJS10081  
**작성일**: 2026-08-24  
**현재 상태**: 메뉴/Scaleform 및 전투 HUD에 KS X 1001 한글 2,350자 삽입 완료. 메뉴 글리프 파손 문제 수정 및 인게임 확인 완료.

---

## 1. 작업 경로

| 항목 | 경로 |
|---|---|
| 작업 폴더 | `C:\Emul\Switch\패치유틸.xdeltaUI\work_acer` |
| 개발용 게임 | `C:\Emul\PS3\Roms\ACER_KR_dev\PS3_GAME` |
| GAMEDATA | `C:\Emul\PS3\Roms\ACER_KR_dev\PS3_GAME\USRDIR` |
| RPCS3 | `C:\Emul\PS3\rpcs3-v0.0.27-14986-db7f84f9_win64` |
| 원본 백업 | `GAMEDATA.BDT.orig`, `GAMEDATA.BHD.orig` |

`.orig` 파일은 모든 빌드의 소스이므로 삭제하거나 수정하지 않는다.

---

## 2. 폰트 경로는 두 종류다

### 2.1 메뉴/UI: Scaleform 벡터 폰트

```text
GAMEDATA
  └─ menu\commonAhead.bnd
       ├─ font001.swf  → gfxfontlib.swf :: $NormalFont
       └─ font002.swf  → gfxfontlib.swf :: $ListFont
```

- `font001.swf`: 원본 `DFP Heisei Gothic W5`, 한글 소스 `C:\Windows\Fonts\malgun.ttf`
- `font002.swf`: 원본 `DFP Souge W5`, 한글 소스 `C:\Windows\Fonts\malgunbd.ttf`
- 두 파일 모두 SWF `DefineFont3`과 `DefineFontAlignZones`를 사용한다.
- 한글은 KS X 1001 완성형 2,350자를 삽입한다.
- 메뉴 선택 화면과 스토리 GFX는 `ImportAssets2`로 `$NormalFont` 또는 `$ListFont`를 가져온다.
- 조사한 `DefineEditText` 169개 대부분은 `UseOutlines=1`이다.

관련 코드:

| 파일 | 역할 |
|---|---|
| `30_inject_hangul_swf.py` | 원본 SWF에 한글 글리프 삽입 |
| `ttf_to_swf.py` | TrueType 윤곽을 SWF 좌표/contour로 변환 |
| `swf_shape.py` | SWF SHAPE 레코드 인코드·디코드 |
| `swf_font.py` | DefineFont3/DefineFontAlignZones 파싱·재빌드 |
| `29_fontswf.py` | 원본 폰트 SWF 추출·조사 |
| `34_glyph_preview.py` | 패치된 SWF 글리프의 오프라인 미리보기 |
| `38_analyze_gfx_text.py` | 화면별 DefineEditText 및 외부 폰트 매핑 조사 |
| `39_analyze_align_zones.py` | 원본/패치 SWF 정렬 존 비교 |

### 2.2 전투 HUD: CCM + TPF 비트맵 폰트

```text
GAMEDATA
  └─ font\InGameFont.bnd
       ├─ ingame_big  (CCM + TPF)
       └─ ingame_small (CCM + TPF)
```

- `ingame_big`: 28×28 셀, 한글 렌더 크기 24px, 수직 보정 -1
- `ingame_small`: 24×20 셀, 한글 렌더 크기 15px, 수직 보정 -1
- TPF 페이지를 추가해 2,350자를 수용한다.
- DXT5 및 DCP-EDGE 재압축 경로가 구현돼 있다.

관련 코드:

| 파일 | 역할 |
|---|---|
| `35_hud_font.py` | CCM/TPF 한글 삽입 및 페이지 추가 |
| `dxt5.py` | DXT5 디코드·인코드 |
| `dcp_edge.py` | TPF 내부 DCP-EDGE 압축·해제 |
| `23_rebuild_bdt.py` | HUD 폰트 페이로드 생성 및 GAMEDATA 재작성 지원 |

---

## 3. 해결된 핵심 버그: 열린 SWF contour

### 증상

메뉴 글꼴이 일부 화면에서 다음과 같이 파손됐다.

- `게임`의 `임`: ㅁ 오른쪽 획이 거의 보이지 않음
- `세이브`의 `브`: ㅂ 왼쪽 획이 사라짐
- `지점`의 `지`: ㅈ/ㅣ 부근에 불필요한 삐침이 생김
- `합니다`의 `합`: ㅎ 모양이 변형됨

처음에는 CSM 힌팅 또는 글리프 선택 오류를 의심했으나 아니었다.

### 확정 원인

`ttf_to_swf.py`의 기존 `ContourPen._closePath()`는 TrueType의 `closePath()` 호출 시 현재 contour를
그대로 저장했으며, 마지막 점에서 시작점으로 돌아가는 edge를 만들지 않았다.

PIL의 `ImageDraw.polygon`은 열린 polygon을 자동으로 닫기 때문에 `34_glyph_preview.py`에서는 정상처럼
보였다. Scaleform의 SWF SHAPE 렌더러는 누락된 edge를 동일하게 처리하지 않아 획 소실과 삐침이 발생했다.

수정 전 실측:

| 글자 | 전체 contour | 열린 contour |
|---|---:|---:|
| 임 | 5 | 3 |
| 브 | 3 | 3 |
| 지 | 2 | 2 |
| 합 | 6 | 4 |

원본 일본어 글리프의 contour는 시작점과 끝점이 전부 일치했다.

### 수정

`ttf_to_swf.py`의 `ContourPen._closePath()`에서 마지막 endpoint와 contour 시작점을 비교한다.
서로 다르면 다음 line edge를 추가한 뒤 contour를 저장한다.

```python
if (ex, ey) != (sx, sy):
    self._cur.append(('l', sx, sy))
```

이 수정은 특정 글자 예외처리가 아니라 모든 새 한글 글리프에 적용된다.

### 검증 결과

- 생성된 `font001.swf`: 한글 2,350자, 열린 contour 0개
- 생성된 `font002.swf`: 한글 2,350자, 열린 contour 0개
- GAMEDATA에서 다시 추출한 `font001.swf`: 열린 contour 0개
- GAMEDATA에서 다시 추출한 `font002.swf`: 열린 contour 0개
- RPCS3 인게임에서 `임`, `브`, `지`, `합`이 정상 출력되는 것을 확인함

---

## 4. CSM 정렬 존 상태

원본 정렬 존 분포:

- font001: 7,565/7,648자가 `mask=3`
- font002: 7,484/7,517자가 `mask=3`

그러나 위의 글리프 파손 문제는 CSM이 아니라 열린 contour가 원인이었다. 현재 한글은 기존 동작을
유지하기 위해 `mask=0`이 기본이다.

```text
기본 빌드                 → 한글 mask=0
ACER_ZONE=dominant 빌드  → 각 원본 폰트의 최빈 mask=3 레코드 상속
```

`ACER_ZONE=dominant`는 별도 A/B 실험용이다. contour 수정과 CSM 실험을 한 빌드에 섞지 않는다.

---

## 5. 빌드 방법

전체 빌드는 반드시 다음 하나로 통일한다.

```powershell
Set-Location -LiteralPath 'C:\Emul\Switch\패치유틸.xdeltaUI\work_acer'
Remove-Item Env:ACER_ZONE -ErrorAction SilentlyContinue
$env:PYTHONIOENCODING = 'utf-8'
python .\24_build_all.py
```

주의:

1. 빌드는 `.orig`에서 읽어 약 4.3GB `GAMEDATA.BDT`를 제자리 교체한다.
2. 쓰기 단계에서 중단하면 대상 BDT가 잘릴 수 있다. 완료될 때까지 종료하지 않는다.
3. 빌드 전에 RPCS3가 종료됐는지 확인한다.
4. `24_build_all.py`의 마지막 verification이 모두 통과해야 한다.

정상 빌드 시 핵심 출력:

```text
font001.swf: 9998 glyphs, Hangul=2350, sorted=True
font002.swf: 9867 glyphs, Hangul=2350, sorted=True
HUD font ccm: ranges=4086 glyphs=6219
DONE
```

---

## 6. contour 회귀 검사

폰트 변환 코드를 수정한 경우 다음 조건을 반드시 확인한다.

```text
font001.swf embedded_hangul=2350 open_contours=0
font002.swf embedded_hangul=2350 open_contours=0
```

검사 논리:

1. `34_glyph_preview.contours()`로 각 SHAPE를 contour 목록으로 변환한다.
2. 각 contour의 첫 점과 마지막 edge의 endpoint를 비교한다.
3. KS X 1001 한글 전체에서 불일치가 0개여야 한다.
4. `font_out` 결과뿐 아니라 완성된 GAMEDATA에서 다시 추출한 SWF도 검사한다.

오프라인 그림만 보고 정상 판정하지 않는다. PIL이 열린 polygon을 자동으로 닫아 버그를 숨길 수 있다.

---

## 7. RPCS3 테스트

### 캐시

새 폰트가 반영되지 않는 것처럼 보이면 RPCS3 종료 후 다음 캐시를 비운다.

```text
C:\Emul\PS3\rpcs3-v0.0.27-14986-db7f84f9_win64\dev_hdd1\caches
```

2026-08-24 contour 수정 전 캐시는 삭제하지 않고 다음 위치에 보존했다.

```text
...\dev_hdd1\caches_pre_contour_fix_20260824_2345
```

### 최소 확인 화면

타이틀의 CONTINUE 설명 문구:

```text
게임을 세이브한 지점부터 플레이합니다.
```

이 한 문장으로 다음 글자를 동시에 확인할 수 있다.

- `게임`: 임의 ㅁ 오른쪽
- `세이브`: 브의 ㅂ 왼쪽
- `지점`: 지의 삐침 여부
- `합니다`: 합의 ㅎ 형태

추가로 난이도 화면의 다음 문구를 확인한다.

```text
가장 알맞은 난이도입니다. 시리즈 경험자에게 권합니다.
```

---

## 8. 현재 완료 상태

2026-08-24 최종 개발 빌드:

- 메뉴 Scaleform 한글 2,350자 삽입 완료
- HUD CCM/TPF 한글 2,350자 삽입 완료
- SWF contour 닫힘 버그 수정 완료
- 전체 한글 contour 구조 검증 완료
- GAMEDATA 전체 재빌드 완료
- RPCS3 인게임 시각 검증 완료
- 한글 CSM은 `mask=0` 유지

폰트 파손 문제가 다시 생기면 먼저 다음 순서로 확인한다.

1. GAMEDATA에서 실제 사용 SWF를 다시 추출했는가
2. 해당 글리프의 contour가 전부 닫혔는가
3. 원본과 패치 글리프의 SHAPE fill/winding이 같은가
4. RPCS3 캐시를 비웠는가
5. 그 다음에 CSM/Scaleform 배율 문제를 조사한다

---

## 9. 관련 핸드오프

- 이미지/텍스처 작업: `HANDOFF_IMAGE_KR.md`
- 폰트 작업: 이 문서 `HANDOFF_FONT_KR.md`

