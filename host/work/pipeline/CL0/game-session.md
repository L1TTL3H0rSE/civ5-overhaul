# CL0 — separate Fable / Astra original-client measurement

**NOT RUN.** This document is a procedure, not evidence of a game launch or installation.
CL0 built neither client fork. Only Fable installs/restores the candidate; only Astra runs
the game in the separately assigned session. Keep the original launcher's configuration.
Read mandate §9a, A1/A2 status and the applicable Computer Use skill before acting.
Do not start an x86 host alongside the game. Wait for other x86 sessions; never kill them.

The candidate is `C:\Dev\_Personal\_Mods\civ5-cl0\host\out\cl0\CvGameCore_Expansion2.dll`.
Its SHA256 and immutable input receipt are in `host/work/cl0/build-manifest.json` and
`stand/evidence/cl0-client-surface.json`. The report build ID is
`cl0-fc377593-20261009-r2`. It is **V2 + unit-name lifetime fix + measurement patch**,
I386 / LLVM19 Release / 43 civilizations. `host/vp_callsurface.patch` is an additional
measurement-only patch, **not a tenth production/install patch**. The nine-patch order is unchanged.

## 1. Fable: install with the game closed

Run from PowerShell. The first block defines shared paths and the gate: **both Fable and
Astra run this setup in their own shell**. The second block installs and is Fable-only;
CL0 did not execute it. Preserve an existing `.bak`; use a distinct CL0 backup.

```powershell
$ErrorActionPreference = 'Stop'
$repo = 'C:\Dev\_Personal\_Mods\civ5-cl0'
$docs = "C:\Users\Maks\Documents\My Games\Sid Meier's Civilization 5"
$game = "Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V"
$session = Join-Path $repo 'host\work\pipeline\CL0\game-session'
$installed = Join-Path $docs 'MODS\(1) Community Patch\CvGameCore_Expansion2.dll'
$candidate = Join-Path $repo 'host\out\cl0\CvGameCore_Expansion2.dll'
$hashesPath = Join-Path $repo 'mods\hashes.json'
Set-Location -LiteralPath $repo
function Assert-Closed {
    $busy = @(Get-Process | Where-Object { $_.ProcessName -like 'CivilizationV*' -or $_.ProcessName -in @('civ5host','civ5-runtime') })
    if ($busy.Count) { throw "Wait for these processes; do not kill: $($busy.Id -join ', ')" }
    python -c "from stand.pipeline import engines_running; b=engines_running(); assert not b,b"
    if ($LASTEXITCODE) { throw 'Pipeline engine gate failed' }
}
```

Fable-only installation:

```powershell
Assert-Closed
if (Test-Path -LiteralPath $session) { throw 'Session directory exists; preserve it and stop for reconciliation' }
New-Item -ItemType Directory -Path $session | Out-Null
$build = Get-Content -LiteralPath (Join-Path $repo 'host\work\cl0\build-manifest.json') -Raw | ConvertFrom-Json
$expected = $build.dll.sha256
if ((Get-FileHash -LiteralPath $candidate -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected) { throw 'Candidate hash mismatch' }
$before = (Get-FileHash -LiteralPath $installed -Algorithm SHA256).Hash.ToLowerInvariant()
$backup = "$installed.bak-cl0-$($before.Substring(0,8))"
if (Test-Path -LiteralPath $backup) {
    if ((Get-FileHash -LiteralPath $backup -Algorithm SHA256).Hash.ToLowerInvariant() -ne $before) { throw 'Existing backup differs' }
} else {
    Copy-Item -LiteralPath $installed -Destination $backup
}
if ((Get-FileHash -LiteralPath $backup -Algorithm SHA256).Hash.ToLowerInvariant() -ne $before) { throw 'Backup hash mismatch' }
$hashes = @(Get-Content -LiteralPath $hashesPath -Raw | ConvertFrom-Json)
$dllRecord = @($hashes | Where-Object { $_.path -eq 'MODS/(1) Community Patch/CvGameCore_Expansion2.dll' })
if ($dllRecord.Count -ne 1) { throw 'Expected one installed-DLL record' }
if ($dllRecord[0].installed -ne $before) { throw 'Installed bytes and mods/hashes.json disagree; reconcile before installation' }
$receipt = [ordered]@{ before=$before; after=$expected; installed=$installed; backup=$backup; build_id='cl0-fc377593-20261009-r2'; previous_record=$dllRecord[0]; installed_utc=[DateTime]::UtcNow.ToString('o') }
$receipt | ConvertTo-Json -Depth 20 | Set-Content -LiteralPath (Join-Path $session 'install-receipt.json') -Encoding utf8
Assert-Closed
Copy-Item -LiteralPath $candidate -Destination $installed
if ((Get-FileHash -LiteralPath $installed -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected) { throw 'Installed hash mismatch; restore from verified backup with game closed' }
$dllRecord[0].installed = $expected
$dllRecord[0].source = 'CL0 measurement-only candidate; restore after Astra'
$dllRecord[0].installed_at = [DateTime]::UtcNow.ToString('o')
$dllRecord[0].installed_by = 'Fable, separate CL0 game-session task'
$dllRecord[0] | Add-Member -NotePropertyName cl0_backup -NotePropertyValue $backup -Force
$hashes | ConvertTo-Json -Depth 20 | Set-Content -LiteralPath $hashesPath -Encoding utf8
```

