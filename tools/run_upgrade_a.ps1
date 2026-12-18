[CmdletBinding()]
param(
    [string]$Engine=(Join-Path $env:USERPROFILE 'Epic Games\UE_5.9\Engine'),
    [string]$Blender='E:\blender\blender.exe',
    [switch]$RebuildAssets
)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$out=Join-Path $root 'Saved\UpgradeA'
$project=Join-Path $root 'DemolitionSimulator.uproject'
$editor=Join-Path $Engine 'Binaries\Win64\UnrealEditor-Cmd.exe'
New-Item -Path $out -ItemType Directory -Force | Out-Null
function Invoke-UpgradeSession([string]$Name,[string[]]$Options,[string]$Marker) {
    $log=Join-Path $out "$Name.log"
    & $editor $project @Options -unattended -nop4 -nosplash -NoCrashDialog -NoLiveCoding -NoAnalytics -UTF8Output "-abslog=$log" -stdout -FullStdOutLogOutput > (Join-Path $out "$Name.stdout")
    $exit=$LASTEXITCODE
    $text=[IO.File]::ReadAllText($log)
    if ($exit -ne 0 -or !$text.Contains($Marker) -or $text -match 'DS5_FAIL|Fatal error:|Ensure condition failed:|Traceback \(most recent call last\)|Failed to compile Material|LogShaderCompilers: Error:|LogPhysics: Error:') {
        throw "Review $log"
    }
    Write-Output $Marker
}
function Invoke-UpgradePython([string]$Name) {
    & py -3.11 (Join-Path $PSScriptRoot $Name)
    if ($LASTEXITCODE) { throw $Name }
}
Push-Location $root
try {
    $before=@(Get-ChildItem -LiteralPath 'Saved\SaveGames' -Filter 'DS_Career_*.sav' | Get-FileHash -Algorithm SHA256 | Select-Object Path,Hash)
    ConvertTo-Json -InputObject $before | Out-File (Join-Path $out 'career_before.json') -Encoding utf8
    Get-ChildItem -LiteralPath 'Source' -Filter '*.cpp' -Recurse | ForEach-Object { $_.LastWriteTimeUtc=[DateTime]::UtcNow }
    & (Join-Path $Engine 'Build\BatchFiles\Build.bat') DemolitionSimulatorEditor Win64 Development $project -WaitMutex -NoHotReloadFromIDE -MaxParallelActions=1 -NoUBA 2>&1 |
        Out-File (Join-Path $out 'Build.log') -Encoding utf8
    $exit=$LASTEXITCODE
    Copy-Item -LiteralPath (Join-Path $env:LOCALAPPDATA 'UnrealBuildTool\Log.txt') -Destination (Join-Path $out 'UBT.log') -Force
    $report=[IO.File]::ReadAllText((Join-Path $out 'Build.log'))
    if ($exit -ne 0 -or $report -notmatch 'Result: Succeeded' -or $report -notmatch 'Compile \[x64\]' -or $report -match '(warning|error)\s*(:|[A-Z]+[0-9]+)') { throw 'Review Build.log' }
    if ($RebuildAssets) {
        Invoke-UpgradePython 'gen_audio.py'
        Invoke-UpgradePython 'workwear_maps.py'
        & $Blender --background --factory-startup --python-exit-code 1 --python tools/build_upgrade_arms.py *> (Join-Path $out 'Blender.log')
        if ($LASTEXITCODE) { throw 'Review Blender.log' }
        foreach ($kind in 'audio','gear') {
            $script=(Join-Path $root "Content\Python\import_upgrade_$kind.py").Replace('\','/')
            Invoke-UpgradeSession "Import$kind" @('-run=pythonscript',"-script=$script",'-AllowCommandletRendering','-RenderOffscreen','-d3d11','-sm5','-nosound') ("UPGRADE_"+$kind.ToUpperInvariant()+"_IMPORTED")
        }
    }
    Invoke-UpgradeSession 'Automation' @('/Engine/Maps/Entry','-nullrhi','-nosound','-NoLoadingScreen','-ExecCmds=Automation RunTests Demolition;Quit','-TestExit=Automation Test Queue Empty',"-ReportExportPath=$out\Automation") 'TEST COMPLETE. EXIT CODE: 0'
    foreach ($key in 'BM','FC','Benchmark') {
        $level=if ($key -eq 'BM') {'L_BritishMuseum'} else {'L_HallOfSupremeHarmony'}
        $opt=@("/Game/Demolition/Maps/$level",'-game','-RenderOffscreen','-windowed','-d3d11','-sm5','-ResX=1600','-ResY=900','-UpgradeA')
        if ($key -eq 'Benchmark') { $opt+=@('-UpgradeBenchmark','-nosound') }
        else { $opt+='-AudioMixer' }
        $opt+='-ExecCmds=t.MaxFPS 0,r.VSync 0,r.Streaming.PoolSize 3500,r.ScreenPercentage 100,au.DisableAppVolume 1'
        Invoke-UpgradeSession $key $opt "DSA_PASS $key"
    }
    Invoke-UpgradePython 'verify_upgrade_a.py'
}
finally { Pop-Location }
