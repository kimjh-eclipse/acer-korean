# 설치 안내

## 적용 대상

PS3 『Another Century's Episode R』 **일본판** — 게임 ID `BLJS10081`

다른 리전판에는 적용할 수 없습니다.

> **원본 게임 데이터는 직접 준비해야 합니다.**
> 이 저장소와 배포물에는 게임 파일이나 ISO가 들어 있지 않으며, 제공하지도 않습니다.

## 1. 준비

1. **RPCS3를 완전히 종료합니다.** 실행 중이면 설치가 거부됩니다.
2. 게임 폴더의 `USRDIR`을 확인합니다.
   ```
   <게임 폴더>\PS3_GAME\USRDIR
   ```
3. 그 안에 `GAMEDATA.BHD`, `GAMEDATA.BDT`, `LAUNCHDATA.BND`, `MISSION` 폴더가 있어야 합니다.
   원본 152개 파일의 정확한 크기와 SHA-256은 [manifest.json](https://github.com/kimjh-eclipse/acer-korean/blob/main/manifest.json)에
   `source_size` / `source_sha256`으로 전부 기록되어 있습니다.
4. `GAMEDATA.BDT`는 4.3GB입니다. 설치 스크립트가 임시 파일에 패치를 적용한 뒤
   교체하므로, 대상 드라이브에 최소 5GB의 여유 공간이 있어야 합니다.
5. 세이브 데이터를 지울 필요는 없습니다. 다만 백업을 권장합니다.

## 2. 내려받기

[Releases](https://github.com/kimjh-eclipse/acer-korean/releases/latest)에서
최신 ZIP을 받아 압축을 풉니다. 압축을 풀면 아래 파일이 나옵니다.

```
install_xdelta.ps1
verify_xdelta.ps1
restore_xdelta_backup.ps1
xdelta.exe
manifest.json
patches\                 GAMEDATA.BHD / GAMEDATA.BDT / LAUNCHDATA.BND / MISSION\*.BHD,*.BDT
README_사용법.txt
CHANGELOG.txt
SHA256SUMS.txt
```

## 3. 자동 설치 (권장)

압축을 푼 폴더에서 PowerShell을 엽니다.
폴더 빈 곳에서 `Shift` + 마우스 오른쪽 클릭 → "여기에 PowerShell 창 열기".

```powershell
.\install_xdelta.ps1 -TargetDir "C:\RPCS3\games\BLJS10081\PS3_GAME\USRDIR"
```

실행이 막히면 아래를 먼저 실행합니다.

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### 스크립트가 하는 일

1. RPCS3 실행 여부 확인
2. 대상 경로 확인 (`USRDIR` 폴더인지)
3. `manifest.json` 기준으로 원본 152개 파일의 크기와 SHA-256 검증
4. 원본을 `backup_original_<날짜시간>` 폴더에 백업 (폴더 구조 그대로 보존)
5. **임시 파일**에 패치 적용 — 대상 파일에 직접 쓰지 않습니다
6. 임시 결과의 크기와 SHA-256 검증
7. **검증을 통과한 결과만** 실제 파일로 교체
8. 원래 수정시각 복원

> 검증에 실패하면 게임 파일을 건드리지 않고 중단합니다.
> 실패했다고 원본을 삭제하거나 게임 폴더를 지우지 않습니다.

> 스크립트는 RPCS3의 PPU·SPU·셰이더 캐시, 세이브 데이터를 건드리지 않습니다.
> 화면이 정상적으로 나오지 않을 때만 RPCS3의 `Remove SPU Cache`를 쓰세요.

## 4. 설치 확인

```powershell
.\verify_xdelta.ps1 -TargetDir "C:\RPCS3\games\BLJS10081\PS3_GAME\USRDIR"
```

152개 파일이 모두 `한국어 패치 적용됨`으로 나오면 정상입니다.

## 5. 되돌리기

```powershell
.\restore_xdelta_backup.ps1 -TargetDir "C:\RPCS3\games\BLJS10081\PS3_GAME\USRDIR" -BackupDir ".\backup_original_20260826_120000"
```

백업 폴더는 `install_xdelta.ps1` 실행 시 만들어진 `backup_original_<날짜시간>` 폴더입니다.

> **게임 폴더를 통째로 지우지 마세요.** 백업 복구만으로 충분합니다.

## 오류 제보

[Issues](https://github.com/kimjh-eclipse/acer-korean/issues)에
다음을 함께 올려 주시면 확인이 빠릅니다.

1. 화면 캡처
2. 그 화면까지 들어간 경로 (어떤 미션·메뉴를 거쳤는지)
3. 사용한 패치 버전
4. `verify_xdelta.ps1` 실행 결과
