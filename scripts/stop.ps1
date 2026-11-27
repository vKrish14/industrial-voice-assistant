$ErrorActionPreference = 'Stop'
$appDir = Split-Path -Parent $PSScriptRoot
$pidFile = Join-Path $appDir 'industrial-assistant.pid'
if (-not (Test-Path -LiteralPath $pidFile)) { Write-Host 'No managed application PID file found.'; exit 0 }
$serverPid = [int](Get-Content -LiteralPath $pidFile -Raw)
$process = Get-Process -Id $serverPid -ErrorAction SilentlyContinue
if ($process) { & taskkill.exe /PID $serverPid /T /F | Out-Null; Write-Host 'Industrial assistant and its local Qwen child process stopped.' }
else { Write-Host 'Application process was already stopped.' }
Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue
