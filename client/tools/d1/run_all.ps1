# D1: run the differential experiments sequentially (each 3 repeats, gated/waiting inside exp.py).
param([string]$Root = 'E:\civ5-d1-20261017\d1\exp', [string[]]$Only = @(), [int]$Repeats = 3)
$d1 = $PSScriptRoot
$rt = 'E:\civ5-d1-20261017\wt\client\out\rt'  # no reparse points: database.cpp requireOutputPath; cwd = D1_CWD
$env:D1_CWD = 'E:\civ5-d1-20261017\wt'  # holds a copy of client\spec and the real client\out
$game = "Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V"
$mods = "C:\Users\Maks\Documents\My Games\Sid Meier's Civilization 5\MODS"
$py = (Get-Command python).Source
$exps = [ordered]@{
  'E5-clean'       = @($py, '-I', "$d1\d3d_probe.py", 'clean', '120')
  'E6-exitprocess' = @($py, '-I', "$d1\d3d_probe.py", 'exitprocess', '120')
  'E6-selfkill'    = @($py, '-I', "$d1\d3d_probe.py", 'selfkill', '120')
  'E6-killed'      = @($py, '-I', "$d1\d3d_probe.py", 'killed', '120')
  'E1-selftest'    = @("$rt\client.exe", '--self-test', '--profile', "$rt\c3c-profile.json", '--install', $game, '--mods', $mods)
  'E2-m1p2'        = @("$rt\client.exe", '--install', $game, '--mods', $mods, '--profile', "$rt\c3c-profile.json",
                       '--physical', '3834x2120', '--m1', '--screenshot', "$Root\e2-menu.png")
  'E3-host'        = @('powershell', '-NoProfile', '-File', "$d1\e3_host.ps1")
}
foreach ($k in $(if ($Only.Count) { $Only } else { $exps.Keys })) {
  & $py -I "$d1\exp.py" $k $Root $Repeats -- @($exps[$k])
}
