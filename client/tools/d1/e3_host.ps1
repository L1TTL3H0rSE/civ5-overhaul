# D1 E3: one standalone civ5host64.exe load of the owner save copy (CL13 bundle binaries, CL11 core DB copies).
$h = 'E:\civ5-d1-20261017\host-out\rt'
$out = Join-Path $h ('run-' + (Get-Date -Format 'HHmmss'))
New-Item -ItemType Directory -Force $out | Out-Null
$env:CIV5_R1_JOURNAL_SUMMARY = '2'; $env:CIV5_R1_JOURNAL_PERSISTENT = '1'; $env:CIV5_R7_PERF = '0'
& "$h\civ5host64.exe" --mode load --out $out --dll "$h\CvGameCore_Expansion2.dll" --db "$h\modded.db" --text "$h\localization.db" `
  --save "$h\AutoSave_Post_0128 BC-0800.Civ5Save" --mods "$h\probe-mods.json" --command none 2>&1 | Select-Object -Last 15
"host exit $LASTEXITCODE out $out"
exit $LASTEXITCODE
