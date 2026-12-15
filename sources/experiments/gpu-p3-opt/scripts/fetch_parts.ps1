param(
  [Parameter(Mandatory=$true)][string]$List,
  [Parameter(Mandatory=$true)][string]$Tag
)
$ErrorActionPreference = 'Continue'
$root = 'D:\student-mini-v1-gpu-resign\third_party\toolchain-parts'
$base = 'https://raw.githubusercontent.com/vortexgpgpu/vortex-toolchain-prebuilt/release-v3.0.1'
$logDir = 'D:\student-mini-v1-gpu-resign\third_party\download-logs'
New-Item -ItemType Directory -Force $logDir | Out-Null
$log = Join-Path $logDir ($Tag + '.log')
function Log($msg) { $line = (Get-Date -Format 'HH:mm:ss') + ' ' + $msg; Add-Content -Path $log -Value $line }
Log "start tag=$Tag list=$List"
$entries = Get-Content $List | Where-Object { $_.Trim() -ne '' -and -not $_.StartsWith('#') }
foreach ($entry in $entries) {
  $parts = $entry.Split('|')
  $rel = $parts[0].Trim()
  $size = [int64]$parts[1].Trim()
  $dst = Join-Path $root $rel
  New-Item -ItemType Directory -Force (Split-Path $dst) | Out-Null
  $done = $false
  for ($attempt = 1; $attempt -le 60 -and -not $done; $attempt++) {
    $have = 0
    if (Test-Path $dst) { $have = (Get-Item $dst).Length }
    if ($have -eq $size) { $done = $true; break }
    if ($have -gt $size) { Remove-Item $dst -Force; $have = 0 }
    Log ("get {0} have={1}/{2} attempt={3}" -f $rel, $have, $size, $attempt)
    $curlLog = Join-Path $logDir (($rel -replace '[\\/:*?"<>|]','_') + '.curl.log')
    & curl.exe -sS -x http://127.0.0.1:2080 -L --retry 2 --retry-delay 2 --connect-timeout 30 --max-time 600 --speed-limit 2048 --speed-time 30 -C - -o $dst "$base/$rel" 2>> $curlLog
    Start-Sleep -Seconds 2
  }
  $final = 0
  if (Test-Path $dst) { $final = (Get-Item $dst).Length }
  if ($final -eq $size) { Log "OK $rel ($final)" } else { Log "INCOMPLETE $rel ($final/$size)"; exit 1 }
}
Log "all done tag=$Tag"
exit 0
