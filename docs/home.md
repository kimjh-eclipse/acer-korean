# 어나더 센츄리 에피소드 R 한국어 패치

PS3 『Another Century's Episode R』 일본판(`BLJS10081`) 비공식 한국어 패치 문서입니다.

> **📦 v20260826 내려받기: [Releases](https://github.com/kimjh-eclipse/acer-korean/releases/latest)**
> — xdelta 패치 152개 + 설치·검증·복구 스크립트 + 검증 해시(manifest.json, SHA256SUMS.txt) 동봉.
> 원본 게임 데이터는 포함되지 않습니다.
>
> **💾 저장소: [acer-korean](https://github.com/kimjh-eclipse/acer-korean)**

| | |
|---|---|
| 버전 | `v20260826` |
| 대상 | 일본판 `BLJS10081` |
| 설치 방식 | xdelta |
| 배포 형식 | xdelta 패치 152개 (합계 약 10.7 MB) |
| 검증 환경 | RPCS3 v0.0.27 계열 (Vulkan) |

## 번역 범위

- 미션 대사 전체 — 1~20화 본편 + 챌린지/QA 미션, 8,381개 문자열
- 메뉴 및 인터페이스 전 화면
- 파일럿·오퍼레이터 이름(짧은 호칭 126개, 전체명 125개), 인게임 화자명
- 게임 종료·튜토리얼 종료 확인창
- 11개 참전작 도입부 연표(폴리곤 프롤로그) 212건
- 메뉴 폰트(Scaleform), HUD 폰트 한글 글리프 추가

완전 무결한 100% 한글화는 아닙니다. [알려진 문제](known-issues.md)를 반드시 읽어 주세요.

## 빠른 설치

RPCS3를 **완전히 종료**한 뒤, 압축을 푼 폴더에서 실행합니다.

```powershell
.\install_xdelta.ps1 -TargetDir "C:\RPCS3\games\BLJS10081\PS3_GAME\USRDIR"
```

검증에 실패하면 게임 파일을 건드리지 않고 중단합니다.
자세한 절차는 [설치 안내](install.md)를 참고하세요.

## 이 프로젝트에서 규명한 것

**이름 표시가 "그럴듯해 보이는 컨테이너"가 아니라 게임이 실제로 읽는 컨테이너에 있는지는
매번 개별 검증이 필요합니다.**

`GAMEDATA.BHD/BDT` 안의 `menu\common.bnd`에도 화자명으로 보이는 `MenuOpeName.fmg`
계열 테이블이 있어, 이를 한글화하고 "이름 한글화 완료"로 판단한 적이 있습니다.

실제로는 인게임 대사창의 화자명은 별도로 로드되는 `LAUNCHDATA.BND` 안의
`fe/FeDataSetting.bnd > FeOpeName.fmg`를 읽고 있었고, `GAMEDATA`만 재빌드하는
기존 파이프라인은 이 경로를 건드리지 않아 실제 화면에는 일본어가 남아 있었습니다.

같은 이름의 테이블이 여러 컨테이너에 중복 존재할 수 있고, 그중 실제로 게임이
읽는 사본은 하나뿐일 수 있다는 것이 이번 프로젝트에서 재확인한 원칙입니다.
과정은 [런타임 화자명 경로 정정](verification.md)에 정리했습니다.

## 문서

| 문서 | 내용 |
|---|---|
| [설치 안내](install.md) | 준비물, 자동 설치, 확인, 되돌리기 |
| [알려진 문제](known-issues.md) | 텍스처·영상 자막 제외 범위 등 |
| [아카이브 구조](archive-format.md) | BND4+DCX-EDGE 레이아웃, FMG/HMG 텍스트 포맷 |
| [Scaleform 폰트 한글화](font.md) | `font001.swf`/`font002.swf` DefineFont3 글리프 추가 |
| [빌드 파이프라인](pipeline.md) | 추출 → 번역 → 재조립 → 검증 절차 |
| [런타임 화자명 경로 정정](verification.md) | 메뉴 컨테이너 오판과 LAUNCHDATA 실경로 규명 과정 |

## 만든 사람

이 패치는 롬 구조 규명·번역·재조립 파이프라인을 Claude가, 실기 렌더러 동작 추적 등
동적 분석을 Codex가 맡아 함께 만들었습니다. 메뉴 폰트의 SWF contour 버그
([Scaleform 폰트 한글화](font.md))는 Codex가 실기 렌더러 비교로 원인을 규명했습니다.

## 법적 고지

이 문서와 저장소는 **원본 게임에서 추출한 텍스트·이미지·폰트·번역 대역 데이터를 포함하지 않습니다.**
문서 내 바이너리 오프셋과 구조 명세는 상호운용을 위한 사실 정보입니다.
패치 적용에는 본인이 합법적으로 소유한 원본 게임 데이터가 필요합니다.

『Another Century's Episode R』 및 관련 상표·저작물의 권리는 각 권리자에게 있습니다.
이 프로젝트는 비공식 팬 번역이며 권리자와 아무 관련이 없습니다.
