# ACE:R (PS3) 이미지 한글화 핸드오프

**대상**: Another Century's Episode R (BLJS10072 표기 주의 — 실제 타이틀 ID는 **BLJS10081**)
**작성**: 2026-08-23 / 클로드
**전제**: 텍스트·폰트 한글화는 별도 진행 중이며 이 문서는 **텍스처(이미지) 안에 그려진 글자**만 다룬다.

---

## 0. 먼저 읽을 것 — 정정 사항

작업 도중 "컷신 화자 이름(`クワトロ`)이 이미지라서 번역이 안 된다"고 판단한 적이 있는데 **틀렸다.**

4가지 인코딩(UTF-16BE / UTF-8 / Shift-JIS / UTF-16LE)으로 GAMEDATA 전체와 81개 MISSION 아카이브를
전수 검색한 결과 `クワトロ`는 텍스트 파일(.fmg / .hmg)에 존재한다. 다만 이 검색 결과만으로
`クワトロ`가 포함된 여러 파일 중 **실제 화자 표시가 어느 테이블을 참조하는지**는
확정할 수 없었다. 기존 문서가 이를 `MenuOpe*`로 단정한 것은 오류였다.

2026-08-26 재조사에서 실제 인게임 화자명 경로를 확인했다.

```
PS3_GAME/USRDIR/LAUNCHDATA.BND
  > fe/FeDataSetting.bnd
    > FeOpeName.fmg          ID 2002 = クワトロ
    > FeOpeNameEnglish.fmg   ID 2002 = クワトロ・バジーナ
```

`LAUNCHDATA.BND`는 이 컨테이너를 로딩용으로 직접 포함한다. 기존 빌드는
`GAMEDATA.BHD/BDT`만 재작성했기 때문에 이 화자명 테이블을 누락했다.
`38_patch_launchdata_names.py`가 짧은 화자명 126개와 전체명 125개를 패치하며,
`24_build_all.py`에도 통합됐다.

→ **화자 이름은 이미지가 아니지만, `MenuOpe*`가 아니라 `FeOpeName*`이 핵심 경로다.**

이 프로젝트에서 같은 종류의 오판이 반복됐다. **"이미지인 것 같다"고 판단하기 전에 반드시
4가지 인코딩으로 전수 검색할 것.** 도구는 `37_find_speaker.py` (인수로 검색어).

```bash
python 37_find_speaker.py 'ゲーム'
```

---

## 1. 작업 환경

| 항목 | 값 |
|---|---|
| 원본 ISO | `C:\Emul\Switch\패치유틸.xdeltaUI\Another Centurys Episode R (Japan)\Another Century's Episode R (Japan).iso` (20.2GB 복호화본) |
| 작업 폴더 | `C:\Emul\Switch\패치유틸.xdeltaUI\work_acer` |
| 게임 폴더(개발 부팅) | `C:\Emul\PS3\Roms\ACER_KR_dev\PS3_GAME` |
| 원본 백업 | 같은 폴더의 `GAMEDATA.BDT.orig` / `GAMEDATA.BHD.orig` (**지우지 말 것**, 모든 빌드의 소스) |
| 에뮬레이터 | RPCS3 `C:\Emul\PS3\rpcs3-v0.0.27-14986-db7f84f9_win64` |

**ISO 폴더명에는 어포스트로피가 없고 ISO 파일명에는 있다.** 경로 실수 주의.

### 부팅 규칙 (중요)

1. 빌드는 `python 24_build_all.py` 하나로 통일. 항상 `.orig`에서 읽어 4.3GB를 **제자리 덮어쓰기**한다.
   - **중단하면 GAMEDATA.BDT가 손상된다.** 실제로 한 번 2.58GB로 잘린 사고가 있었다. 재실행하면 복구된다.
2. 테스트 부팅 전 **RPCS3 캐시를 반드시 지운다.** 안 지우면 옛 데이터를 재사용해 패치가 반영되지 않는다.
   ```bash
   rm -rf "$RPCS3/dev_hdd1/caches" && mkdir -p "$RPCS3/dev_hdd1/caches"
   ```
3. 게임 자체 오류는 `$RPCS3/log/TTY.log`에 찍힌다(Dantelion2 Panic). 크래시 원인 추적에 가장 유용하다.

---

## 2. 컨테이너 구조 (전부 빅엔디언)

