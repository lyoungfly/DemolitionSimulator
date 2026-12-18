[CmdletBinding()]
param([string]$Engine=(Join-Path $env:USERPROFILE 'Epic Games\UE_5.9\Engine'),
      [string]$Blender='E:\blender\blender.exe',
      [ValidateSet('All','Build','Automation','Audio','Readback','Windows','Measure','Ring','Report')][string]$Stage='All',
      [switch]$RebuildAssets)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot 'launch_common.ps1')
$language=Get-DemolitionEditorLanguage -Root $root
$out=Join-Path $root 'Saved\UpgradeB'
$project=Join-Path $root 'DemolitionSimulator.uproject'
$editor=Join-Path $Engine 'Binaries\Win64\UnrealEditor-Cmd.exe'
New-Item -Path $out -ItemType Directory -Force | Out-Null
$bad='DS5_FAIL|Fatal error:|GPU Crashed|Ensure condition failed:|Traceback \(most recent call last\)|Failed to compile Material|LogShaderCompilers: Error:|LogMaterial: Error|LogPhysics: Error:|LogD3D12RHI: Error|missing usage flag|Default Material will be used in game'
function Invoke-GameCheck([string]$Name,[string[]]$Options,[string]$Marker) {
    $log=Join-Path $out "$Name.log"
    if ($language -match '^zh([-_]|$)' -and $Options -notcontains '-game' -and $Options -notcontains '-run=pythonscript') {
        $Options+='-language=en'
        $restore="LANGUAGE=$language"
        $cmd=$Options | Where-Object {$_ -like '-ExecCmds=*'} | Select-Object -First 1
        if($cmd){$Options=@($Options | Where-Object {$_ -ne $cmd}); $restore+=','+$cmd.Substring(10)}
        $Options+="-ExecCmds=$restore"
    }
    & $editor $project @Options -NoLiveCoding -NoAnalytics -UTF8Output -nop4 -nosplash -unattended -NoCrashDialog "-abslog=$log" -stdout -FullStdOutLogOutput > "$out\$Name.stdout"
    $code=$LASTEXITCODE
    $lines=[IO.File]::ReadAllText($log)
    if ($code -or !$lines.Contains($Marker) -or $lines -match $bad) { throw "Review $log" }
    Write-Output "$Name $Marker"
}
function Invoke-ScenePython([string]$Name,[string]$Script,[string]$Marker,[switch]$Rendering) {
    $src=(Join-Path $root "Content\Python\$Script.py").Replace('\','/')
    $opt=if ($Rendering) {@('-run=pythonscript',"-script=$src",'-AllowCommandletRendering','-RenderOffscreen','-d3d12','-sm6','-NoAsyncTextureCompilation')}else{@('/Engine/Maps/Entry',"-ExecutePythonScript=$src",'-nullrhi')}
    if($Name -eq 'Verify'){$opt+='-UpgradeBReadback'}
    Invoke-GameCheck $Name ($opt+@('-nosound','-corelimit=5')) $Marker
}
function Invoke-WindowCheck([string]$Name,[string]$Marker) {
    $launch=if($Name -eq 'GameWindow'){& "$PSScriptRoot\play_game.ps1" -Map BM -Engine $Engine -VerifyStartup}else{& "$PSScriptRoot\open_editor.ps1" -Engine $Engine -VerifyStartup}
    $proc=Get-Process -Id $launch.Id
    # Retain a process handle so WaitForExit can return the native exit code.
    $null=$proc.Handle
    $watch=[Diagnostics.Stopwatch]::StartNew()
    $titles=@{}
    while(!$proc.HasExited){
        $proc.Refresh()
        if($proc.MainWindowHandle -ne 0 -and $proc.MainWindowTitle){
            $titles[$proc.MainWindowTitle]=[int64]$proc.MainWindowHandle
        }
        if($watch.Elapsed.TotalSeconds -gt 360){throw "Window did not finish $Name pid $($proc.Id)"}
        Start-Sleep -Milliseconds 250
    }
    $proc.WaitForExit()
    $log=Join-Path $out "$Name.log"
    $lines=[IO.File]::ReadAllText($log)
    $status=[ordered]@{script=$Name;pid=$proc.Id;exit_code=$proc.ExitCode;windows=$titles;seconds=[Math]::Round($watch.Elapsed.TotalSeconds,2);passed=($proc.ExitCode -eq 0 -and $titles.Count -gt 0 -and $lines.Contains($Marker) -and $lines.Contains('PCD3D_SM6') -and $lines.Contains('LogD3D12RHI:') -and $lines -notmatch $bad)}
    $status | ConvertTo-Json -Depth 4 | Out-File "$out\$Name.json" -Encoding utf8
    if(!$status.passed){throw "Review $log"}
    Write-Output "$Name $Marker"
}
Push-Location $root
try {
    if ($Stage -eq 'All'){
        $before=@(Get-ChildItem -LiteralPath 'Saved\SaveGames' -Filter 'DS_Career_*.sav' | Get-FileHash -Algorithm SHA256 | Select-Object Path,Hash)
        ConvertTo-Json -InputObject $before | Out-File "$out\career_before.json" -Encoding utf8
    }
    if($Stage -in 'All','Build'){
        Get-ChildItem -LiteralPath 'Source' -Filter '*.cpp' -Recurse | ForEach-Object {$_.LastWriteTimeUtc=[DateTime]::UtcNow}
        & "$Engine\Build\BatchFiles\Build.bat" DemolitionSimulatorEditor Win64 Development $project -WaitMutex -NoHotReloadFromIDE -MaxParallelActions=2 -NoUBA 2>&1 | Out-File "$out\Build.log" -Encoding utf8
        $code=$LASTEXITCODE
        $report=[IO.File]::ReadAllText("$out\Build.log")
        if ($code -or $report -notmatch 'Result: Succeeded' -or $report -notmatch 'Compile \[x64\]' -or $report -match '(warning|error)\s*(:|[A-Z]+[0-9]+)'){throw 'Review Build.log'}
    }
    if($RebuildAssets){
        & py -3.11 tools\gen_textures.py --upgrade-b
        if($LASTEXITCODE){throw 'Textures'}
        & py -3.11 tools\foliage_b.py
        if($LASTEXITCODE){throw 'Foliage'}
        & $Blender --background --factory-startup --python-exit-code 1 --python tools/build_upgrade_b.py *> "$out\Blender.log"
        if($LASTEXITCODE){throw 'Review Blender.log'}
        Invoke-ScenePython Reimport2 upgrade_b_textures DSB_TEXTURES_PASS -Rendering
        Invoke-ScenePython SurfaceFinal upgrade_b_surfaces DSB_SURFACES_PASS -Rendering
        Invoke-ScenePython Gear upgrade_b_gear DSB_GEAR_PASS -Rendering
        Invoke-ScenePython ModelsFinal upgrade_b_meshes DSB_MESHES_PASS
        Invoke-ScenePython AssembleFinal assemble_upgrade_b DSB_ASSEMBLY_PASS
    }
    if($Stage -in 'All','Readback'){Invoke-ScenePython Verify verify_formal_maps DS_VERIFY_PASS}
    if($Stage -in 'All','Automation'){
        Invoke-GameCheck Automation @('/Engine/Maps/Entry','-nullrhi','-nosound','-NoLoadingScreen','-ExecCmds=Automation RunTests Demolition;Quit','-TestExit=Automation Test Queue Empty',"-ReportExportPath=$out\Automation") 'TEST COMPLETE. EXIT CODE: 0'
    }
    if($Stage -in 'All','Audio'){
        foreach($key in 'BM','FC'){
            $map=if($key -eq 'BM'){'L_BritishMuseum'}else{'L_HallOfSupremeHarmony'}
            $opt=@("/Game/Demolition/Maps/$map",'-game','-RenderOffscreen','-windowed','-d3d12','-sm6','-ResX=1920','-ResY=1080','-UpgradeA','-UpgradeBAudio','-AudioMixer','-corelimit=6','-ExecCmds=t.MaxFPS 0,r.VSync 0,r.Streaming.PoolSize 8000,r.ScreenPercentage 100,au.DisableAppVolume 1')
            Invoke-GameCheck "Audio$key" $opt "DSA_PASS $key"
        }
    }
    if($Stage -in 'All','Measure'){& "$PSScriptRoot\measure_upgrade_b.ps1" -Engine $Engine}
    if($Stage -in 'All','Ring'){& "$PSScriptRoot\measure_upgrade_b.ps1" -Engine $Engine -Views ring_b -OnlyShots}
    if($Stage -in 'All','Windows'){
        Invoke-WindowCheck GameWindow 'DSB_PASS BM'
        Invoke-WindowCheck EditorWindow 'DSB_EDITOR_WINDOW_PASS'
        $checks=@('GameWindow','EditorWindow') | ForEach-Object {Get-Content "$out\$_.json" -Encoding UTF8 -Raw | ConvertFrom-Json}
        $checks | ConvertTo-Json -Depth 5 | Out-File "$out\window_check.json" -Encoding UTF8
    }
    if($Stage -in 'All','Report'){
        & py -3.11 tools\verify_upgrade_b.py
        if($LASTEXITCODE){throw 'Verification failed'}
    }
} finally {Pop-Location}
