[CmdletBinding()]
param(
    [string]$Engine = (Join-Path $env:USERPROFILE 'Epic Games\UE_5.9\Engine'),
    [switch]$ForceCompile
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$project = Join-Path $root 'DemolitionSimulator.uproject'
$out = Join-Path $root 'Saved\Phase5'
$editor = Join-Path $Engine 'Binaries\Win64\UnrealEditor-Cmd.exe'
$build = Join-Path $Engine 'Build\BatchFiles\Build.bat'
$python = Join-Path $Engine 'Binaries\ThirdParty\Python3\3.13\Win64\python.exe'
$verify = (Join-Path $root 'Content\Python\verify_formal_maps.py').Replace('\','/')
$auto = Join-Path $out 'Automation'
New-Item -ItemType Directory -Path $out -Force | Out-Null
$summary = [ordered]@{ passed=$false; started=[DateTime]::UtcNow.ToString('o') }
function Save-Phase5Status {
    [IO.File]::WriteAllText((Join-Path $out 'results.json'), ($summary | ConvertTo-Json -Depth 6), [Text.UTF8Encoding]::new($false))
}
function Get-CareerHashes {
    foreach ($n in 0,1) {
        $path = Join-Path $root "Saved\SaveGames\DS_Career_$n.sav"
        if (Test-Path -LiteralPath $path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash }
        else { 'absent' }
    }
}
function Invoke-Phase5Session([string]$Name,[string[]]$Options,[string]$Marker) {
    $log = Join-Path $out "$Name.log"
    $start = [DateTime]::UtcNow
    $timer = [Diagnostics.Stopwatch]::StartNew()
    Write-Output "Starting $Name"
    & $editor $project @Options -unattended -nop4 -nosplash -nosound -NoCrashDialog -NoLiveCoding -NoAnalytics -UTF8Output "-abslog=$log" -stdout -FullStdOutLogOutput > (Join-Path $out "$Name.stdout")
    $exit = $LASTEXITCODE
    $lines = [IO.File]::ReadAllLines($log)
    $hits = @($lines | Select-String -SimpleMatch $Marker)
    $bad = @($lines | Select-String -Pattern 'DS5_FAIL|Fatal error:|Ensure condition failed:|Traceback \(most recent call last\)|Failed to compile Material|LogShaderCompilers: Error:|LogPhysics: Error:|LogLinker: Warning:.*Demolition')
    $summary[$Name] = [ordered]@{
        exit=$exit; seconds=[math]::Round($timer.Elapsed.TotalSeconds,3)
        failures=$bad.Count
        startup_condition_diagnostics=@($lines | Select-String -SimpleMatch 'LogAutomationTest: Error: Condition failed').Count
        markers=@($hits | ForEach-Object Line)
    }
    Save-Phase5Status
    if ($exit -ne 0 -or !$hits.Count -or $bad.Count -or (Get-Item -LiteralPath $log).LastWriteTimeUtc -lt $start) {
        $bad | Select-Object -Last 4 | ForEach-Object Line
        throw "$Name failed. See $log"
    }
    $hits | ForEach-Object Line
}
Push-Location $root
try {
    $summary.career_before = @(Get-CareerHashes)
    Save-Phase5Status
    if ($ForceCompile) {
        Get-ChildItem -LiteralPath (Join-Path $root 'Source') -Recurse -File -Filter '*.cpp' |
            ForEach-Object { $_.LastWriteTimeUtc=[DateTime]::UtcNow }
    }
    $timer = [Diagnostics.Stopwatch]::StartNew()
    & $build DemolitionSimulatorEditor Win64 Development $project -WaitMutex 2>&1 |
        Out-File -LiteralPath (Join-Path $out 'Build.log') -Encoding UTF8
    $exit = $LASTEXITCODE
    Copy-Item -LiteralPath (Join-Path $env:LOCALAPPDATA 'UnrealBuildTool\Log.txt') -Destination (Join-Path $out 'UBT.log') -Force
    $lines = [IO.File]::ReadAllLines((Join-Path $out 'Build.log'))
    $summary.Build = [ordered]@{
        exit=$exit; seconds=[math]::Round($timer.Elapsed.TotalSeconds,3)
        errors=@($lines | Select-String -Pattern 'error (C|LNK|MSB|CS)[0-9]+|Error:').Count
        warnings=@($lines | Select-String -Pattern 'warning (C|LNK|MSB|CS)[0-9]+|Warning:').Count
        compiled=@($lines | Select-String -SimpleMatch 'Compile [x64]').Count
        details=@($lines | Select-String -Pattern 'Result:|Total time in|action\(s\)' | ForEach-Object Line)
    }
    Save-Phase5Status
    if ($exit -ne 0 -or $summary.Build.errors -or $summary.Build.warnings -or
        !($lines -match 'Result: Succeeded') -or ($ForceCompile -and !$summary.Build.compiled)) { throw 'Check Build.log' }
    Invoke-Phase5Session 'Automation' @('/Engine/Maps/Entry','-nullrhi','-NoLoadingScreen','-ExecCmds=Automation RunTests Demolition;Quit','-TestExit=Automation Test Queue Empty',"-ReportExportPath=$auto") 'TEST COMPLETE. EXIT CODE: 0'
    Invoke-Phase5Session 'Verify' @('/Engine/Maps/Entry',"-ExecutePythonScript=$verify",'-DemolitionReadback5','-nullrhi') 'DS_VERIFY_PASS'
    $summary.live_started = [DateTime]::UtcNow.ToString('o')
    Invoke-Phase5Session 'Career' @('/Game/Demolition/Maps/L_BritishMuseum','-game','-RenderOffscreen','-windowed','-d3d11','-sm5','-ResX=1600','-ResY=900','-DemolitionPhase5','-ExecCmds=t.MaxFPS 0,r.VSync 0,r.Streaming.PoolSize 3500,r.ScreenPercentage 100') 'DS5_PASS'
    $summary.career_after = @(Get-CareerHashes)
    Save-Phase5Status
    & $python (Join-Path $PSScriptRoot 'report_phase5.py')
    if ($LASTEXITCODE) { throw 'Report validation failed' }
    $summary.passed = $true
    $summary.ended = [DateTime]::UtcNow.ToString('o')
    Save-Phase5Status
    Write-Output 'PHASE5_VERIFIED'
}
finally { Pop-Location }
