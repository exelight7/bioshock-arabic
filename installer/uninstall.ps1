# Uninstall:  powershell -ExecutionPolicy Bypass -File uninstall.ps1 "C:\Path\To\Game"
param([Parameter(Mandatory=$true)][string]$Game)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$m = Get-Content -Raw -Encoding UTF8 (Join-Path $here 'manifest.json') | ConvertFrom-Json
$bk = Join-Path $Game '_arabic_patch_backup'
foreach ($p in $m.files.PSObject.Properties) {
  $rel = $p.Name; $e = $p.Value; $dst = Join-Path $Game $rel; $b = Join-Path $bk $rel
  if ($e.original -and (Test-Path -LiteralPath $b)) { Copy-Item -LiteralPath $b -Destination $dst -Force }
  elseif (-not $e.original -and (Test-Path -LiteralPath $dst)) { Remove-Item -LiteralPath $dst }
}
Write-Host "Restored. You can delete $bk"
