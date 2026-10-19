# commit_gap.ps1 -> every 5 min append one JSON line: commit charge, process private sum, pools, the unattributed gap, and native/client processes seen
$out = Join-Path $PSScriptRoot 'commit_gap.jsonl'
while ($true) {
  $m = Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory
  $ps = Get-Process
  $pp = ($ps | Measure-Object PrivateMemorySize64 -Sum).Sum / 1MB
  $pools = ($m.PoolPagedBytes + $m.PoolNonpagedBytes) / 1MB
  $ours = ($ps | Where-Object { $_.ProcessName -match '^(client|civ5host64|cl|link|lld-link|clang|python)$' } | ForEach-Object { $_.ProcessName }) -join ','
  $row = [ordered]@{ t = (Get-Date).ToString('s'); commit_mb = [int]($m.CommittedBytes/1MB); limit_mb = [int]($m.CommitLimit/1MB); proc_mb = [int]$pp; pools_mb = [int]$pools; gap_mb = [int]($m.CommittedBytes/1MB - $pp - $pools); avail_phys_mb = [int]$m.AvailableMBytes; ours = $ours }
  Add-Content -Path $out -Value ($row | ConvertTo-Json -Compress)
  Start-Sleep -Seconds 300
}
