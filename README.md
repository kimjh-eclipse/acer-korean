# 어나더 센츄리 에피소드 R 한국어 패치

**Another Century's Episode R** 일본판(PS3, `BLJS10081`) 한국어 패치입니다.

메뉴·UI, 파일럿·오퍼레이터 이름, 인게임 대사창 화자명, 1~20화 전체 미션 대사와
챌린지/QA 미션, 11개 참전작 도입부 연표를 한글화했습니다. 메뉴/HUD 폰트에는
한글 글리프를 새로 추가했습니다.

> **📦 v20260826 내려받기: [Releases](../../releases/latest)**
> — xdelta 패치 152개 + 설치·검증·복구 스크립트 + 검증 해시(manifest.json, SHA256SUMS.txt) 동봉.
> 원본 게임 데이터는 포함되지 않습니다.
>
> **📖 문서 사이트: https://kimjh-eclipse.github.io/acer-korean/**
> (설치 안내 · 알려진 문제 · BND4/DCX-EDGE 아카이브 구조 · Scaleform 폰트 한글 이식 · 빌드 파이프라인)
> — 소스는 [docs/](docs/_sidebar.md)에 있습니다.

| | |
|---|---|
| 버전 | `v20260826` |
| 대상 | 일본판 `BLJS10081` |
| 설치 방식 | xdelta |
| 배포 형식 | xdelta 패치 152개 (합계 약 10.7 MB) |
| 검증 환경 | RPCS3 v0.0.27 계열 (Vulkan) |

> **원본 게임 데이터는 직접 준비해야 합니다.**
> 이 저장소에는 게임 파일이나 ISO가 들어 있지 않으며, 제공하지도 않습니다.

---

## 번역 범위

- 미션 대사 전체 — 1~20화 본편 + 챌린지/QA 미션(M30/M35/M90/M91/M92/M99 계열), 8,381개 문자열
- 메뉴/UI 전 화면
- 파일럿·오퍼레이터 이름 — 짧은 호칭 126개, 전체명 125개
- 인게임 대사창 화자명 (`LAUNCHDATA.BND > fe/FeDataSetting.bnd > FeOpeName.fmg`)
- 게임 종료·튜토리얼 종료 등 확인창 4건
- 11개 참전작 도입부 연표(`polyg01_*_19.bnd > prologue.fmg`) 212건
- 메뉴 폰트(Scaleform `font001.swf`/`font002.swf`), HUD 폰트(CCM+TPF)에 한글 글리프 추가

완전 무결한 100% 한글화는 아닙니다. [알려진 문제](docs/known-issues.md)를 참고하세요.

## 설치

RPCS3를 **완전히 종료**한 뒤, 압축을 푼 폴더에서 실행합니다.

```powershell
.\install_xdelta.ps1 -TargetDir "C:\RPCS3\games\BLJS10081\PS3_GAME\USRDIR"
```

대상 폴더는 `GAMEDATA.BHD`, `GAMEDATA.BDT`, `LAUNCHDATA.BND`, `MISSION` 폴더가
들어 있는 `USRDIR` 폴더입니다. 원본 152개 파일의 크기·SHA-256을 먼저 검사한 뒤에만
패치를 적용하며, 검증에 실패하면 게임 파일을 건드리지 않고 중단합니다.

```powershell
# 상태 확인
.\verify_xdelta.ps1 -TargetDir "C:\RPCS3\games\BLJS10081\PS3_GAME\USRDIR"

# 백업 복구
.\restore_xdelta_backup.ps1 -TargetDir "C:\RPCS3\games\BLJS10081\PS3_GAME\USRDIR" -BackupDir ".\backup_original_YYYYMMDD_HHMMSS"
```

자세한 절차는 [설치 안내](docs/install.md)를 참고하세요.

## 알려진 제한

