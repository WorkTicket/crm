$ErrorActionPreference = 'Stop'
$root = Join-Path $env:RUNNER_TEMP 'kinexis-install-test'
$data = Join-Path $root 'data'
$install = Join-Path $root 'installed'
New-Item -ItemType Directory -Force $data | Out-Null
$env:KX_SMOKE = '1'
$env:KX_SMOKE_DATA = $data
$env:KX_GROK = Join-Path $root 'grok'
$setup = Get-ChildItem release/Kinexis-CRM-Setup-*.exe | Select-Object -First 1
if (!$setup) { throw 'Installer missing' }
function Install-Crm {
  $p = Start-Process -FilePath $setup.FullName -ArgumentList "/S","/D=$install" -Wait -PassThru
  if ($p.ExitCode -ne 0) { throw "Installer failed: $($p.ExitCode)" }
}
function Start-Crm {
  $exe = Join-Path $install 'Kinexis CRM.exe'
  if (!(Test-Path $exe)) { throw 'Installed executable missing' }
  $p = Start-Process -FilePath $exe -PassThru
  if (!$p.WaitForExit(90000)) { $p.Kill(); throw 'Installed app smoke timed out' }
  if ($p.ExitCode -ne 0) { throw "Installed app failed: $($p.ExitCode)" }
}
Install-Crm
Start-Crm
$fixture = @{ app='kinexis-crm';format=1;data=@{leads=@(@{id='release-check';data=@{id='release-check';business='Installer preservation check';stage='queued';events=@();createdAt='2026-12-01T00:00:00Z';updatedAt='2026-12-01T00:00:00Z'}});scripts=@();settings=@();bridge=@()} }
$fixture | ConvertTo-Json -Depth 12 -Compress | Set-Content -Encoding utf8NoBOM (Join-Path $data 'crm-data.json')
Install-Crm
Start-Crm
$after = Get-Content -Raw (Join-Path $data 'crm-data.json') | ConvertFrom-Json
if (!($after.data.leads | Where-Object { $_.id -eq 'release-check' })) { throw 'Lead lost after reinstall' }
Write-Output 'Installer launch and same-version reinstall preservation passed'
