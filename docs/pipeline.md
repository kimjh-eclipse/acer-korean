# 빌드 파이프라인

## 개요

```
추출 (BND4/DCX-EDGE 파싱)
  ↓
텍스트 대역표 작성 (kr_*.py)
  ↓
폰트 한글 글리프 삽입 (SWF / CCM+TPF)
  ↓
재조립 (GAMEDATA.BHD/BDT, LAUNCHDATA.BND, MISSION/*.BHD/*.BDT 개별 재작성)
  ↓
자동 검증 (잔여 일본어 문자 수, 글리프 수/정렬, 해시)
  ↓
RPCS3 실기 부팅 검증
```

## 1. 추출

`.orig`로 보존한 원본 `GAMEDATA.BHD/BDT`, `LAUNCHDATA.BND`, `MISSION/*.BHD/*.BDT`에서
BND4 엔트리를 나열하고, 엔트리별 DCX-EDGE 압축을 해제합니다. FMG(UTF-16BE)와
HMG(UTF-8) 텍스트 컨테이너, Scaleform SWF 폰트, HUD CCM/TPF 폰트를 각각 별도
스크립트로 다룹니다. 자세한 컨테이너 구조는 [아카이브 구조](archive-format.md)를
참고하세요.

## 2. 텍스트 대역표

번역은 코드(`kr_*.py`)에 원문→번역 딕셔너리로 직접 작성합니다. 기계번역 도구는
쓰지 않고 사람이 직접 검토·번역합니다.

| 파일 | 범위 |
|---|---|
| `kr_mission.py` | 미션 텍스트 병합 로직(`global_line_map`, `tr_line`) |
| `kr_mis_lines.py` | 미션별 아크 모듈(`kr_mis_a01`~`a99`)을 하나로 병합 |
| `kr_mis_a01.py` ~ `kr_mis_a99.py` | 아크/미션별 대사 번역 (1~20화 + 챌린지/QA) |
| `kr_pilots.py` | 파일럿·오퍼레이터 이름 (짧은 호칭 / 전체명) |
| `kr_prologue.py` | 11개 참전작 도입부 연표 212건 |
| `kr_batch2.py`, `kr_batch3.py`, `kr_text.py`, `kr_tutorial.py` | 메뉴/UI/튜토리얼 텍스트 |

### 핵심 함정: 줄 단위 매칭

미션 텍스트 매칭기(`tr_line()`)는 메시지를 `\n` 기준으로 나눈 뒤 **줄 단위로**
번역 사전을 조회합니다. 따라서 사전 키에 `\n`이 포함된 멀티라인 원문을 그대로
넣으면 **영원히 매칭되지 않습니다.** 반드시 줄 단위로 쪼갠 개별 키로 등록해야
합니다. 이 문제는 이번 프로젝트에서 최소 두 번(`kr_mis_a20.py`, `kr_mis_a30.py`)
재발했습니다.

### 핵심 함정: 전각/반각·구두점·오탈자 변형

같은 문장이라도 전각 숫자(`×１`)와 반각 숫자(`×1`), 말줄임표 뒤 마침표 유무
(`……` vs `……。`), 원본 게임 자체의 오탈자(`ウインター` vs `ウィンター`)가
서로 다른 위치에 섞여 있어, **완전 일치 매칭**을 쓰는 이 파이프라인에서는
각각 별도의 사전 키로 등록해야 합니다. `40_mission_dump.py`로 미션별 잔여
문자 수를 검사해 이런 변형을 찾아냈습니다.

## 3. 폰트

메뉴/UI는 Scaleform SWF 벡터 폰트, 전투 HUD는 CCM+TPF 비트맵 폰트로 별도
파이프라인을 씁니다. 자세한 내용은 [Scaleform 폰트 한글화](font.md)를 참고하세요.

## 4. 재조립

`24_build_all.py`가 전체 빌드의 단일 진입점입니다.

```powershell
Set-Location -LiteralPath '<repo>\work_acer'
$env:PYTHONIOENCODING = 'utf-8'
python .\24_build_all.py
```

빌드는 항상 `.orig`를 소스로 사용하므로 **멱등적**입니다(여러 번 실행해도 같은
결과가 나옵니다). 다음을 순서대로 재작성합니다.

1. `GAMEDATA.BHD/BDT` — 미션 텍스트, 메뉴 텍스트, 폰트, `fe/FeDataSetting.bnd` 사본,
   11개 `polyg01_*_19.bnd > prologue.fmg`
2. `LAUNCHDATA.BND` — 런타임에서 실제로 읽는 `fe/FeDataSetting.bnd` 사본
   (`38_patch_launchdata_names.py`)
3. `MISSION/*.BHD/*.BDT` — 미션별 대사·적 이름 텍스트 (`33_apply_batch2.py`)

> `GAMEDATA.BDT`는 4.3GB이며 빌드가 제자리에서 덮어씁니다. 쓰기 도중 중단하면
> 파일이 손상될 수 있으므로, 빌드는 완료될 때까지 중단하지 않아야 합니다.

## 5. 자동 검증

`24_build_all.py`의 마지막 단계에서 다음을 확인합니다.

```text
font001.swf: 9998 glyphs, Hangul=2350, sorted=True
font002.swf: 9867 glyphs, Hangul=2350, sorted=True
HUD font ccm: ranges=4086 glyphs=6219
MISSION archives: 75/81 touched, 8381 strings translated
```

미션별 잔여 일본어 문자 수는 `40_mission_dump.py`로 별도 확인합니다.

```powershell
python .\40_mission_dump.py           # 전체 미션 요약, TOTAL untranslated 확인
python .\40_mission_dump.py M20_061   # 특정 미션의 잔여 원문 덤프
```

이번 프로젝트의 최종 검증 결과는 전체 145,634자 → 0자였습니다.

## 6. 배포 패치 생성

빌드가 끝나면 원본(`.orig`)과 결과물을 xdelta로 비교해 패치를 만들고,
역적용(round-trip) 검증을 거쳐 배포 ZIP을 구성합니다.

| 파일 | 역할 |
|---|---|
| `40_prepare_release.py` | 변경된 152개 파일을 찾아 xdelta 패치 생성, `manifest.json` 기록 |
| `41_finalize_release.py` | 배포 폴더 구성, `SHA256SUMS.txt` 생성, ZIP 압축 및 재추출 검증 |

## 7. RPCS3 실기 검증

빌드 후 RPCS3 캐시를 비우고 `PS3_GAME` 폴더로 직접 부팅해 크래시 여부와 화면을
확인합니다. `RPCS3.log`에 Panic/Fatal 기록이 없고 `TTY.log`가 비어 있으면
정상(이 게임은 크래시 시에만 TTY에 로그를 남깁니다).
