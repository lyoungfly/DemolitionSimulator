[CmdletBinding()]
param(
    [string]$Engine = (Join-Path $env:USERPROFILE 'Epic Games\UE_5.9\Engine'),
    [switch]$RecompileProject,
    [switch]$BakeSamples,
    [switch]$SkipRender,
    [switch]$BuildOnly
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$project = Join-Path $projectRoot 'DemolitionSimulator.uproject'
$build = Join-Path $Engine 'Build\BatchFiles\Build.bat'
$editor = Join-Path $Engine 'Binaries\Win64\UnrealEditor-Cmd.exe'
$out = Join-Path $projectRoot 'Saved\Phase3'
New-Item -ItemType Directory -Path $out -Force | Out-Null
$summary = [ordered]@{}
function Write-DemolitionReport {
    $json = $summary | ConvertTo-Json -Depth 5
    if ($json.Length -gt 65536) { throw 'Unexpected report size' }
    [IO.File]::WriteAllText((Join-Path $out 'results.json'), $json, [Text.UTF8Encoding]::new($false))
}
function Invoke-DemolitionHost([string]$Name,[string[]]$Options,[string]$Marker) {
    $log = Join-Path $out "$Name.log"
    $timer = [Diagnostics.Stopwatch]::StartNew()
    Write-Output "Running $Name"
    & $editor $project @Options -unattended -nop4 -nosplash -nosound -NoCrashDialog -NoLiveCoding -NoAnalytics -UTF8Output "-abslog=$log" -stdout -FullStdOutLogOutput > (Join-Path $out "$Name.stdout")
    $code = $LASTEXITCODE
    $timer.Stop()
    $lines = [IO.File]::ReadAllLines($log)
    $found = @($lines | Select-String -Pattern $Marker)
    $fatal = @($lines | Select-String -Pattern 'Fatal error:|DS_SMOKE_FAIL|Ensure condition failed:|Traceback \(most recent call last\)')
    $summary[$Name] = [ordered]@{
        exit = $code
        seconds = [math]::Round($timer.Elapsed.TotalSeconds, 3)
        marker = @($found | ForEach-Object { $_.Line.ToString() })
        startup_condition_diagnostics = @($lines | Select-String -SimpleMatch 'LogAutomationTest: Error: Condition failed').Count
    }
    Write-DemolitionReport
    if ($code -ne 0 -or !$found.Count -or $fatal.Count) { throw "$Name failed. Inspect $log" }
    $found | ForEach-Object Line
}
Push-Location $projectRoot
try {
    if (!(Test-Path -LiteralPath $build) -or !(Test-Path -LiteralPath $editor)) { throw "UE 5.9 missing at $Engine" }
    if ($RecompileProject) {
        # Invalidate only project translation units, retaining the installed engine and its shared PCH.
        Get-ChildItem -LiteralPath (Join-Path $projectRoot 'Source') -Filter '*.cpp' -Recurse -File |
            ForEach-Object { $_.LastWriteTimeUtc = [DateTime]::UtcNow }
    }
    $watch = [Diagnostics.Stopwatch]::StartNew()
    & $build DemolitionSimulatorEditor Win64 Development $project -WaitMutex 2>&1 |
        Out-File -LiteralPath (Join-Path $out 'Build.log') -Encoding UTF8
    $exitCode = $LASTEXITCODE
    $watch.Stop()
    $ubt = Join-Path $env:LOCALAPPDATA 'UnrealBuildTool\Log.txt'
    Copy-Item -LiteralPath $ubt -Destination (Join-Path $out 'UBT.log') -Force
    $lines = [IO.File]::ReadAllLines((Join-Path $out 'Build.log'))
    $summary.Build = [ordered]@{
        exit = $exitCode
        seconds = [math]::Round($watch.Elapsed.TotalSeconds, 3)
        details = @($lines | Where-Object { $_ -match 'Using Visual Studio|Total time in|Result:|action\(s\)' } | ForEach-Object { $_.ToString() })
        compiler_errors = @($lines | Select-String -Pattern 'error (C|LNK)[0-9]+|Error:').Count
        compiler_warnings = @($lines | Select-String -Pattern 'warning (C|LNK)[0-9]+|Warning:').Count
    }
    Write-DemolitionReport
    $summary.Build.details
    if ($exitCode -ne 0 -or $summary.Build.compiler_errors) { throw 'Build failed, see Saved/Phase3/Build.log' }
    if ($BuildOnly) { return }
    $python = (Join-Path $projectRoot 'Content\Python').Replace('\','/')
    Invoke-DemolitionHost 'Reflection' @('-run=pythonscript',"-script=$python/phase3_probe.py",'-nullrhi') 'DS_REFLECTION_PASS'
    if ($BakeSamples) {
        Invoke-DemolitionHost 'Bake' @('-run=pythonscript',"-script=$python/phase3_bake.py",'-AllowCommandletRendering','-RenderOffscreen','-d3d11','-sm5') 'DS_BAKE_PASS'
        Invoke-DemolitionHost 'LevelCreate' @("-ExecutePythonScript=$python/phase3_level_check.py",'-nullrhi') 'DS_LEVEL_PASS'
        Invoke-DemolitionHost 'LevelReopen' @("-ExecutePythonScript=$python/phase3_level_check.py",'-nullrhi') 'DS_RELOAD_PASS'
    }
    $report = Join-Path $out 'Automation'
    Invoke-DemolitionHost 'Automation' @('-nullrhi','-NoLoadingScreen','-ExecCmds=Automation RunTests Demolition;Quit','-TestExit=Automation Test Queue Empty',"-ReportExportPath=$report") 'TEST COMPLETE. EXIT CODE: 0'
    $tests = Get-Content -LiteralPath (Join-Path $report 'index.json') -Encoding UTF8 -Raw | ConvertFrom-Json
    $summary.Cases = @($tests.tests | Select-Object fullTestPath,state,errors,warnings)
    if ($tests.succeeded -lt 8 -or $tests.failed -or $tests.notRun -or $tests.succeededWithWarnings) { throw 'Check automation/index.json' }
    Invoke-DemolitionHost 'Smoke' @('/Engine/Maps/Entry','-game','-nullrhi','-DemolitionSmoke','-ExecCmds=t.MaxFPS 75') 'DS_SMOKE_PASS'
    if (!$SkipRender) {
        $started = [DateTime]::UtcNow
        Invoke-DemolitionHost 'Render' @('/Engine/Maps/Entry','-game','-RenderOffscreen','-d3d11','-sm5','-windowed','-ResX=1440','-ResY=810','-DemolitionSmoke','-DemolitionShots','-ExecCmds=t.MaxFPS 60') 'DS_SMOKE_PASS'
        foreach ($image in '01_Worker.png','02_Shop.png','03_Excavator.png','04_Impact.png') {
            $file = Get-Item -LiteralPath (Join-Path $out $image)
            if ($file.LastWriteTimeUtc -lt $started -or $file.Length -lt 4096) { throw "Missing current capture $image" }
        }
    }
    $summary.passed = $true
    Write-DemolitionReport
    Write-Output "PHASE3_VERIFIED $out"
}
finally { Pop-Location }
