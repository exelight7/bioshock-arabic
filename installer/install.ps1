# Install: right-click > Run with PowerShell, or:  powershell -ExecutionPolicy Bypass -File install.ps1 "C:\Path\To\Game"
param([Parameter(Mandatory=$true)][string]$Game, [switch]$Force)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$m = Get-Content -Raw -Encoding UTF8 (Join-Path $here 'manifest.json') | ConvertFrom-Json
$bad = @()
foreach ($p in $m.files.PSObject.Properties) {
  $rel = $p.Name; $e = $p.Value; $dst = Join-Path $Game $rel
  if ($e.original) {
    if (-not (Test-Path -LiteralPath $dst)) { $bad += "$rel (missing)"; continue }
    $h = (Get-FileHash -Algorithm SHA256 -LiteralPath $dst).Hash.ToLower()
    if ($h -ne $e.original -and $h -ne $e.patched) { $bad += $rel }
  }
}
if ($bad.Count -gt 0 -and -not $Force) { Write-Host "Game version differs:"; $bad | Select-Object -First 20 | ForEach-Object { Write-Host "  $_" }; exit 1 }
$bk = Join-Path $Game '_arabic_patch_backup'
foreach ($p in $m.files.PSObject.Properties) {
  $rel = $p.Name; $e = $p.Value; $dst = Join-Path $Game $rel; $b = Join-Path $bk $rel
  if ($e.original -and (Test-Path -LiteralPath $dst) -and -not (Test-Path -LiteralPath $b) -and (Get-FileHash -Algorithm SHA256 -LiteralPath $dst).Hash.ToLower() -ne $e.patched) {
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $b) | Out-Null
    Copy-Item -LiteralPath $dst -Destination $b
  }
  New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dst) | Out-Null
  Copy-Item -LiteralPath (Join-Path (Join-Path $here 'files') $rel) -Destination $dst -Force
  if ((Get-FileHash -Algorithm SHA256 -LiteralPath $dst).Hash.ToLower() -ne $e.patched) { Write-Host "verify failed: $rel"; exit 1 }
}
Write-Host "Installed. Backup: $bk"
