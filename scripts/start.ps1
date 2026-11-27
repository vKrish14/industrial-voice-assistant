$ErrorActionPreference = 'Stop'
$appDir = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot 'load_env.ps1')
$python = Join-Path $appDir '.venv\Scripts\python.exe'
$pidFile = Join-Path $appDir 'industrial-assistant.pid'
$outLog = Join-Path $appDir 'industrial-assistant.stdout.log'
$errLog = Join-Path $appDir 'industrial-assistant.stderr.log'
$url = 'http://127.0.0.1:8770'
if (-not (Test-Path -LiteralPath $python)) { throw 'Run scripts\setup.ps1 once before starting.' }
if (-not (Test-Path -LiteralPath (Join-Path $appDir 'data\models\fastembed\embedding-ready.json'))) { throw 'Embedding model is not provisioned; run scripts\setup.ps1 while online.' }
if ($env:IVA_QWEN_MODEL) { $qwenPath = $env:IVA_QWEN_MODEL } else { $qwenPath = Join-Path $appDir '..\phase2_voice_demo\models\Qwen3-0.6B-Q4_K_M.gguf' }
if (-not (Test-Path -LiteralPath $qwenPath)) { throw "Qwen model is missing at $qwenPath. Configure IVA_QWEN_MODEL in .env." }
if ($env:IVA_LLAMA_SERVER) { $llamaPath = $env:IVA_LLAMA_SERVER } else { $llamaPath = Join-Path $appDir '..\phase2_voice_demo\runtime\llama-server.exe' }
if (-not (Test-Path -LiteralPath $llamaPath)) { throw "llama.cpp server is missing at $llamaPath. Configure IVA_LLAMA_SERVER in .env." }
if (-not (Test-Path -LiteralPath (Join-Path $appDir 'bin\tasr_cli.exe'))) { throw 'App-local Oído host CLI is missing; rerun scripts\setup.ps1.' }
if (-not (Test-Path -LiteralPath (Join-Path $appDir 'data\models\piper\en_US-ljspeech-medium.onnx'))) { throw 'Local Piper voice is missing; run scripts\setup.ps1 while online.' }
try {
    $health = Invoke-RestMethod -Uri "$url/api/health" -TimeoutSec 2
    if ($health.ready) { Write-Host "Already running at $url"; Start-Process $url; exit 0 }
} catch { }
$previousHf = $env:HF_HUB_OFFLINE; $previousTf = $env:TRANSFORMERS_OFFLINE
$env:HF_HUB_OFFLINE = '1'; $env:TRANSFORMERS_OFFLINE = '1'
try { $proc = Start-Process -FilePath $python -ArgumentList '-m uvicorn app.main:app --host 127.0.0.1 --port 8770' -WorkingDirectory $appDir -WindowStyle Hidden -PassThru -RedirectStandardOutput $outLog -RedirectStandardError $errLog }
finally { $env:HF_HUB_OFFLINE=$previousHf; $env:TRANSFORMERS_OFFLINE=$previousTf }
Set-Content -LiteralPath $pidFile -Value $proc.Id -Encoding ascii
$ready = $false
for ($i=0; $i -lt 180; $i++) {
    if ($proc.HasExited) { break }
    try { $health=Invoke-RestMethod -Uri "$url/api/health" -TimeoutSec 2; if ($health.ready) { $ready=$true; break } } catch { }
    Start-Sleep -Seconds 1
}
if (-not $ready) {
    $tail=if (Test-Path $errLog) { Get-Content $errLog -Tail 35 } else { '' }
    throw "Application failed to start. See $errLog`n$tail"
}
Write-Host "Industrial assistant ready at $url. Open the dashboard in your browser."
Start-Process $url
