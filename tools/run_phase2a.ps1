# Rebuild the authored exchange package, proof views and validation reports.
param([switch]$ReuseTextures,[switch]$VerifyOnly)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$blender = 'E:\blender\blender.exe'
$oldTemp = $env:TEMP
$oldTmp = $env:TMP
Push-Location -LiteralPath $root
try {
    $env:TEMP = $env:TMP = (New-Item -ItemType Directory -Force -Path '.tmp').FullName
    function Invoke-PhaseBlender([string]$Filename) {
        & $blender --background --factory-startup --python-exit-code 1 --python (Join-Path $PSScriptRoot $Filename)
        if ($LASTEXITCODE -ne 0) { throw "Blender failed: $Filename" }
    }
    if (-not $VerifyOnly) {
        if (-not (Test-Path -LiteralPath '.tmp\bpydeps\manifold3d.cp313-win_amd64.pyd')) {
            py -3.11 -m pip install --disable-pip-version-check --target .tmp\bpydeps --only-binary=:all: --no-deps --python-version 3.13 --platform win_amd64 --implementation cp --abi cp313 manifold3d==4.0.0
            if ($LASTEXITCODE -ne 0) { throw 'Could not stage the Blender CPython 3.13 wheel.' }
        }
        if ($ReuseTextures) { Invoke-PhaseBlender 'build_calibration.py' }
        else {
            py -3.11 tools\gen_textures.py
            if ($LASTEXITCODE -ne 0) { throw 'PBR generator failed.' }
        }
        Invoke-PhaseBlender 'build_equipment.py'
        Invoke-PhaseBlender 'build_british_museum.py'
        Invoke-PhaseBlender 'render_phase2.py'
    }
    Invoke-PhaseBlender 'check_blender_import.py'
    py -3.11 tools\validate_exchange.py
    if ($LASTEXITCODE -ne 0) { throw 'Exchange preflight failed. See Exchange/validation.json.' }
} finally {
    $env:TEMP = $oldTemp
    $env:TMP = $oldTmp
    Pop-Location
}
