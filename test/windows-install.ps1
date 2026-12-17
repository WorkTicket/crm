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
$exe = Join-Path $install 'Kinexis CRM.exe'
$uninstaller = Join-Path $install 'Uninstall Kinexis CRM.exe'

# Electron leaves helper processes briefly after exit; they hold file locks and make a reinstall flaky.
function Stop-Crm {
  for ($i = 0; $i -lt 20; $i++) {
    $procs = @(Get-Process -Name 'Kinexis CRM' -ErrorAction SilentlyContinue)
    if (!$procs.Count) { return }
    $procs | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Milliseconds 500
  }
}
function Show-Diagnostics {
  Write-Output "--- diagnostics ---"
  Write-Output "Installer: $($setup.FullName) ($($setup.Length) bytes)"
  if (Test-Path $install) { Get-ChildItem $install -ErrorAction SilentlyContinue | Select-Object -First 40 Name, Length | Format-Table | Out-String | Write-Output } else { Write-Output "Install folder does not exist: $install" }
  if (Test-Path $data) { Get-ChildItem $data -Recurse -ErrorAction SilentlyContinue | Select-Object -First 40 FullName, Length | Format-Table -AutoSize | Out-String -Width 200 | Write-Output }
  Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match 'Kinexis|Setup' } | Select-Object Id, ProcessName | Format-Table | Out-String | Write-Output
}
function Install-Crm {
  for ($attempt = 1; $attempt -le 3; $attempt++) {
    Stop-Crm
    $p = Start-Process -FilePath $setup.FullName -ArgumentList "/S","/D=$install" -Wait -PassThru
    # The NSIS silent installer can hand work to a child process, so -Wait is not proof it finished.
    # The uninstaller is written last; wait for it and for the app executable.
    $deadline = (Get-Date).AddSeconds(120)
    while ((Get-Date) -lt $deadline -and !((Test-Path $exe) -and (Test-Path $uninstaller))) { Start-Sleep -Milliseconds 500 }
    if ($p.ExitCode -eq 0 -and (Test-Path $exe)) { Start-Sleep -Seconds 2; return }
    # Seen once on CI: the NSIS stub crashed on startup with exit code -1073741819 (0xC0000005) while the same build passed on a rerun.
    Write-Output "Install attempt $attempt failed (exit code $($p.ExitCode), exe present: $(Test-Path $exe))"
    Get-WinEvent -FilterHashtable @{ LogName = 'Application'; Level = 2; StartTime = (Get-Date).AddMinutes(-2) } -MaxEvents 3 -ErrorAction SilentlyContinue | ForEach-Object { Write-Output ("  event: " + ($_.Message -split "`n" | Select-Object -First 3) -join ' | ') }
    Start-Sleep -Seconds 5
  }
  throw 'Installer failed after 3 attempts'
}
function Start-Crm {
  if (!(Test-Path $exe)) { throw 'Installed executable missing' }
  $p = Start-Process -FilePath $exe -PassThru
  if (!$p.WaitForExit(120000)) { $p.Kill(); throw 'Installed app smoke timed out' }
  if ($p.ExitCode -ne 0) { throw "Installed app failed: $($p.ExitCode)" }
  Stop-Crm
}
try {
  Install-Crm
  Start-Crm
  $fixture = @{ app='kinexis-crm';format=1;data=@{leads=@(@{id='release-check';data=@{id='release-check';business='Installer preservation check';stage='queued';events=@();createdAt='2026-12-01T00:00:00Z';updatedAt='2026-12-01T00:00:00Z'}});scripts=@();settings=@();bridge=@()} }
  $fixture | ConvertTo-Json -Depth 12 -Compress | Set-Content -Encoding utf8NoBOM (Join-Path $data 'crm-data.json')
  Install-Crm
  Start-Crm
  $after = Get-Content -Raw (Join-Path $data 'crm-data.json') | ConvertFrom-Json
  if (!($after.data.leads | Where-Object { $_.id -eq 'release-check' })) { throw 'Lead lost after reinstall' }
  Write-Output 'Installer launch and same-version reinstall preservation passed'
} catch {
  Write-Output "FAILED: $($_.Exception.Message)"
  Show-Diagnostics
  throw
}
