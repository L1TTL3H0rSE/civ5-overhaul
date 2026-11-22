# Parameterized once from reviewed tooltip-fixture preparation; no per-candidate script edits.
param([Parameter(Mandatory=$true)][string]$Manifest, [switch]$EnablePreparation)
$ErrorActionPreference = 'Stop'
if (-not $EnablePreparation) { throw 'Disabled plan: requires parent gate/resource admission and -EnablePreparation.' }
$delivery = Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$pythonPath = $delivery.python.path
$configurationRoot = Join-Path $delivery.run 'config'
$sourceRoot = $delivery.source
Set-Location -LiteralPath $sourceRoot
if ((git rev-parse HEAD) -ne $delivery.source_commit) { throw 'Wrong source commit' }
$sourcePlan = Get-Content -LiteralPath "$configurationRoot\prep-plan.json" -Raw | ConvertFrom-Json
if ($sourcePlan.source_inventory_sha256 -notmatch '^[0-9a-f]{64}$' -or 'approved_git_status' -notin $sourcePlan.PSObject.Properties.Name) { throw 'BLOCKED: final reviewed source inventory and exact git delta required' }
$expected = @($sourcePlan.approved_git_status)
if ((($expected | Sort-Object) -join "`n") -cne ((@(git status --porcelain --untracked-files=all) | Sort-Object) -join "`n")) { throw 'Unexpected source changes' }
$phaseRoot = 'D:\civ5-remote-20261101\play-cycle-20261101'
$playRoot = $delivery.play
$privateOut = Join-Path $playRoot 'out'
$saveRoot = $delivery.saves
$dataRoot = Split-Path -Parent $playRoot
if ((Test-Path -LiteralPath $dataRoot) -or (Test-Path -LiteralPath $privateOut) -or (Test-Path -LiteralPath $saveRoot)) { throw 'Fresh private output required; preserve existing paths' }
if (Get-Item -LiteralPath "$sourceRoot\client\out" -Force -ErrorAction SilentlyContinue) { throw 'New source output must be absent; preserve all previous junctions and targets' }
Get-ChildItem Env: | Where-Object { $_.Name -like 'CIV5_*' -or $_.Name -like 'FAKE_*' } | Remove-Item
$env:CIV5_PLAY_ROOT = $playRoot
$env:CIV5_PRIVATE_SAVES = $saveRoot
$env:CIV5_C5H_BUNDLE = if ($delivery.bundle_tag) { $delivery.bundle_tag } else { 'cl30-r1' }
$env:CIV5_C5H_BUNDLE_DIR = Split-Path -Parent $delivery.bundle.path
$env:CIV5_C5H_EXPECTED_SUMS_SHA = $delivery.bundle.sha256
$env:CIV5_C5H_SOURCE_RUNTIME = 'D:\civ5-remote-20261101\c5z-source-inputs-cl11'
$env:CIV5_C5H_OWNER_SAVE = 'D:\civ5-remote-20261101\m2-runtime-cl30r1\client\out\core\AutoSave_Post_0128 BC-0800.Civ5Save'
$env:CIV5_C5H_USER_SETTINGS = 'D:\civ5-remote-20261101\m2-runtime-cl30r1\client\out\core\UserSettings.ini'
$env:CIV5_GAME_ROOT = 'D:\civ5-remote-20261101\play-cycle-20261101\primary-b\cl30-r1\runs\core\runs\gates-primary-b-04\game'
$env:CIV5_MODS_ROOT = 'D:\civ5-remote-20261101\m2-runtime-cl30r1\mods'
$env:CIV5_CLIENT_MEMORY_CAP_MB = '8192'
$env:CIV5_CLIENT_DISK_POLICY = 'C4p-D'
$env:CIV5_CLIENT_RUNS_ROOT = Join-Path $playRoot 'runs'
$env:CIV5_C4T_SINGLE_CORE = '1'
$env:CIV5_C7D = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'

