<#
  Another Century's Episode R (BLJS10081) 한국어 패치 설치 스크립트

  - manifest.json에 등록된 각 파일을 검증한 뒤 백업하고, xdelta 패치를 적용합니다.
  - 임시 파일에 적용해 해시를 검증한 뒤에만 실제 파일을 교체합니다.
  - RPCS3 캐시는 자동으로 삭제하거나 이동하지 않습니다.
  - 실패해도 원본이나 게임 폴더를 절대 삭제하지 않습니다.

  사용법:
    .\install_xdelta.ps1 -TargetDir "<...\PS3_GAME\USRDIR>"
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$TargetDir,

    [string]$XdeltaPath,
    [string]$PatchDir,
    [string]$ManifestPath,
    # 백업은 게임 데이터 폴더 밖(기본값: 이 스크립트 위치)에 만듭니다.
    [string]$BackupRoot,
    [switch]$SkipBackup
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)

$ScriptRoot = $PSScriptRoot
if ([string]::IsNullOrEmpty($ScriptRoot)) { $ScriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path }
if ([string]::IsNullOrEmpty($ScriptRoot)) { $ScriptRoot = (Get-Location).Path }

if ([string]::IsNullOrEmpty($XdeltaPath))    { $XdeltaPath    = Join-Path $ScriptRoot 'xdelta.exe' }
if ([string]::IsNullOrEmpty($PatchDir))      { $PatchDir      = Join-Path $ScriptRoot 'patches' }
if ([string]::IsNullOrEmpty($ManifestPath))  { $ManifestPath  = Join-Path $ScriptRoot 'manifest.json' }
if ([string]::IsNullOrEmpty($BackupRoot))    { $BackupRoot    = $ScriptRoot }

function Write-Step($m) { Write-Host "[*] $m" -ForegroundColor Cyan }
function Write-Ok($m)   { Write-Host "[OK] $m" -ForegroundColor Green }
function Fail($m) {
    Write-Host "[실패] $m" -ForegroundColor Red
    Write-Host ""
    Write-Host "게임 파일은 변경되지 않았거나, 백업 폴더에 원본이 남아 있습니다." -ForegroundColor Yellow
    Write-Host "복구가 필요하면 restore_xdelta_backup.ps1 을 사용하세요." -ForegroundColor Yellow
    exit 1
}

# ---------------------------------------------------------------- 1. RPCS3 확인
Write-Step 'RPCS3 실행 여부 확인'
$rp = Get-Process -Name 'rpcs3' -ErrorAction SilentlyContinue
if ($rp) {
    Fail "RPCS3가 실행 중입니다 (PID $($rp.Id -join ', ')). 완전히 종료한 뒤 다시 실행하세요."
}
Write-Ok 'RPCS3 종료 상태'

# ---------------------------------------------------------------- 2. 경로/manifest 확인
Write-Step '대상 경로 및 manifest 확인'
if (-not (Test-Path -LiteralPath $TargetDir -PathType Container)) {
    Fail "대상 폴더가 없습니다: $TargetDir"
}
$full = (Resolve-Path -LiteralPath $TargetDir).Path
$isUsrdir = (Split-Path -Leaf $full) -eq 'USRDIR'
if (-not $isUsrdir) {
    Write-Host "[!] 경고: 폴더 이름이 USRDIR이 아닙니다 ($full)." -ForegroundColor Yellow
    Write-Host "    올바른 대상: ...\PS3_GAME\USRDIR" -ForegroundColor Yellow
}
if (-not (Test-Path -LiteralPath $XdeltaPath -PathType Leaf)) { Fail "xdelta.exe 를 찾을 수 없습니다: $XdeltaPath" }
if (-not (Test-Path -LiteralPath $ManifestPath -PathType Leaf)) { Fail "manifest.json 을 찾을 수 없습니다: $ManifestPath" }
$manifest = Get-Content -LiteralPath $ManifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
foreach ($item in $manifest) {
    $pf = Join-Path $PatchDir ($item.path -replace '/', '\')
    $pf = "$pf.xdelta"
    if (-not (Test-Path -LiteralPath $pf -PathType Leaf)) { Fail "패치 파일이 없습니다: $pf" }
}
Write-Ok ("대상: $full ({0}개 파일 예정)" -f $manifest.Count)

# ---------------------------------------------------------------- 3. 원본 검증
Write-Step '원본 파일 크기 / SHA-256 검증'
foreach ($item in $manifest) {
    $rel = $item.path -replace '/', '\'
    $f = Join-Path $full $rel
    if (-not (Test-Path -LiteralPath $f -PathType Leaf)) { Fail "파일이 없습니다: $f" }
    $size = (Get-Item -LiteralPath $f).Length
    if ($size -ne $item.source_size) {
        Fail "$rel 크기 불일치. 기대 $($item.source_size), 실제 $size"
    }
    $h = (Get-FileHash -LiteralPath $f -Algorithm SHA256).Hash
    if ($h -eq $item.target_sha256) {
        Fail "$rel 은 이미 이 버전의 한국어 패치가 적용된 파일입니다. 먼저 원본으로 복원한 뒤 실행하세요."
    }
    if ($h -ne $item.source_sha256) {
        Fail "$rel 원본 해시가 다릅니다.`n  기대: $($item.source_sha256)`n  실제: $h`n  일본판 BLJS10081 원본이 맞는지, 다른 버전 패치가 적용돼 있지 않은지 확인하세요."
    }
    Write-Host ("    {0,-30} OK" -f $rel)
}
Write-Ok '원본 전체 확인 완료'

# ---------------------------------------------------------------- 4. 백업
$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$backupDir = Join-Path $BackupRoot "backup_original_$stamp"
if ($SkipBackup) {
    Write-Host '[!] -SkipBackup 지정됨. 백업을 건너뜁니다.' -ForegroundColor Yellow
} else {
    Write-Step "원본 백업 -> $backupDir"
    foreach ($item in $manifest) {
        $rel = $item.path -replace '/', '\'
        $dst = Join-Path $backupDir $rel
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dst) | Out-Null
        Copy-Item -LiteralPath (Join-Path $full $rel) -Destination $dst -Force
    }
    Write-Ok "백업 완료 ($($manifest.Count)개 파일)"
}

