param([string]$Engine = (Join-Path $env:USERPROFILE 'Epic Games\UE_5.9\Engine'))
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$project = Join-Path $root 'DemolitionSimulator.uproject'
$editor = Join-Path $Engine 'Binaries\Win64\UnrealEditor.exe'
if (!(Test-Path -LiteralPath (Join-Path $root 'Binaries\Win64\UnrealEditor-DemolitionSimulator.dll'))) {
    & (Join-Path $PSScriptRoot 'run_phase3.ps1') -Engine $Engine -BuildOnly
}
& $editor $project /Engine/Maps/Entry -DemolitionPractice -game -windowed -ResX=1440 -ResY=810 -d3d11 -sm5 -nosplash -NoLiveCoding
