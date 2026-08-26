# ACE:R (PS3) 한글화 종합 현황 핸드오프

**대상**: Another Century's Episode R (BLJS10081)
**작성**: 2026-08-26 / 클로드
**성격**: 전체 진행 상황 요약 + 이번 세션에 규명한 "이름 한글화" 검증 결과

---

## 1. 전체 현황 요약

| 영역 | 상태 | 정본 문서 |
|---|---|---|
| 메뉴/UI 폰트 (Scaleform) | 완료 (contour 버그 수정 포함) | `HANDOFF_FONT_KR.md` |
| HUD 폰트 (CCM+TPF) | 완료 | `HANDOFF_FONT_KR.md` |
| 메뉴 텍스트 (선택 화면류) | 완료 | `24_build_all.py` TEXT_JOBS |
| 파일럿/오퍼레이터 이름 | 완료, MenuOpe + LAUNCHDATA FeOpe 경로 패치 | 이 문서 §2 |
| 미션 대사 전체 (1~20화 + 챌린지/QA) | **완료** (145,634자 → 0자) | `kr_mis_lines.py` + `kr_mis_a*.py` |
| 텍스처 내 일본어 문자 | 미착수 | `HANDOFF_IMAGE_KR.md` |
| 글리프 렌더링 이슈 | 해결됨 (열린 contour 버그) | `HANDOFF_GLYPH_KR.md`(배제 기록만) → `HANDOFF_FONT_KR.md`(정본) |

전체 GAMEDATA 빌드는 2026-08-26 최신 상태로 완료됨 (아래 §3).

---

## 2. "이름 한글화" 검증 (이번 세션에 재확인)

### 배경

이전 세션에서 "컷신 화자 이름이 이미지인가"를 오판했다가 정정한 바 있다(`HANDOFF_IMAGE_KR.md` 참고: 실제로는 초상화(TPF)와 이름(FMG/HMG 텍스트)이 분리되어 있고, 이름은 텍스트 오버레이). 이번에 코덱스가 "이름 부분 텍스트가 확실하다"고 재확인했고, 클로드도 이를 다시 직접 검증했다.

### 검증 방법과 결과

방금 새로 빌드한 `GAMEDATA.BDT`에서 `menu\common.bnd`를 직접 풀어 이름 테이블 세 개를 확인했다.

```python
menu\common.bnd
  > MenuOpeName.fmg       (짧은 호칭, 8건)   — 전부 한글
  > MenuOpeListName.fmg   (156건)            — 일본어 잔존 0건
  > MenuOpeFullName.fmg   (156건)            — 일본어 잔존 0건
```

샘플:
```
10003 '신'
2001  '카미유 비단'
2002  '쿼트로 바지나'
5001  '킨케두 나우'
```

`MenuOpeName.fmg`가 8건뿐인 것은 번역 누락이 아니라 **원본 자체가 8명분의 짧은 호칭만 갖고 있기 때문**이다(원본 대비 1:1). 나머지 148명은 짧은 호칭이 없고 List/Full 두 테이블만 쓴다 — 이것이 게임의 실제 구조다.

### 배제한 헛다리

`menu\common.bnd` 안에 `MenuSpeadTagName.fmg`라는, 지금까지 미확인 상태였던 파일이 있어 "혹시 놓친 이름 테이블인가" 의심하고 원본을 열어봤다. 결과는 이름이 아니라 **대사 출력 속도 설정**이었다(一瞬/強早/早い/弱早/普通/弱遅/遅い/強遅 = 즉시~매우 느림, 8건). 번역 대상이 아님을 확인했다.

### 2026-08-26 정정: 인게임 화자명 누락 경로

위 검증은 `menu\common.bnd` 내부만 확인했기 때문에 불충분했다. 인게임 대사 화자명은
`PS3_GAME/USRDIR/LAUNCHDATA.BND > fe/FeDataSetting.bnd > FeOpeName.fmg`를 사용하는 경로가
별도로 있었다. 실제 원본 ID 2002는 `クワトロ`이었고, 기존 `24_build_all.py`는
LAUNCHDATA를 재빌드하지 않아 일본어가 남았다.

수정 후:

```
38_patch_launchdata_names.py
  FeOpeName.fmg          126개 화자명 한글화
  FeOpeNameEnglish.fmg   125개 전체명 한글화
  ID 2002               '쿼트로' / '쿼트로 바지나'
```

`LAUNCHDATA.BND.orig`를 새로 보존했고, 빌드 결과에서 바뀐 외부 엔트리는
`fe\FeDataSetting.bnd` 하나뿐이며 그 안에서도 `FeOpeName*` 두 파일만 바뀐 것을
SHA-256 비교로 확인했다. 동일 컨테이너의 GAMEDATA 사본도 다음 전체 빌드부터
같이 패치되도록 `24_build_all.py`에 통합했다.

---

## 3. 최신 빌드 상태

### 2026-08-26 추가: 연표/인게임 확인창

- `polyg\polyg01_010_19.bnd` ~ `polyg01_110_19.bnd`의 `prologue.fmg`
  11개 작품, 212개 연표 레코드 전체 한글화
- 원본 ID 대응 1:1, 일본어 잔존 0건, 빈 번역 0건 검증
- `FeInGameText.fmg` ID 12371/12376/12378/101009 패치
  (게임 종료, 튜토리얼 종료, 설치 후 종료 확인창)
- 번역 정본: `kr_prologue.py`, LAUNCHDATA/GAMEDATA 통합: `24_build_all.py`

`24_build_all.py` 실행 결과 (2026-08-26):

```
writing 4.297 GB ...
  wrote 4297097216 bytes in 9s
GAMEDATA.BHD / .BDT replaced
--- verification ---
  HUD font ccm: ranges=4086 glyphs=6219 (original 2473/3869)
  font001.swf: 9998 glyphs, Hangul=2350, sorted=True
  font002.swf: 9867 glyphs, Hangul=2350, sorted=True
--- MISSION archive ---
  MISSION archives: 75/81 touched, 8381 strings translated
DONE
```

빌드 후 RPCS3로 실제 부팅 검증도 수행했다:

- 캐시 삭제 후 `PS3_GAME` 폴더로 기동
- **3분 17초간 정상 실행, 크래시 없음** (`RPCS3.log`에 Panic/Fatal 기록 없음)
- `TTY.log`는 0줄로 유지됨 — 이는 **비정상 신호가 아니다**. 이 게임은 크래시 시에만 `[Dantelion2 Panic]`류 메시지를 TTY에 남기므로, TTY가 비어 있다는 것은 오히려 크래시가 없었다는 뜻이다.
- 단, 실제 화면을 스크린샷으로 육안 확인하지는 못했다(클로드는 네이티브 RPCS3 창을 캡처할 도구가 없음). 화면 확인은 사용자가 직접 하거나 스크린샷을 공유해야 한다.

---

## 4. 다음 세션이 할 일 (우선순위 순)

1. **사용자에게 실제 화면 스크린샷을 요청**해 이름/텍스트가 정말 전부 한글로 나오는지 육안 검증을 완료할 것. 특히:
   - 캐릭터/파일럿 선택 화면
   - 미션 중 화자 이름 태그(대사창 상단)
   - 오퍼레이터 초상화 화면
2. 텍스처 내 일본어 문자 작업 착수 (`HANDOFF_IMAGE_KR.md`) — 11,829장 중 어디에 글자가 있는지부터 특정
3. 글리프 CSM 정렬 존(mask=0 유지 중)은 현재 문제 없다고 판단되나, 육안 확인 시 미세한 굵기 불균일이 재발하면 `HANDOFF_GLYPH_KR.md` §4의 미검증 변수(한글 전용 정렬 존 계산)로 돌아갈 것
4. 빌드 전 항상 `.orig` 보존 여부와 디스크 여유공간(현재 32GB) 확인

---

## 5. 운영 규칙 재확인 (반복 강조)

- 빌드(`24_build_all.py`)는 4.3GB를 제자리 덮어쓴다 — **사전 예고 후 진행**
- RPCS3 기동 전 캐시 삭제 필수 (`dev_hdd1/caches`)
- 에뮬레이터는 빠른 반복 실행 금지, 정상 종료 확인
- 문법 검사는 `python -m py_compile`만 사용, 실제 빌드 스크립트를 실수로 실행하지 않도록 주의
