# ACE:R (PS3) 인게임 화자명·확인창·연표 한글화 핸드오프

**대상**: Another Century's Episode R (BLJS10081)  
**작업일**: 2026-08-26  
**상태**: 적용 및 인게임 확인 완료

---

## 1. 이번 세션 결론

인게임 대사의 화자명은 이미지가 아니며, `menu\common.bnd` 내의
`MenuOpeName/ListName/FullName.fmg`도 실제 사용 경로가 아니었다.

실제 런타임 경로:

```text
PS3_GAME/USRDIR/LAUNCHDATA.BND
└─ fe/FeDataSetting.bnd
   ├─ FeOpeName.fmg
   ├─ FeOpeNameEnglish.fmg
   └─ FeInGameText.fmg
```

`LAUNCHDATA.BND`는 해당 컨테이너를 로딩용으로 직접 포함한다. 기존
`24_build_all.py`는 `GAMEDATA.BHD/BDT`만 재작성했기 때문에 화자명이
일본어로 남았다.

---

## 2. 화자명 한글화

### 적용 내용

| 파일 | 적용 수 | 용도 |
|---|---:|---|
| `FeOpeName.fmg` | 126개 | 인게임 대사의 짧은 화자명 |
| `FeOpeNameEnglish.fmg` | 125개 | 전체 화자명 |

샘플:

```text
ID 2001  カミーユ              -> 카미유
ID 2002  クワトロ              -> 쿼트로
ID 2002  クワトロ・バジーナ     -> 쿼트로 바지나
```

실제 인게임에서 `카미유` 화자명과 `Z건담, 카미유, 갑니다!`
대사가 정상 표시되는 것을 스크린샷으로 확인했다.

번역 정본:

- `kr_pilots.py > FE_SHORT`
- `kr_pilots.py > FE_FULL_EXTRA`

---

## 3. 인게임 확인창

`FeInGameText.fmg`의 다음 ID를 한글화했다.

| ID | 내용 |
|---:|---|
| 12371 | 게임 종료 후 타이틀로 돌아가는 확인창 |
| 12376 | 튜토리얼 종료 확인창 |
| 12378 | 게임 데이터 설치 완료 후 종료 확인창 |
| 101009 | 튜토리얼 종료 단문 |

샘플:

```text
튜토리얼을 종료합니다.

종료하시겠습니까?
```

번역 정본은 `38_patch_launchdata_names.py > FE_TEXT`.

---

## 4. 작품별 도입부 연표

경로:

```text
GAMEDATA.BHD/BDT
└─ polyg/polyg01_010_19.bnd ~ polyg01_110_19.bnd
   └─ prologue.fmg
```

### 적용 결과

- 11개 작품 전체
- `prologue.fmg` 212개 레코드 전체 한글화
- 원본 문자열 ID와 번역 ID 1:1 대응
- 일본어 잔존 0건
- 빈 번역 0건
- 원본의 줄 단위 표시 구조 유지

작품 컨테이너:

```text
polyg01_010_19.bnd  기동전사 Z 건담
polyg01_020_19.bnd  기동전사 건담 SEED DESTINY
polyg01_030_19.bnd  기동전사 크로스본 건담
polyg01_040_19.bnd  슈퍼로봇대전 OG
polyg01_050_19.bnd  마크로스 프론티어
polyg01_060_19.bnd  창성의 아쿠에리온
polyg01_070_19.bnd  마크로스 제로
polyg01_080_19.bnd  초시공세기 오거스
polyg01_090_19.bnd  OVERMAN 킹게이너
polyg01_100_19.bnd  코드 기아스 R2
polyg01_110_19.bnd  풀 메탈 패닉!
```

Z 건담 연표는 인게임에서 정상 한글 표시를 확인했다.
번역 정본은 `kr_prologue.py`.

---

## 5. 빌드 통합

`24_build_all.py`에 다음 경로가 영구 통합되었다.

1. GAMEDATA 내 `fe\FeDataSetting.bnd` 사본 패치
2. `LAUNCHDATA.BND > fe\FeDataSetting.bnd` 런타임 사본 패치
3. 11개 `polyg01_*_19.bnd > prologue.fmg` 패치

단독 LAUNCHDATA 패치:

```powershell
python .\38_patch_launchdata_names.py
```

전체 빌드:

```powershell
python .\24_build_all.py
```

빌드 시 항상 `.orig`를 소스로 사용하므로 멱등적이다.

---

## 6. 원본 백업

```text
PS3_GAME/USRDIR/GAMEDATA.BHD.orig
PS3_GAME/USRDIR/GAMEDATA.BDT.orig
PS3_GAME/USRDIR/LAUNCHDATA.BND.orig
```

`LAUNCHDATA.BND` 재조립 후 SHA-256 비교 결과:

- 외부 87개 엔트리 중 `fe\FeDataSetting.bnd`만 변경
- 내부 19개 엔트리 중 의도한 FMG만 변경
- LAUNCHDATA 전체 크기 유지

---

## 7. RPCS3 테스트

실행 경로:

```text
RPCS3:
C:\Emul\PS3\rpcs3-v0.0.27-14986-db7f84f9_win64\rpcs3.exe

EBOOT:
C:\Emul\PS3\Roms\ACER_KR_dev\PS3_GAME\USRDIR\EBOOT.BIN
```

빌드 후 기존 게임별 캐시를 제거하거나 백업 이름으로 이동한 뒤
실행한다.

```text
C:\Emul\PS3\rpcs3-v0.0.27-14986-db7f84f9_win64\dev_hdd1\caches\BLJS10081_
```

최종 테스트 시 RPCS3는 Vulkan, 약 30 FPS로 정상 실행되었다.

---

## 8. 제외 범위

우주 영상에서 나오는 일본어 자막은 이번 작업에서 제외했다.

```text
PS3_GAME/USRDIR/MOVIE/PROLOGUE/MOVPROLOGUE.PAM
```

해당 문장은 FMG/HMG 전수 목록에서 발견되지 않았으며 PAM 영상 구간에
포함된 것으로 보인다. **사용자 요청에 따라 영상은 분석·수정하지 않았다.**

---

## 9. 관련 파일

| 파일 | 용도 |
|---|---|
| `24_build_all.py` | 전체 GAMEDATA/MISSION/LAUNCHDATA 빌드 진입점 |
| `38_patch_launchdata_names.py` | FeDataSetting 화자명·확인창 패치 |
| `kr_pilots.py` | 파일럿 전체명·짧은 화자명 번역 |
| `kr_prologue.py` | 11개 작품 연표 212개 번역 |
| `37_find_speaker.py` | 4가지 인코딩 문자열 검색, `--detail` ID 표시 |
| `HANDOFF_STATUS_KR.md` | 전체 진행 상태 |
| `HANDOFF_IMAGE_KR.md` | 이미지 작업 및 화자명 오판 정정 |

---

## 10. 다음 작업자 체크리스트

1. 추가 일본어 화면이 발견되면 스크린샷의 **정확한 일본어 문장**을 추출한다.
2. `census/text_census.json`에서 먼저 문자열·파일·ID를 찾는다.
3. GAMEDATA 테이블만 보지 말고 LAUNCHDATA 선로딩 사본도 확인한다.
4. 번역은 별도 `kr_*.py` 정본에 추가하고 `24_build_all.py`에 통합한다.
5. RPCS3 실행 중에는 GAMEDATA/LAUNCHDATA를 덮어쓰지 않는다.
6. 빌드 후 BLJS10081 캐시를 새로 만들고 인게임에서 확인한다.

