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

# Showcase world builder pack (tools/showcase_bp) -> development_behavior_packs/MiniBlocks_Showcase_BP
$showSrc = Join-Path $repo 'tools\showcase_bp'
if (Test-Path $showSrc) {
  $showDst = Join-Path (Join-Path $mojang 'development_behavior_packs') 'MiniBlocks_Showcase_BP'
  if (Test-Path $showDst) { Remove-Item $showDst -Recurse -Force }
  Copy-Item $showSrc $showDst -Recurse
  $icon = Join-Path $repo 'behavior_pack\pack_icon.png'
  if (Test-Path $icon) { Copy-Item $icon (Join-Path $showDst 'pack_icon.png') }
  Write-Host "Synced tools\showcase_bp -> $showDst"
}

# Keep existing world pack lists aligned with the current manifest version
$bpMan = Get-Content (Join-Path $repo 'behavior_pack\manifest.json') -Raw | ConvertFrom-Json
$rpMan = Get-Content (Join-Path $repo 'resource_pack\manifest.json') -Raw | ConvertFrom-Json
$verMap = @{
  $bpMan.header.uuid = $bpMan.header.version
  $rpMan.header.uuid = $rpMan.header.version
}
$showMan = Join-Path $repo 'tools\showcase_bp\manifest.json'
if (Test-Path $showMan) {
  $sm = Get-Content $showMan -Raw | ConvertFrom-Json
  $verMap[$sm.header.uuid] = $sm.header.version
}
$usersRoot = Join-Path $env:APPDATA 'Minecraft Bedrock\Users'
if (Test-Path $usersRoot) {
  Get-ChildItem $usersRoot -Directory -ErrorAction SilentlyContinue | ForEach-Object {
    $packFiles = @()
    $grp = Join-Path $_.FullName 'games\com.mojang\minecraftpe\global_resource_packs.json'
    if (Test-Path $grp) { $packFiles += $grp }
    $worldsDir = Join-Path $_.FullName 'games\com.mojang\minecraftWorlds'
    if (Test-Path $worldsDir) {
      Get-ChildItem $worldsDir -Directory -ErrorAction SilentlyContinue | ForEach-Object {
        foreach ($fn in @('world_behavior_packs.json', 'world_resource_packs.json')) {
          $wf = Join-Path $_.FullName $fn
          if (Test-Path $wf) { $packFiles += $wf }
        }
      }
    }
    foreach ($wf in $packFiles) {
      $raw = Get-Content $wf -Raw
      $arr = $raw | ConvertFrom-Json
      $changed = $false
      foreach ($entry in $arr) {
        if ($verMap.ContainsKey($entry.pack_id)) {
          $targetVer = $verMap[$entry.pack_id]
          if (($entry.version -join '.') -ne ($targetVer -join '.')) {
            $entry.version = $targetVer
            $changed = $true
          }
        }
      }
      if ($changed) {
        $json = ConvertTo-Json -InputObject @($arr) -Depth 5
        [System.IO.File]::WriteAllText($wf, $json, [System.Text.UTF8Encoding]::new($false))
        Write-Host "Updated version in $wf -> v$($bpMan.header.version -join '.')"
      }
    }
  }
}
Write-Host "Done! Leave and re-enter your world to reload MiniBlocks_Dev v$($bpMan.header.version -join '.')."