```
GAMEDATA.BHD (헤더/인덱스)  +  GAMEDATA.BDT (4.3GB 데이터)
  └─ 엔트리 10,242개, 이름은 Shift-JIS, 0x800 정렬
       └─ 각 엔트리: DCX 압축(플래그 0x01) 또는 생 데이터
            └─ BND4 컨테이너 (중첩 가능, 최대 3단)
                 └─ TPF (텍스처 묶음)
                      └─ 페이지별 DCP-EDGE 압축 페이로드
```

MISSION 텍스트/텍스처는 별도 파일: `MISSION/M*.BHD` + `M*.BDT` (0x10 정렬).

### 이미 구현된 코덱 (work_acer)

| 파일 | 내용 | 검증 상태 |
|---|---|---|
| `acer_lib.py` | BND4/BHF4 파서, **DCX EDGE** 압축/해제, FMG/HMG 파서·빌더 | 무변경 왕복 바이트 일치 |
| `dcp_edge.py` | **DCP-EDGE**(TPF 내부 압축) 압축/해제 | 폰트 13페이지 전부 바이트 일치 |
| `dxt5.py` | DXT5(BC3) 디코드/인코드, 블록 단위 부분 재인코딩 | 디코더 PIL과 오차 1 이내 |
| `35_hud_font.py` | **TPF 파서·빌더** (페이지 추가 지원) | 폰트 TPF 5종 바이트 일치 |
| `09_bnd_rebuild.py` | BND4 재조립 (정렬 자동 검출) | 무변경 바이트 일치 |
| `23_rebuild_bdt.py` | GAMEDATA 전체 재작성 (슬롯 크기 제약 제거) | BHD 무변경 바이트 일치 |

**즉 컨테이너에서 텍스처를 꺼내고 다시 넣는 경로는 이미 다 열려 있다.**

---

## 3. 텍스처 포맷

### 3.1 TPF 레이아웃 (실측 확정)

```
0x00  'TPF\0'
0x04  u32  dataSize   = 페이로드 크기 합
0x08  u32  count      = 페이지 수
0x0C  4B   플랫폼 플래그 (02 03 02 00)
0x10  엔트리 × count, 각 0x20:
        +0x00 u32 dataOffset
        +0x04 u32 dataSize
        +0x08 u8  format      (아래 표)
        +0x09 u8  cubemap
        +0x0A u8  mipmaps
        +0x0B u8  flags       (2 = DCP-EDGE 압축)
        +0x0C u16 width
        +0x0E u16 height
        +0x18 u32 nameOffset
      이름 슬롯 (엔트리 간격으로 검출, 16/18/32B)
      페이로드 (0x80 정렬, 첫 오프셋은 원본값이 하한)
      꼬리 0x80 패딩
```

`35_hud_font.py`의 `tpf_parse()` / `tpf_build()`가 이걸 그대로 구현하고 있다.

### 3.2 format 값

| 값 | 의미 | 바이트/픽셀 |
|---|---|---|
| 5 | DXT5 (BC3) | 1.0 |
| 9 | RGBA32 | 4.0 |
| 16 | **8비트 인덱스 컬러** | 1.0 |
| 26 | 미규명 (512x512 다수) | — |

### 3.3 인덱스 컬러 텍스처 (fmt=16) — 핵심

오퍼레이터 초상화가 이 형식이고, **본체 + 팔레트 두 파일이 쌍으로** 들어 있다.

```
\fe\operator\ope02\ope001\ope02001201.tpf          fmt=16  256x128   → 32,768B (1B/px)
\fe\operator\ope02\ope001\ope02001201_Pallet.tpf   fmt=9   256x2     → 2,048B (512엔트리 × 4B)
```

**픽셀 데이터는 Morton(Z-order) 스위즐되어 있다.** 선형으로 읽으면 가로 줄무늬로 깨진다.

디스위즐 검증: 인접 픽셀 편차가 선형 `수평 14.2 / 수직 48.6` → Morton `12.1 / 12.4`로 떨어진다.

```python
def morton_lut(n):
    """n x n 타일의 Morton index -> (x, y)"""
    bits = n.bit_length() - 1
    i = np.arange(n * n)
    xs = np.zeros(n * n, np.int32); ys = np.zeros(n * n, np.int32)
    for k in range(bits):
        xs |= ((i >> (2 * k)) & 1) << k
        ys |= ((i >> (2 * k + 1)) & 1) << k
    return xs, ys

def unswizzle(data, w, h):
    """RSX 스위즐은 min(w,h) 정사각 타일 단위"""
    src = np.frombuffer(data, np.uint8)
    n = min(w, h)
    xs, ys = morton_lut(n)
    out = np.zeros((h, w), np.uint8)
    tx, ty = w // n, h // n
    for j in range(ty):
        for i in range(tx):
            off = (j * tx + i) * n * n
            out[j*n:(j+1)*n, i*n:(i+1)*n][ys, xs] = src[off:off+n*n]
    return out
```

