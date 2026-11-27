$ErrorActionPreference = 'Stop'
$appDir = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot 'load_env.ps1')
$python = Join-Path $appDir '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    python -m venv (Join-Path $appDir '.venv')
}
& $python -m pip install -r (Join-Path $appDir 'requirements.txt')
& (Join-Path $PSScriptRoot 'build_oido_host.ps1')
if ($LASTEXITCODE -ne 0) { throw 'Native Windows Oído host build failed.' }
Push-Location $appDir
try {
    $env:HF_HUB_OFFLINE = '0'
    $env:TRANSFORMERS_OFFLINE = '0'
    & $python -m app.prepare_data
    if ($LASTEXITCODE -ne 0) { throw 'Local data/model preparation failed.' }
    & $python -m piper.download_voices en_US-ljspeech-medium --download-dir (Join-Path $appDir 'data\models\piper')
    if ($LASTEXITCODE -ne 0) { throw 'Piper English voice download failed.' }
    Invoke-WebRequest -Uri 'https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ljspeech/medium/MODEL_CARD' -OutFile (Join-Path $appDir 'data\models\piper\MODEL_CARD')
} finally {
    Pop-Location
}
$required = @(
    $(if ($env:IVA_QWEN_MODEL) { $env:IVA_QWEN_MODEL } else { Join-Path $appDir '..\phase2_voice_demo\models\Qwen3-0.6B-Q4_K_M.gguf' }),
    $(if ($env:IVA_LLAMA_SERVER) { $env:IVA_LLAMA_SERVER } else { Join-Path $appDir '..\phase2_voice_demo\runtime\llama-server.exe' }),
    (Join-Path $appDir 'bin\tasr_cli.exe'),
    $(if ($env:IVA_OIDO_MODEL) { $env:IVA_OIDO_MODEL } elseif ($env:IVA_OIDO_SOURCE_ROOT) { Join-Path $env:IVA_OIDO_SOURCE_ROOT 'models\nemo8.tnm' } elseif (Test-Path (Join-Path $appDir 'vendor\oido')) { Join-Path $appDir 'vendor\oido\models\nemo8.tnm' } else { Join-Path $appDir '..\vendor\oido\models\nemo8.tnm' }),
    (Join-Path $appDir 'data\models\piper\en_US-ljspeech-medium.onnx'),
    (Join-Path $appDir 'data\models\piper\en_US-ljspeech-medium.onnx.json'),
    (Join-Path $appDir 'data\models\piper\MODEL_CARD')
)
$missing = @($required | Where-Object { -not (Test-Path -LiteralPath $_) })
if ($missing.Count) { throw "Required reused/local model asset missing:`n$($missing -join "`n")" }
$qwenHash = (Get-FileHash -LiteralPath $required[0] -Algorithm SHA256).Hash.ToLowerInvariant()
$oidoHash = (Get-FileHash -LiteralPath $required[3] -Algorithm SHA256).Hash.ToLowerInvariant()
if ($qwenHash -ne '9acfc1e001311f34b4252001b626f2e466d592a42065f66571bff3790d4e1b14') { throw "Configured Qwen artifact hash does not match the Phase 2 record ($qwenHash). Configure the known model or review its identity." }
if ($oidoHash -ne '452e332e21f46f161e383a1f26f36294785b2782cb3252928841dd7e6480c68b') { throw "Configured Oído model hash differs from the known project artifact ($oidoHash). Review before proceeding." }
Write-Host 'Setup complete. Normal runtime performs no model downloads.'
