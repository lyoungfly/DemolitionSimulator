# Windows, Blender 5.1. Rebuild only the second pair and then verify all three.
[CmdletBinding()]
param([switch]$ReuseTextures,[switch]$VerifyOnly,[switch]$RenderOnly)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$blender='E:\blender\blender.exe'
$before=@($env:TEMP,$env:TMP,$env:PYTHONUTF8,$env:OPENBLAS_NUM_THREADS)
Push-Location -LiteralPath $root
try {
    $env:TEMP=$env:TMP=(New-Item -ItemType Directory -Force -Path '.tmp').FullName
    $env:PYTHONUTF8='1'
    $env:OPENBLAS_NUM_THREADS='1'
    function Invoke-PhaseTwoBBlender([string]$scriptName) {
        & $blender --background --factory-startup --python-exit-code 1 --python (Join-Path $PSScriptRoot $scriptName)
        if ($LASTEXITCODE -ne 0) {throw "Blender failed to complete $scriptName"}
    }
    if (-not $VerifyOnly) {
        if (-not $RenderOnly) {
            if (-not (Test-Path -LiteralPath '.tmp\bpydeps\manifold3d.cp313-win_amd64.pyd')) {
                py -3.11 -m pip install --disable-pip-version-check --target .tmp\bpydeps --only-binary=:all: --no-deps --python-version 3.13 --platform win_amd64 --implementation cp --abi cp313 manifold3d==4.0.0
                if ($LASTEXITCODE -ne 0) {throw 'Could not stage the Blender CPython 3.13 wheel.'}
            }
            if (-not $ReuseTextures) {
                py -3.11 tools\gen_textures.py --phase2b
                if ($LASTEXITCODE -ne 0) {throw 'Texture generation failed.'}
            }
            Invoke-PhaseTwoBBlender 'build_white_house.py'
            Invoke-PhaseTwoBBlender 'build_forbidden_city.py'
        }
        Invoke-PhaseTwoBBlender 'render_phase2b.py'
    }
    Invoke-PhaseTwoBBlender 'check_blender_import.py'
    py -3.11 -u tools\validate_exchange.py
    if ($LASTEXITCODE -ne 0) {throw 'Exchange validation failed. See Exchange/validation.json.'}
    py -3.11 tools\report_phase2b.py
    if ($LASTEXITCODE -ne 0) {throw 'Could not create the reviewed inventory.'}
} finally {
    $env:TEMP,$env:TMP,$env:PYTHONUTF8,$env:OPENBLAS_NUM_THREADS=$before
    Pop-Location
}