팔레트 채널 순서는 **ARGB**(즉 `pal[:, [1,2,3,0]]`로 RGBA 변환)로 보면 그림이 정상으로 나온다.
다만 512엔트리 중 뒤 256이 앞 256의 사본으로 보이는 경우가 있어, 실제로 어느 절반이 쓰이는지는
**미확인**이다.

작동하는 디코드 예시는 `img_out/ope02001201_tiled_ARGB.png` (초상화 1장 + 작은 변형 2장이 든 아틀라스).

---

## 4. 이미지 자산 인벤토리 (실측)

텍스트가 들어갈 만한 트리만 집계한 TPF 텍스처 **11,829장**.

| 트리 | 텍스처 | 컨테이너 용량 | 주요 구성 |
|---|---|---|---|
| `menu` | 10,543 | 194MB | DXT5 20x20 2,366장 / RGBA32 256x2 2,229장(팔레트) / fmt26 512x512 1,238장 / DXT5 40x20 804장 |
| `fe` | 1,189 | 9.3MB | **IDX8 256x128 540장 + 팔레트 256x2 541장** (오퍼레이터 초상화) |
| `GraphicsSystemTex` | 96 | 2.7MB | 128x128 다수, 2048x1024 2장 |
| `proto_Logo` | 1 | 0.67MB | RGBA32 1024x1024 (기동 로고) |

`menu` 트리의 20x20 / 24x24 / 40x20 DXT5 수천 장은 아이콘·버튼 스프라이트로 보인다.
`menu\story\tex` 1,352 엔트리, `menu\select\tex` 153 엔트리가 있다.

---

## 5. 남은 일 (이 문서의 본론)

### 5.1 어느 텍스처에 일본어 글자가 있는지 특정 — **미완**

11,829장 중 글자가 그려진 것을 골라내야 한다. 텍스트 검색으로는 찾을 수 없다(픽셀이므로).
제안하는 방법:

1. 트리별로 전부 PNG로 덤프한다(코덱은 이미 있음, 위 3절).
2. 컨택트 시트를 만들어 사람이 훑는다. 또는 OCR(일본어)로 1차 후보를 걸러낸다.
3. 후보 목록을 `census/` 에 표로 남긴다.

우선순위가 높을 것으로 추정되는 곳:
- `proto_Logo` 1024x1024 — 기동 시 로고
- `GraphicsSystemTex` 2048x1024 — 시스템 공용(경고문·저작권 표기 가능성)
- `menu\select\tex\logo\logo.tpf` — 작품 로고(스크린샷의 「機動戦士ガンダムSEED DESTINY」 로고 등)
- `menu\story\tex\parts` — 스토리 화면 UI 부품

**단, 작품 로고는 저작물 그대로이므로 번역 대상이 아닐 수 있다.** 판단이 필요하다.

### 5.2 인덱스 컬러 텍스처 재인코딩 — **미완**

디코드는 되지만 **되돌리는 경로가 검증되지 않았다.** 필요한 것:

1. **스위즐 재적용**: `unswizzle`의 역함수. LUT를 그대로 뒤집으면 되지만 무변경 왕복
   (decode → encode → 원본 바이트 일치)을 **반드시 먼저 검증**할 것.
2. **팔레트 제약 하의 색상 양자화**: 글자를 새로 그리면 새 색이 필요하다. 팔레트가 256색으로
   고정이므로 (a) 기존 팔레트에서 가장 가까운 색을 쓰거나 (b) 팔레트 일부 엔트리를 교체해야 한다.
   초상화 색을 망치지 않는 선에서 여유 엔트리를 찾아야 한다.
3. **512엔트리 팔레트의 절반 문제** 규명 (3.3절 참고).

### 5.3 DXT5 텍스처 재인코딩 — **부분 완료**

