<#
  현재 USRDIR 상태를 manifest.json과 비교해 패치 적용 여부/무결성을 점검합니다.
  파일을 수정하지 않는 읽기 전용 스크립트입니다.

  사용법:
    .\verify_xdelta.ps1 -TargetDir "<...\PS3_GAME\USRDIR>"
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$TargetDir,
    [string]$ManifestPath
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)

$ScriptRoot = $PSScriptRoot
if ([string]::IsNullOrEmpty($ScriptRoot)) { $ScriptRoot = (Get-Location).Path }
if ([string]::IsNullOrEmpty($ManifestPath)) { $ManifestPath = Join-Path $ScriptRoot 'manifest.json' }

if (-not (Test-Path -LiteralPath $TargetDir -PathType Container)) { Write-Host "[실패] 대상 폴더가 없습니다: $TargetDir" -ForegroundColor Red; exit 1 }
if (-not (Test-Path -LiteralPath $ManifestPath -PathType Leaf)) { Write-Host "[실패] manifest.json 이 없습니다: $ManifestPath" -ForegroundColor Red; exit 1 }

$full = (Resolve-Path -LiteralPath $TargetDir).Path
$manifest = Get-Content -LiteralPath $ManifestPath -Raw -Encoding UTF8 | ConvertFrom-Json

$patched = 0
$original = 0
$mismatch = 0
$missing = 0

foreach ($item in $manifest) {
    $rel = $item.path -replace '/', '\'
    $f = Join-Path $full $rel
    if (-not (Test-Path -LiteralPath $f -PathType Leaf)) {
        Write-Host ("  {0,-30} 파일 없음" -f $rel) -ForegroundColor Red
        $missing++
        continue
    }
    $size = (Get-Item -LiteralPath $f).Length
    $h = (Get-FileHash -LiteralPath $f -Algorithm SHA256).Hash
    if ($size -eq $item.target_size -and $h -eq $item.target_sha256) {
        Write-Host ("  {0,-30} 한국어 패치 적용됨" -f $rel) -ForegroundColor Green
        $patched++
    } elseif ($size -eq $item.source_size -and $h -eq $item.source_sha256) {
        Write-Host ("  {0,-30} 원본(미패치)" -f $rel) -ForegroundColor Yellow
        $original++
    } else {
        Write-Host ("  {0,-30} 알 수 없는 상태 (크기 {1}, 해시 {2})" -f $rel, $size, $h.Substring(0,12)) -ForegroundColor Red
        $mismatch++
    }
}

Write-Host ''
Write-Host "패치 적용: $patched / 원본: $original / 불일치: $mismatch / 없음: $missing (총 $($manifest.Count))"

if ($mismatch -gt 0 -or $missing -gt 0) {
    Write-Host '[!] 일부 파일이 원본도 패치본도 아닙니다. 다른 버전의 패치가 섞여 있거나 파일이 손상되었을 수 있습니다.' -ForegroundColor Yellow
    exit 1
} elseif ($patched -eq $manifest.Count) {
    Write-Host '[OK] 모든 파일에 한국어 패치가 정상 적용되어 있습니다.' -ForegroundColor Green
} elseif ($original -eq $manifest.Count) {
    Write-Host '[OK] 모든 파일이 원본 상태입니다 (패치 미적용).' -ForegroundColor Cyan
} else {
    Write-Host '[!] 일부만 패치되어 있습니다. install_xdelta.ps1을 다시 실행하기 전에 원인을 확인하세요.' -ForegroundColor Yellow
}