Record installation receipt and this `mods/hashes.json` change in Fable's status. A prior V3
installation may change `before`; restore the actual verified pre-session file, not a guessed
historical hash. Never overwrite another session's replacement during restoration.

## 2. Astra: start, load, and sample

Before launch, confirm Fable's installation receipt/hash, no existing `astra-cl0-20261009`
save, and the previously backed-up autosaves from A1/A2. Preserve the existing backups;
if newer owner autosaves exist, copy/hash those too before allowing the game to rotate them.
Do not edit the launcher, its ini, game settings, enabled mods, fonts, or any executable.

List candidate saves read-only and use the newest **confirmed Europe Giant / 20-major**
owner or `astra-*` save. Confirm map/player setup in the game's Load screen; filename and
timestamp alone do not establish the scenario. Copy the selected input before loading it:

```powershell
Get-ChildItem -LiteralPath (Join-Path $docs 'ModdedSaves\single') -Filter '*.Civ5Save' -Recurse |
    Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 25 FullName,Length,LastWriteTimeUtc
# Set this to the exact newest qualifying path observed above and confirmed in the Load UI.
$selected = 'FULL PATH OF THE CONFIRMED INPUT SAVE'
$saveCopy = Join-Path $session ([IO.Path]::GetFileName($selected))
Copy-Item -LiteralPath $selected -Destination $saveCopy
$sourceHash = (Get-FileHash -LiteralPath $selected -Algorithm SHA256).Hash.ToLowerInvariant()
if ((Get-FileHash -LiteralPath $saveCopy -Algorithm SHA256).Hash.ToLowerInvariant() -ne $sourceHash) { throw 'Save copy mismatch' }
@{ source=$selected; copy=$saveCopy; sha256=$sourceHash } | ConvertTo-Json |
    Set-Content -LiteralPath (Join-Path $session 'input-save.json') -Encoding utf8
```

Use Steam normally if it is not already open; do not log in or accept unrelated prompts.
Launch the owner's exact existing launcher, from the game's working directory:

```powershell
Assert-Closed
Start-Process -FilePath 'C:\Python313\pythonw.exe' -ArgumentList 'civ5_uiscale.pyw' -WorkingDirectory $game
```

The visible game is intentional here. Wait for `CivilizationV_DX11.exe` and capture its PID.
All UI actions use the Computer Use target-window procedure. At the **main menu before
loading the save**, run the first memory sample. Then Mods → Next, preserving the enabled
set, and load the selected modded save through the same modded game flow as A1/A2.
Take the second sample after loading finishes, before the first End Turn.

```powershell
$gamePid = @(Get-Process CivilizationV_DX11).Id
if (@($gamePid).Count -ne 1) { throw 'Expected exactly one game process' }
function Sample-CL0([string]$point) {
    python host/client_memmap.py $gamePid --out (Join-Path $session "memory-$point.json") 2> (Join-Path $session "memory-$point.txt")
    if ($LASTEXITCODE) { throw "Memory sample failed at $point; preserve failure and retry to a new filename" }
}
Sample-CL0 'menu'
# After the selected save is fully loaded, before any End Turn:
Sample-CL0 'loaded'
# After completed End Turn presses 1, 5, and 10, respectively:
Sample-CL0 'turn-01'
Sample-CL0 'turn-05'
Sample-CL0 'turn-10'
```

