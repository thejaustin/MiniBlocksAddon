# Copies the add-on source packs into Minecraft Bedrock's development pack folders on Windows.
# Run from anywhere:  powershell -ExecutionPolicy Bypass -File .\tools\install-dev.ps1
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot

$candidates = @(
  (Join-Path $env:APPDATA 'Minecraft Bedrock\Users\Shared\games\com.mojang'),
  (Join-Path $env:LOCALAPPDATA 'Packages\Microsoft.MinecraftUWP_8wekyb3d8bbwe\LocalState\games\com.mojang')
)
$mojang = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $mojang) {
  throw "Couldn't find com.mojang. Launch Minecraft once, then retry. Looked in:`n$($candidates -join "`n")"
}
Write-Host "Minecraft data: $mojang"

foreach ($p in @(@('behavior_pack', 'development_behavior_packs'), @('resource_pack', 'development_resource_packs'))) {
  $src = Join-Path $repo $p[0]
  $dst = Join-Path (Join-Path $mojang $p[1]) 'MiniBlocks_Dev'
  if (-not (Test-Path $src)) { throw "Missing $src" }
  if (Test-Path $dst) { Remove-Item $dst -Recurse -Force }
  New-Item -ItemType Directory -Force -Path (Split-Path $dst) | Out-Null
  Copy-Item $src $dst -Recurse
  Write-Host "Synced $($p[0]) -> $dst"
}
Write-Host "Done! Leave and re-enter your world to reload MiniBlocks_Dev."