function Assert-Hash([string]$Path, [string]$Expected) {
    if ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Expected) { throw "Hash changed: $Path" }
}
function Assert-ReviewedSource([string]$Relative) {
    $path = Join-Path $sourceRoot $Relative
    $pin = @($delivery.source_files | Where-Object { $_.path -eq $path })
    if ($pin.Count -ne 1) { throw "Expected one reviewed source pin: $Relative" }
    Assert-Hash $path $pin[0].sha256
}
$frozenOut = 'D:\civ5-remote-20261101\play-cycle-20261101\primary-b\cl30-r1\out'
$frozenLink = 'D:\civ5-remote-20261101\playable-3d-da0f7ab-source\client\out'
$inventoryPath = 'D:\civ5-remote-20261101\gates-primary-b-04-preflight-01\gate-input-inventory.json'
Assert-Hash $inventoryPath '3c59b1909dd4f3da22cd7a3fffa66ba0e89d3cc82ad4022c65e45b50c57b0df7'
foreach ($relative in @('client/tools/sv_storage.py', 'client/tools/test_sv_gate.py', 'client/tools/c5h_prepare.py', 'client/tools/test_play_prepare.py')) {
    Assert-ReviewedSource $relative
}
Assert-Hash $pythonPath $delivery.python.sha256
Assert-Hash $delivery.bundle.path $delivery.bundle.sha256
$binaryPins = @{
  'client.exe'='81c4fc31f8c7b0116711c648d9f6e28e71f96bdbf982df57c45a77ac6e797671'
  'r1_lua.dll'='6811db727c896efb19382eb282d9cf5827f845fdf0558f085b55ca6633f5f35c'
  'build.json'='7e2b72ecebf767d5b17de2694189f8ff7ebaa4c20800a2455c2370c878cac52f'
}
function Assert-NewAdmission {
    $admission = Get-Content -LiteralPath "$configurationRoot\prep-plan.json" -Raw | ConvertFrom-Json
    if ($admission.source_review_sha256 -notmatch '^[0-9a-f]{64}$' -or $admission.storage_admission_sha256 -notmatch '^[0-9a-f]{64}$') { throw 'BLOCKED: actual source review and fresh storage admission required' }
    Assert-Hash $admission.source_review_path $admission.source_review_sha256
    Assert-Hash $admission.storage_admission_path $admission.storage_admission_sha256
    $storage = Get-Content -LiteralPath $admission.storage_admission_path -Raw | ConvertFrom-Json
    if ($storage.budget_gib -ne 100 -or $storage.bytes -le 0 -or $storage.forecast_reserve_gib -le 0 -or ($storage.bytes + $storage.forecast_reserve_gib * 1GB) -gt 100GB -or $phaseRoot -notin $storage.scope_roots) { throw 'Fresh scoped preparation storage admission failed' }
    if ((git branch --show-current) -ne $admission.approved_branch) { throw 'Wrong source branch' }
}
function Assert-AcceptedB2 {
    $dependencyPlan = Get-Content -LiteralPath "$configurationRoot\prep-plan.json" -Raw | ConvertFrom-Json
    $smokePath = 'D:\civ5-remote-20261101\play-cycle-20261101\primary-b2\smoke-primary-b2.json'
    $terminalPath = 'D:\civ5-remote-20261101\primary-b2-smoke-evidence-01\receipt.json'
    if ($dependencyPlan.accepted_b2_smoke_sha256 -notmatch '^[0-9a-f]{64}$' -or $dependencyPlan.accepted_b2_terminal_sha256 -notmatch '^[0-9a-f]{64}$') { throw 'BLOCKED: root must pin actual accepted terminal B2 full-smoke evidence' }
    Assert-Hash $smokePath $dependencyPlan.accepted_b2_smoke_sha256
    Assert-Hash $terminalPath $dependencyPlan.accepted_b2_terminal_sha256
    $smoke = Get-Content -LiteralPath $smokePath -Raw | ConvertFrom-Json
    $terminal = Get-Content -LiteralPath $terminalPath -Raw | ConvertFrom-Json
    if ($smoke.status -ne 'PASS' -or @($smoke.checks.PSObject.Properties).Count -eq 0 -or @($smoke.checks.PSObject.Properties | Where-Object Value -ne $true).Count -ne 0) { throw 'B2 full-smoke checks did not all pass' }
    if ($terminal.status -ne 'PROCESS_COMPLETE_SEMANTIC_REVIEW_REQUIRED' -or $terminal.exit -ne 0 -or $null -ne $terminal.stop_reason) { throw 'B2 supervisor was not terminal successful' }
}
function Assert-Inputs {
    Assert-NewAdmission
    Assert-AcceptedB2
    $link = Get-Item -LiteralPath $frozenLink
    if ($link.LinkType -ne 'Junction' -or $link.Target -ne $frozenOut) { throw 'Frozen junction changed' }
    foreach ($name in $binaryPins.Keys) { Assert-Hash (Join-Path $frozenOut $name) $binaryPins[$name] }
    Assert-Hash $env:CIV5_C5H_OWNER_SAVE '613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff'
    Assert-Hash $env:CIV5_C5H_USER_SETTINGS '251e8ba822d061f2e3f8b97d3a4ef47ec784d859b73f45c10e4b3082cf2cb40f'
    $sourceRows = (Get-Content -LiteralPath "$configurationRoot\c5z-preparation-inputs-cl11.json" -Raw | ConvertFrom-Json).files
    if (@($sourceRows).Count -ne 21) { throw 'Expected 21 qualified source inputs' }
    foreach ($row in $sourceRows) { Assert-Hash (Join-Path $env:CIV5_C5H_SOURCE_RUNTIME $row.path) $row.sha256 }
    $sharedRows = (Get-Content -LiteralPath $inventoryPath -Raw | ConvertFrom-Json).shared_game_mods_inputs
    if (@($sharedRows).Count -ne 2104) { throw 'Expected complete game 896 + original MODS 1208 inputs' }
    foreach ($row in $sharedRows) { Assert-Hash $row.path $row.sha256 }
}
Assert-Hash "$configurationRoot\c5z-preparation-inputs-cl11.json" '192a009e8d8ec551777c76e77438e1c34a4baa5d77e06ea0372d56d95fa58425'
Assert-Inputs

