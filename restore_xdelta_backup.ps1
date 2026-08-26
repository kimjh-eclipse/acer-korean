<#
  install_xdelta.ps1이 만든 백업 폴더에서 원본 파일을 복원합니다.

  사용법:
    .\restore_xdelta_backup.ps1 -TargetDir "<...\PS3_GAME\USRDIR>" -BackupDir "<backup_original_YYYYMMDD_HHMMSS 경로>"
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$TargetDir,

    [Parameter(Mandatory = $true)]
    [string]$BackupDir
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)

function Write-Step($m) { Write-Host "[*] $m" -ForegroundColor Cyan }
function Write-Ok($m)   { Write-Host "[OK] $m" -ForegroundColor Green }
function Fail($m) { Write-Host "[실패] $m" -ForegroundColor Red; exit 1 }

$rp = Get-Process -Name 'rpcs3' -ErrorAction SilentlyContinue
if ($rp) { Fail "RPCS3가 실행 중입니다 (PID $($rp.Id -join ', ')). 종료 후 다시 실행하세요." }

if (-not (Test-Path -LiteralPath $TargetDir -PathType Container)) { Fail "대상 폴더가 없습니다: $TargetDir" }
if (-not (Test-Path -LiteralPath $BackupDir -PathType Container)) { Fail "백업 폴더가 없습니다: $BackupDir" }

$target = (Resolve-Path -LiteralPath $TargetDir).Path
$backup = (Resolve-Path -LiteralPath $BackupDir).Path

$files = Get-ChildItem -LiteralPath $backup -Recurse -File
if ($files.Count -eq 0) { Fail "백업 폴더에 파일이 없습니다: $backup" }

Write-Step "복원 대상 $($files.Count)개 파일 확인"
foreach ($f in $files) {
    $rel = $f.FullName.Substring($backup.Length).TrimStart('\')
    $dst = Join-Path $target $rel
    if (-not (Test-Path -LiteralPath (Split-Path -Parent $dst))) {
        Fail "복원 대상 폴더가 없습니다: $(Split-Path -Parent $dst) (원본 게임 폴더 구조와 다릅니다)"
    }
}

Write-Step '원본 파일 복원 중'
foreach ($f in $files) {
    $rel = $f.FullName.Substring($backup.Length).TrimStart('\')
    $dst = Join-Path $target $rel
    Copy-Item -LiteralPath $f.FullName -Destination $dst -Force
    Write-Host "    $rel 복원 완료"
}

Write-Ok "총 $($files.Count)개 파일을 원본으로 복원했습니다."