`dxt5.py`의 인코더는 폰트 아틀라스에서 실제로 쓰이고 인게임 검증까지 됐다. 다만:
- 품질 최적화는 안 했다(엔드포인트를 블록의 최소/최대 휘도로 잡는 단순 방식).
- **블록 단위 부분 재인코딩**을 지원한다(`encode_region`). 원본을 최대한 보존하려면 이걸 쓸 것.

### 5.4 이 게임에서 얻은 원칙 — 반드시 지킬 것

작업 중 네 번 같은 실수를 반복했다. **규격서나 상식보다 원본이 실제로 쓰는 값을 따라야 한다.**

| 사례 | 규격/상식 | 원본 실제 | 결과 |
|---|---|---|---|
| DCX 헤더 0x14 | 상수로 착각 | `0x2C + EgdT크기` (청크 수 비례) | 게임 자체 assert로 크래시 |
| DCP EgdT 마지막 필드 | 총 크기 | 상수 `0x00100000` | 작은 텍스처 전부 깨짐 |
| BND 재조립 정렬 | 0x10 가정 | LAUNCHDATA는 0x800 | 파일이 68KB 줄어듦 |
| SWF 글리프 bounds | 실제 외곽 사각형 | **전부 빈 값(0800)** | 인게임 글꼴 깨짐 |

**새 필드를 채우기 전에 원본 값의 분포를 세어 보라.** 그리고 무변경 재조립이 바이트 일치하는지
먼저 검증한 뒤에만 실제 수정을 하라. 크기가 다른 파일 여러 개로 검증해야 한다(한 개는 우연히 통과한다).

---

## 6. 참고: 텍스트 쪽 진행 상황

이미지 작업자가 중복 작업을 하지 않도록 기록한다.

| 영역 | 상태 |
|---|---|
| 메뉴·UI·시스템 메시지 | 거의 완료 (se001/011/021/031/041/051/061/071/081) |
| 작품명 25건, 파일럿 이름 154명 | 완료 |
| 미션 목표·실패 조건 | 62개 미션 전체 완료 |
| 지상 튜토리얼 399건 | 완료 |
| 미션 무전 18.5만 자 | 공통 문구만 (문자 기준 5.7%) |
| 스토리 대사 21.4만 자 | 미착수 |
| 폰트 | 메뉴(Scaleform SWF)·HUD(CCM/TPF) 양쪽에 KS X 1001 2,350자 삽입 완료 |

폰트의 일부 화면에서 `임`의 ㅁ 오른쪽 획, `브`의 ㅂ 왼쪽 획이 사라지고 `지`에 삐침이 생기며
`합`의 ㅎ이 변형되는 문제는 **TTF→SWF 변환기가 contour의 마지막 닫힘 edge를 누락한 것**이
원인이었다. 오프라인 미리보기는 PIL이 polygon을 자동으로 닫아서 정상으로 보였지만 Scaleform은
열린 SHAPE contour를 그대로 테셀레이션했다. 원본 일본어 contour는 전부 닫혀 있는 반면 기존
한글은 `임` 5개 중 3개, `브` 3개 전부, `지` 2개 전부, `합` 6개 중 4개가 열려 있었다.

2026-08-24 `ttf_to_swf.py`의 `ContourPen._closePath()`가 열린 contour에 시작점으로 돌아가는
line edge를 명시적으로 추가하도록 수정됐다. 앞서 의심한 CSM 정렬 존은 원인이 아니었으므로
한글은 기존처럼 `mask=0`이 기본이다. 별도 A/B 실험이 필요할 때만 `ACER_ZONE=dominant`로 원본
폰트의 주류 `mask=3` 레코드를 적용한다. GFX/정렬 존 조사 도구는
`38_analyze_gfx_text.py`, `39_analyze_align_zones.py`이다.

---

## 7. 시작하기

```bash
cd "C:\Emul\Switch\패치유틸.xdeltaUI\work_acer"

# 1) 특정 문자열이 텍스트인지 이미지인지 먼저 확인
python 37_find_speaker.py '찾을문자열'

# 2) 텍스처 인벤토리 재생성
cat census/texture_inventory.txt

# 3) 인덱스 컬러 텍스처 디코드 예시 (3.3절 코드 참고)
#    img_out/ 에 결과 PNG가 남아 있다

# 4) 빌드 (4.3GB 덮어쓰기, 중단 금지)
python 24_build_all.py

# 5) 테스트 부팅 전 캐시 삭제
rm -rf "/c/Emul/PS3/rpcs3-v0.0.27-14986-db7f84f9_win64/dev_hdd1/caches"
```