These five sample calls happen at their named UI points, **not consecutively**. Record the
absolute loaded game turn `T`, the absolute turn displayed at each point, timestamps, and
screenshots. Number the ten completed End Turn rounds **relative to this loaded save**;
the DLL reports absolute `game_turn` plus `turn_end_sequence` 1..10. Resolve required
research/production/promotion/event/diplomacy/unit-order choices normally, with any legal
choices. Dismiss mandatory dialogs and continue until ten complete rounds have finished.
Do not start a second game in this process. Note screen-open time/menus used because Lua
and getter counts depend on UI activity and frame rate, not only on the turn number.

After turn 10, save through the game under the **new exact name `astra-cl0-20261009`**.
If an overwrite prompt appears, cancel and mark the session blocked; do not overwrite.
Exit normally using Exit to Windows → Yes. Wait for the launcher to record the exit code
and for all `CivilizationV*.exe` processes to disappear. Do not terminate the game.

## 3. Astra: preserve and check the reports

After exit, copy the following files before another game can rotate logs:

- `$docs\Logs\cl0-fc377593-20261009-r2-pid-<PID>-snapshot-*-turn-*-turn_end.json` and `.txt`;
- `$docs\Logs\cl0-fc377593-20261009-r2-pid-<PID>-snapshot-*-turn-*-shutdown.json` and `.txt`;
- `CustomMods.log`, `Lua.log`, `xml.log` (if present) from that same Logs directory;
- `$game\civ5_uiscale.log`, including all memory lines and the normal exit line;
- the five `memory-*.json`/`.txt` pairs already written in the session directory;
- a copy of `ModdedSaves\single\astra-cl0-20261009.Civ5Save`, with source and copy SHA256;
- screenshots, absolute-turn notes, input-save receipt and installation receipt.

The game log manager places CL0 files in the same directory as `CustomMods.log`, without
requiring an ini change. Under the headless host it places them **directly inside `--out`**
(next to `result.json` and `CustomMods.log`), not in the owner's My Games directory.

```powershell
Assert-Closed
$inputReceipt = Get-Content -LiteralPath (Join-Path $session 'input-save.json') -Raw | ConvertFrom-Json
if ((Get-FileHash -LiteralPath $inputReceipt.source -Algorithm SHA256).Hash.ToLowerInvariant() -ne $inputReceipt.sha256) { throw 'Input save changed during the session; preserve evidence and mark FAIL' }
if ((Get-FileHash -LiteralPath $inputReceipt.copy -Algorithm SHA256).Hash.ToLowerInvariant() -ne $inputReceipt.sha256) { throw 'Input save evidence copy changed' }
$reports = Join-Path $session 'reports'
New-Item -ItemType Directory -Path $reports | Out-Null
$reportFiles = @(Get-ChildItem -LiteralPath (Join-Path $docs 'Logs') -Filter "cl0-fc377593-20261009-r2-pid-$gamePid-*" -File)
if (!$reportFiles.Count) { throw 'FAIL: no CL0 reports in the game Logs directory' }
$reportFiles | Copy-Item -Destination $reports
foreach ($name in @('CustomMods.log','Lua.log','xml.log')) {
    $path = Join-Path $docs "Logs\$name"
    if (Test-Path -LiteralPath $path) { Copy-Item -LiteralPath $path -Destination $session }
}
Copy-Item -LiteralPath (Join-Path $game 'civ5_uiscale.log') -Destination $session
Select-String -LiteralPath (Join-Path $session 'civ5_uiscale.log') -Pattern 'private .*address space|game exited' |
    Set-Content -LiteralPath (Join-Path $session 'launcher-memory-lines.txt') -Encoding utf8
$newSave = Join-Path $docs 'ModdedSaves\single\astra-cl0-20261009.Civ5Save'
Copy-Item -LiteralPath $newSave -Destination $session
$newHash = (Get-FileHash -LiteralPath $newSave -Algorithm SHA256).Hash.ToLowerInvariant()
if ((Get-FileHash -LiteralPath (Join-Path $session 'astra-cl0-20261009.Civ5Save') -Algorithm SHA256).Hash.ToLowerInvariant() -ne $newHash) { throw 'Saved copy hash mismatch' }
@{ source=$newSave; sha256=$newHash } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $session 'output-save.json') -Encoding utf8
python -c "from pathlib import Path; from host.cl0_probe import surface,write; p=Path(r'host/work/pipeline/CL0/game-session'); write(p/'client-surface.json',surface(p/'reports',10))"
if ($LASTEXITCODE) { throw 'FAIL: CL0 report validation failed' }
python -c "import json; from pathlib import Path; p=Path(r'host/work/pipeline/CL0/game-session'); names=('menu','loaded','turn-01','turn-05','turn-10'); rows=[json.loads((p/('memory-'+n+'.json')).read_text()) for n in names]; assert all(r['status']=='PASS' and r['target_bits']==32 and sum(r['bytes'].values())==r['range']['bytes'] for r in rows); assert len({(r['pid'],r['process_created_filetime']) for r in rows})==1; print('five complete memory samples: PASS')"
if ($LASTEXITCODE) { throw 'FAIL: incomplete or mixed-process memory samples' }
Get-ChildItem -LiteralPath $session -Recurse -File | Get-FileHash -Algorithm SHA256 |
    Select-Object Path,Hash | ConvertTo-Json -Depth 3 | Set-Content -LiteralPath (Join-Path $session 'artifact-hashes.json') -Encoding utf8
```