@'
import hashlib, os, sys
from pathlib import Path
sys.path.insert(0, 'client/tools')
import play
bundle = Path(os.environ['CIV5_C5H_BUNDLE_DIR'])
expected = os.environ['CIV5_C5H_EXPECTED_SUMS_SHA']
if os.environ['CIV5_C5H_BUNDLE'] == 'cl30-r1':
    assert expected == 'd40c77abdb33af30f657ff48b43bc764c1fb93a6fe972e5bed934f8b2b435116', 'published cl30-r1 manifest identity changed'
assert os.environ['CIV5_C5H_BUNDLE'] != 'cl12', 'legacy CL12 preparation is outside this qualified route'
assert hashlib.sha256((bundle/'SHA256SUMS').read_bytes()).hexdigest() == expected
assert play.verify(bundle) == 18
play.junction(Path(os.environ['CIV5_PLAY_ROOT'])/'out')
'@ | & $pythonPath -B -
if ($LASTEXITCODE -ne 0) { throw 'Bundle/junction preparation failed' }
$prepareProcess = Start-Process -FilePath $pythonPath -ArgumentList @("-B", "client/tools/c5h_prepare.py") -WorkingDirectory $sourceRoot -WindowStyle Hidden -Wait -PassThru -RedirectStandardOutput "$configurationRoot\prepare.stdout.log" -RedirectStandardError "$configurationRoot\prepare.stderr.log"
if ($prepareProcess.ExitCode -ne 0) { throw 'Preparation failed; preserve attempt, do not retry' }

# A new native build is required; do not copy the previously accepted EXE or build report.
foreach ($name in @('client.exe','build.json','r1_lua.dll')) {
    if (Test-Path -LiteralPath (Join-Path $privateOut $name)) { throw "Unexpected compiled output before build: $name" }
}
Assert-Inputs
$env:ASTRA_PLAN_DIR = $configurationRoot
@'
import hashlib, json, os
from pathlib import Path
out = Path(os.environ['CIV5_PLAY_ROOT'])/'out'
rows = json.loads((out/'c7d-font-tier.json').read_text())['profiles']
assert {Path(r['after']['path']).name for r in rows} == {'c3c-profile.json','m2-profile.json','sv-profile.json'}
old = "C:\\Users\\Maks\\Documents\\My Games\\Sid Meier's Civilization 5\\MODS"
expected = str(Path(os.environ['CIV5_MODS_ROOT'])/"Gedemon's YnAEMP v25"/'EuroGiant.Civ5Map')
assert Path(expected).is_file()
original = json.loads((Path(os.environ['CIV5_C5H_SOURCE_RUNTIME'])/'m2-profile.json').read_text())
saved = original['settings']['UserSettings']['LastMapScript']
logical = 'mods/' + Path(saved).relative_to(Path(old)).as_posix()
assert original['file_availability'][saved] is True
size, digest = original['data_reads'][logical]
binding = dict(path=logical, bytes=size, sha256=digest)
assert [Path(expected).stat().st_size, hashlib.sha256(Path(expected).read_bytes()).hexdigest()] == [size, digest]
for row in rows:
    p = Path(row['after']['path'])
    assert p.resolve().parent == out.resolve()
    assert hashlib.sha256(p.read_bytes()).hexdigest() == row['after']['sha256']
    profile = json.loads(p.read_text())
    assert profile['file_availability'][expected] is True
    assert profile['provider_state']['map_source_bindings'][saved] == binding
    assert not any(k == old or k.startswith(old+'\\') for k in profile['file_availability'])
    if 'private_saves' in profile:
        assert Path(profile['private_saves']['root']).resolve() == Path(os.environ['CIV5_PRIVATE_SAVES']).resolve()
assert (out/('c5h-preparation-'+os.environ['CIV5_C5H_BUNDLE']+'.json')).is_file()
assert not (Path(os.environ['CIV5_PLAY_ROOT'])/'runs').exists(), 'Preparation must not create native runs'
source_plan = json.loads((Path(os.environ['ASTRA_PLAN_DIR'])/'prep-plan.json').read_text())
delivery = json.loads((Path(os.environ['ASTRA_PLAN_DIR']).parent/'manifest.json').read_text())
summary = dict(source_inventory_sha256=source_plan['source_inventory_sha256'], saved_map_identifier=saved, map_source_binding=binding, status='prepared-inputs-only-no-client-build', source_base=delivery['source_commit'], preparation_source=str(Path.cwd()), profiles=[r['after'] for r in rows], play_root=os.environ['CIV5_PLAY_ROOT'], saves=os.environ['CIV5_PRIVATE_SAVES'])
(Path(os.environ['ASTRA_PLAN_DIR'])/'prepared.json').write_text(json.dumps(summary, indent=2)+'\n')
'@ | & $pythonPath -B -
if ($LASTEXITCODE -ne 0) { throw 'Post-preparation check failed; preserve partial output, do not retry' }
Write-Output 'PASS preparation only: no native execution, rebuild, cleanup, or run rotation.'