- 텍스처(이미지)에 그려진 일본어 문자는 이번 버전에서 다루지 않았습니다.
- 오프닝 등 `MOVIE/PROLOGUE/MOVPROLOGUE.PAM`에 삽입된 일본어 자막은 다루지 않았습니다.

자세한 내용은 [알려진 문제](docs/known-issues.md)를 읽어 주세요.

## 검증 정보

xdelta 152개를 원본(`.orig`)에 역적용해 패치본과 SHA-256 전량 일치를 확인했습니다.
전체 목록은 [SHA256SUMS.txt](SHA256SUMS.txt), [manifest.json](manifest.json)을 참고하세요.

| 파일 | 크기 | SHA-256 |
|---|---:|---|
| `GAMEDATA.BHD` | 758,461 | `1A941AE37964724A087E82D06EDF414EE751B59BEE5FBF672773D11A1C909F7` |
| `GAMEDATA.BDT` | 4,297,097,216 | `AA2C623B4B1159E489848E2B87C2D0FEEBE476AB0836D4EB09E4451CAC70D5C1` |
| `LAUNCHDATA.BND` | 41,172,772 | `57C68DDCACB1A3E81FBE19A81B5C7105181187C547AEB5E1F27DCA07FC30CECF` |

(MISSION BHD/BDT 149개의 해시는 [manifest.json](manifest.json)에 전부 기록되어 있습니다.)

## 오류 제보

[Issues](../../issues)에 다음을 함께 올려 주시면 확인이 빠릅니다.

1. 화면 캡처
2. 그 화면까지 들어간 경로 (어떤 미션·메뉴를 거쳤는지)
3. 사용한 패치 버전
4. `verify_xdelta.ps1` 실행 결과

## 문서

### 기술 문서

BND4/DCX-EDGE 아카이브 구조, FMG/HMG 텍스트 포맷, LAUNCHDATA 런타임 사전로딩 경로,
Scaleform SWF 한글 글리프 이식 방법을 정리했습니다.
읽기 좋은 형태는 **[문서 사이트](https://kimjh-eclipse.github.io/acer-korean/)**,
소스는 [`docs/`](docs/home.md)에 있습니다.

| 문서 | 내용 |
|---|---|
| [아카이브 구조](docs/archive-format.md) | GAMEDATA/LAUNCHDATA/MISSION의 BND4+DCX-EDGE 구조, FMG/HMG 텍스트 포맷 |
| [Scaleform 폰트 한글화](docs/font.md) | `font001.swf`/`font002.swf` DefineFont3 글리프 추가, HUD CCM/TPF 폰트 |
| [빌드 파이프라인](docs/pipeline.md) | 추출 → 번역 → 재조립 → 검증 절차 |
| [런타임 화자명 경로 정정](docs/verification.md) | 메뉴 컨테이너 오판과 LAUNCHDATA 실경로 규명 과정 |

### 배포물 문서

- [사용법 (전문)](README_사용법.txt)
- [알려진 문제](docs/known-issues.md)
- [변경 내역](CHANGELOG.txt)
- [파일 해시 목록](SHA256SUMS.txt)

### 도구

- [파이프라인 도구](tools/README.md) — 추출·번역·폰트·빌드·검증 스크립트 전체

## 만든 사람

이 패치는 롬 구조 규명·번역·재조립 파이프라인을 Claude가, 실기 렌더러 동작 추적 등
동적 분석을 Codex가 맡아 함께 만들었습니다. 메뉴 폰트의 SWF contour 버그
([Scaleform 폰트 한글화](docs/font.md))는 Codex가 실기 렌더러 비교로 원인을 규명했습니다.

## 라이선스

이 저장소의 문서와 스크립트는 [Apache License 2.0](LICENSE)을 따릅니다.

포함된 `xdelta.exe`는 별도 라이선스(GPL)입니다. [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)를 참고하세요.

패치 파일은 원본 게임 데이터를 포함하지 않으며, 원본 파일이 있어야만 적용됩니다.