PASS requires: matching installed DLL/hash/build ID; no instrumentation report errors;
JSON **and text** report pairs exist; nonzero C++ external, Lua and export counts;
ten distinct `turn_end_sequence` markers 1..10 and matching absolute turns `T+1..T+10`;
shutdown report; five complete same-process memory samples at the actual named points;
launcher memory lines and normal exit `0x0`; new save and verified copied hashes; intact
input save; Fable's completed restoration receipt. A file being present is not a semantic
PASS. Missing markers, stale/mixed PIDs, invalid JSON, failed reads, crash or no shutdown
remain FAIL/NOT RUN as applicable. Preserve failures; do not repair counts or merge runs.

For the exact observed client-minus-host set, use `family/name` keys and **external_count
for C++/export**, **count for Lua**. Subtract `headless_surface.exercised_entries` in
`stand/evidence/cl0-client-surface.json` from `client-surface.json.exercised_entries`.
Keep both raw lists and count deltas. This is exactly the extra set observed in these two
runs; it is not proof that unvisited UI, diplomacy, multiplayer or late-game APIs are unnecessary.

## 4. Fable: restore with the game closed

Restoration is required even if the measurement failed. First preserve all reports and
confirm the game has exited. Re-read the installation receipt; do not assume V2 is still
the desired pre-session version. In a fresh shell, run the shared setup block again (not
the installation block). Do not delete the CL0 evidence or backup.

```powershell
Assert-Closed
$receipt = Get-Content -LiteralPath (Join-Path $session 'install-receipt.json') -Raw | ConvertFrom-Json
if ((Get-FileHash -LiteralPath $receipt.installed -Algorithm SHA256).Hash.ToLowerInvariant() -ne $receipt.after) { throw 'Installed DLL changed since CL0; reconcile instead of overwriting another installation' }
if ((Get-FileHash -LiteralPath $receipt.backup -Algorithm SHA256).Hash.ToLowerInvariant() -ne $receipt.before) { throw 'Backup mismatch; do not restore unverified bytes' }
Copy-Item -LiteralPath $receipt.backup -Destination $receipt.installed
if ((Get-FileHash -LiteralPath $receipt.installed -Algorithm SHA256).Hash.ToLowerInvariant() -ne $receipt.before) { throw 'Restore hash mismatch' }
$hashes = @(Get-Content -LiteralPath $hashesPath -Raw | ConvertFrom-Json)
for ($i=0; $i -lt $hashes.Count; $i++) {
    if ($hashes[$i].path -eq 'MODS/(1) Community Patch/CvGameCore_Expansion2.dll') { $hashes[$i] = $receipt.previous_record }
}
$hashes | ConvertTo-Json -Depth 20 | Set-Content -LiteralPath $hashesPath -Encoding utf8
@{ restored_sha256=$receipt.before; backup=$receipt.backup; utc=[DateTime]::UtcNow.ToString('o') } |
    ConvertTo-Json | Set-Content -LiteralPath (Join-Path $session 'restore-receipt.json') -Encoding utf8
```

Fable records the local commit/installation/restoration receipts; Astra records the actual
playlog and per-point memory/surface evidence. Only then replace CL0's real-game `NOT RUN`
fields and revisit the fork decision. No push, merge, new client, proxy DLL, exe patch,
injection, CEG work, provider use, or downloads are part of this procedure.
