# 파이프라인 도구

원본 게임 데이터에서 한국어 패치를 만들기까지 사용한 스크립트 모음입니다.
포맷과 절차 설명은 [문서 사이트](https://kimjh-eclipse.github.io/acer-korean/)를 참고하세요.

실행에는 본인이 합법적으로 소유한 원본 게임 데이터(`BLJS10081`)가 필요합니다.
경로는 스크립트 상단에 하드코딩되어 있으므로, 실제로 재실행하려면 각 파일의
`GAME`/경로 상수를 본인 환경에 맞게 바꿔야 합니다.

## 공용 라이브러리

| 파일 | 역할 |
|---|---|
| `acer_lib.py` | BND4/DCX-EDGE 공용 파서·라이터 |
| `dxt5.py` | DXT5 텍스처 디코드·인코드 |
| `dcp_edge.py` | TPF 내부 DCP-EDGE 압축·해제 |
| `swf_shape.py` | SWF `SHAPE` 레코드 인코드·디코드 |
| `swf_font.py` | SWF `DefineFont3`/`DefineFontAlignZones` 파싱·재빌드 |
| `ttf_to_swf.py` | TrueType 윤곽선 → SWF 좌표/contour 변환 |

## 분석 · 추출

| 스크립트 | 역할 |
|---|---|
| `01_iso_list.py` | 디스크 이미지 파일 목록 나열 |
| `11_extract_disc.py` | 디스크 이미지 전체 추출 |
| `15_find_string.py` / `17_scan_utf8.py` | 문자열·UTF-8 영역 탐색 |
| `32_text_census.py` | 전체 텍스트 컨테이너 전수 조사(`census/`) |
| `37_find_speaker.py` | 화자명 문자열 검색 (4가지 인코딩, `--detail`로 ID 표시) |
| `38_analyze_gfx_text.py` | 화면별 `DefineEditText` 및 외부 폰트 매핑 조사 |
| `39_analyze_align_zones.py` | 원본/패치 SWF 정렬 존(CSM) 비교 |
| `36_diag_glyphpick.py` | 글리프 선택 진단 |

## 폰트

| 스크립트 | 역할 |
|---|---|
| `19_font.py` / `21_font_kr.py` | 초기 폰트 구조 조사·한글 삽입 실험 |
| `29_fontswf.py` | 원본 Scaleform 폰트 SWF 추출·조사 |
| `30_inject_hangul_swf.py` | 원본 SWF에 한글 글리프 삽입 (`font001.swf`/`font002.swf`) |
| `34_glyph_preview.py` | 패치된 SWF 글리프의 오프라인 미리보기·contour 회귀 검사 |
| `35_hud_font.py` | 전투 HUD CCM/TPF 한글 삽입 및 페이지 추가 |
| `31_weight_compare.py` | 폰트 굵기 비교 |

## 번역 대역표

| 파일 | 범위 |
|---|---|
| `kr_mission.py` | 미션 텍스트 병합 로직(`global_line_map`, `tr_line`) |
| `kr_mis_lines.py` | 미션별 아크 모듈을 하나로 병합 |
| `kr_mis_a01.py` ~ `kr_mis_a99.py` | 아크/미션별 대사 번역 (1~20화 + 챌린지/QA) |
| `kr_pilots.py` | 파일럿·오퍼레이터 이름 (짧은 호칭 / 전체명) |
| `kr_prologue.py` | 11개 참전작 도입부 연표 212건 |
| `kr_batch2.py` / `kr_batch3.py` | 메뉴/UI 텍스트 배치 |
| `kr_text.py` / `kr_tutorial.py` | 기타 UI 텍스트, 튜토리얼 텍스트 |

## 재조립 · 빌드

| 스크립트 | 역할 |
|---|---|
| `09_bnd_rebuild.py` | BND4 컨테이너 재작성 공통 로직 |
| `23_rebuild_bdt.py` | HUD 폰트 페이로드 생성, GAMEDATA 재작성 지원 |
| `26_gfx.py` | GFX(Scaleform) 컨테이너 처리 |
| `33_apply_batch2.py` | 미션별 대사·화자명 패치 적용 (`patch_mission_archive`, `patch_mission_names`) |
| `38_patch_launchdata_names.py` | `LAUNCHDATA.BND > fe/FeDataSetting.bnd` 화자명·확인창 패치 |
| `24_build_all.py` | **전체 빌드 진입점** — GAMEDATA/LAUNCHDATA/MISSION/폰트를 한 번에 재작성 |

## 검증

| 스크립트 | 역할 |
|---|---|
| `40_mission_dump.py` | 미션별 잔여 미번역 문자 수 집계·덤프 (인자 없으면 전체 요약) |

## 릴리스

| 스크립트 | 역할 |
|---|---|
| `40_prepare_release.py` | 변경된 파일을 찾아 xdelta 패치 생성, `manifest.json` 기록, round-trip 검증 |
| `41_finalize_release.py` | 배포 폴더 구성, `SHA256SUMS.txt` 생성, ZIP 압축 및 재추출 검증 |

## 작업 기록 (핸드오프 문서)

세션 간 인수인계를 위해 작성한 원본 작업 기록입니다. 요약·정리된 버전은
[문서 사이트](https://kimjh-eclipse.github.io/acer-korean/)에 있습니다.

| 파일 | 내용 |
|---|---|
| `HANDOFF_STATUS_KR.md` | 전체 진행 상태, 화자명 오판 정정 기록 |
| `HANDOFF_FONT_KR.md` | 폰트 작업 상세(열린 contour 버그 등) |
| `HANDOFF_IMAGE_KR.md` | 이미지/텍스처 작업 및 화자명 오판 정정 |
| `HANDOFF_GLYPH_KR.md` | 글리프 렌더링 이슈 배제 기록 |
| `HANDOFF_RUNTIME_TEXT_KR.md` | LAUNCHDATA 런타임 화자명 경로 규명, 연표 번역 |
