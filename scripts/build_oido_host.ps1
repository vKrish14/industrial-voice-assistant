$ErrorActionPreference = 'Stop'
$appDir = Split-Path -Parent $PSScriptRoot
$gcc = Get-Command gcc -ErrorAction SilentlyContinue
if (-not $gcc) { throw 'A native MinGW GCC compiler is required for the Windows Oído host build. Install MinGW GCC and ensure gcc.exe is on PATH.' }
$oidoRoot = $env:IVA_OIDO_SOURCE_ROOT
if (-not $oidoRoot) {
    $submodule = Join-Path $appDir 'vendor\oido'
    $monorepoVendor = Join-Path $appDir '..\vendor\oido'
    if (Test-Path -LiteralPath $submodule) { $oidoRoot = $submodule }
    elseif (Test-Path -LiteralPath $monorepoVendor) { $oidoRoot = $monorepoVendor }
    else { throw 'Oído source is missing. Clone this project with --recurse-submodules or set IVA_OIDO_SOURCE_ROOT.' }
}
$oido = Join-Path $oidoRoot 'esp32'
$bin = Join-Path $appDir 'bin'
New-Item -ItemType Directory -Force $bin | Out-Null
$include = Join-Path $oido 'components\tinyasr\include'
$component = Join-Path $oido 'components\tinyasr'
$shim = Join-Path $appDir 'app\asr\windows_posix_compat.h'
$sources = @(
    (Join-Path $oido 'host\tasr_cli.c'),
    (Join-Path $component 'tinyasr.c'),
    (Join-Path $component 'kernels.c'),
    (Join-Path $component 'tinyasr_lm.c'),
    (Join-Path $component 'tasr_nemo.c'),
    (Join-Path $component 'tasr_seg.c')
)
$output = Join-Path $bin 'tasr_cli.exe'
& $gcc.Source -O2 -std=c11 -D_DEFAULT_SOURCE -ffp-contract=off "-I$include" "-I$component" "-include" $shim "-o$output" @sources -lm
if ($LASTEXITCODE -ne 0) { throw "Native Oído build failed with exit $LASTEXITCODE" }
Write-Host "Built native Windows Oído CLI: $output"