# ---------------------------------------------------------------- 5~8. 패치 적용
$tempDir = Join-Path $full "_patch_tmp_$stamp"
New-Item -ItemType Directory -Force -Path $tempDir | Out-Null

try {
    $n = 0
    foreach ($item in $manifest) {
        $n++
        $rel  = $item.path -replace '/', '\'
        $src  = Join-Path $full $rel
        $pf   = Join-Path $PatchDir "$rel.xdelta"
        $tmp  = Join-Path $tempDir "patch_$n.tmp"

        Write-Step ("[{0}/{1}] {2} 패치 적용" -f $n, $manifest.Count, $rel)
        & $XdeltaPath -d -f -s $src $pf $tmp
        if ($LASTEXITCODE -ne 0) { Fail "$rel xdelta 적용 실패 (exit $LASTEXITCODE)" }

        $ti = Get-Item -LiteralPath $tmp
        if ($ti.Length -ne $item.target_size) {
            Fail "$rel 결과 크기 불일치. 기대 $($item.target_size), 실제 $($ti.Length)"
        }
        $th = (Get-FileHash -LiteralPath $tmp -Algorithm SHA256).Hash
        if ($th -ne $item.target_sha256) {
            Fail "$rel 결과 해시 불일치.`n  기대: $($item.target_sha256)`n  실제: $th"
        }

        # 검증된 결과만 교체
        Move-Item -LiteralPath $tmp -Destination $src -Force

        # 수정시각 복원 — 달라지면 로딩 문제가 생길 수 있습니다.
        $mt = [datetime]::Parse($item.target_mtime_utc, [Globalization.CultureInfo]::InvariantCulture, [Globalization.DateTimeStyles]::AdjustToUniversal -bor [Globalization.DateTimeStyles]::AssumeUniversal)
        (Get-Item -LiteralPath $src).LastWriteTimeUtc = $mt
        Write-Ok "$rel 교체 완료"
    }
}
finally {
    if (Test-Path -LiteralPath $tempDir) {
        Remove-Item -LiteralPath $tempDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}

# ---------------------------------------------------------------- 9. 캐시 안내
Write-Step 'RPCS3 캐시'
Write-Host '    이 스크립트는 RPCS3의 셰이더/PPU/SPU 캐시를 변경하지 않습니다.'
Write-Host '    화면이 하얗게 보이거나 이전 텍스트가 남아 보이면 dev_hdd1\caches 를 비우고 다시 실행하세요.' -ForegroundColor Yellow

# ---------------------------------------------------------------- 10. 최종 출력
Write-Host ''
Write-Host '=== 설치 완료 ===' -ForegroundColor Green
Write-Host ("총 {0}개 파일이 한국어 버전으로 교체되었습니다." -f $manifest.Count)
Write-Host ''
if (-not $SkipBackup) {
    Write-Host "원본 백업 위치: $backupDir" -ForegroundColor Yellow
    Write-Host '문제가 생기면 restore_xdelta_backup.ps1 로 원상복구할 수 있습니다.' -ForegroundColor Yellow
}
