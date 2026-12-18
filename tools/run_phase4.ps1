[CmdletBinding()]
param(
    [string]$Engine = (Join-Path $env:USERPROFILE 'Epic Games\UE_5.9\Engine'),
    [switch]$ForceCompile,
    [switch]$VerifyOnly,
    [switch]$SkipRender
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$project = Join-Path $root 'DemolitionSimulator.uproject'
$python = (Join-Path $root 'Content\Python').Replace('\','/')
$out = Join-Path $root 'Saved\Phase4'
$editor = Join-Path $Engine 'Binaries\Win64\UnrealEditor-Cmd.exe'
$build = Join-Path $Engine 'Build\BatchFiles\Build.bat'
New-Item -ItemType Directory -Path $out -Force | Out-Null
$summary = [ordered]@{ passed=$false; started=[DateTime]::Now.ToString('o') }
function Save-FormalSummary {
    [IO.File]::WriteAllText((Join-Path $out 'results.json'), ($summary | ConvertTo-Json -Depth 6), [Text.UTF8Encoding]::new($false))
}
function Invoke-FormalSession([string]$Name,[string[]]$Options,[string]$Marker) {
    $log = Join-Path $out "$Name.log"
    $started = [DateTime]::UtcNow
    $watch = [Diagnostics.Stopwatch]::StartNew()
    Write-Output "Starting $Name"
    & $editor $project @Options -unattended -nop4 -nosplash -nosound -NoCrashDialog -NoLiveCoding -NoAnalytics -UTF8Output "-abslog=$log" -stdout -FullStdOutLogOutput > (Join-Path $out "$Name.stdout")
    $code = $LASTEXITCODE
    $lines = [IO.File]::ReadAllLines($log)
    $markers = @($lines | Select-String -Pattern $Marker)
    $errors = @($lines | Select-String -Pattern 'Fatal error:|DS_FORMAL_FAIL|Ensure condition failed:|Traceback \(most recent call last\)|Failed to compile Material|LogShaderCompilers: Error:|LogPhysics: Error:|LogLinker: Warning:.*Demolition')
    $summary[$Name] = [ordered]@{
        exit=$code; seconds=[math]::Round($watch.Elapsed.TotalSeconds,3)
        markers=@($markers | ForEach-Object Line)
        startup_condition_diagnostics=@($lines | Select-String -SimpleMatch 'LogAutomationTest: Error: Condition failed').Count
        failures=$errors.Count
    }
    Save-FormalSummary
    if ($code -ne 0 -or !$markers.Count -or $errors.Count -or (Get-Item -LiteralPath $log).LastWriteTimeUtc -lt $started) {
        throw "$Name failed. See $log"
    }
    $markers | ForEach-Object Line
}
Push-Location $root
try {
    if (!(Test-Path -LiteralPath $editor)) { throw "UE 5.9 missing at $Engine" }
    if (!$VerifyOnly) {
        if ($ForceCompile) {
            Get-ChildItem -LiteralPath (Join-Path $root 'Source') -File -Recurse -Filter '*.cpp' |
                ForEach-Object { $_.LastWriteTimeUtc=[DateTime]::UtcNow }
        }
        $timer = [Diagnostics.Stopwatch]::StartNew()
        & $build DemolitionSimulatorEditor Win64 Development $project -WaitMutex 2>&1 |
            Out-File -LiteralPath (Join-Path $out 'Build.log') -Encoding UTF8
        $code = $LASTEXITCODE
        Copy-Item -LiteralPath (Join-Path $env:LOCALAPPDATA 'UnrealBuildTool\Log.txt') -Destination (Join-Path $out 'UBT.log') -Force
        $lines = [IO.File]::ReadAllLines((Join-Path $out 'Build.log'))
        $summary.Build = [ordered]@{
            exit=$code; seconds=[math]::Round($timer.Elapsed.TotalSeconds,3)
            errors=@($lines | Select-String -Pattern 'error (C|LNK)[0-9]+|Error:').Count
            warnings=@($lines | Select-String -Pattern 'warning (C|LNK)[0-9]+|Warning:').Count
            details=@($lines | Select-String -Pattern 'Result:|Total time in|action\(s\)' | ForEach-Object Line)
        }
        Save-FormalSummary
        if ($code -ne 0 -or $summary.Build.errors -or $summary.Build.warnings) { throw 'Build failed. See Build.log' }
        $options = @('-run=pythonscript',"-script=$python/import_landmarks.py",'-AllowCommandletRendering','-RenderOffscreen','-d3d11','-sm5')
        Invoke-FormalSession 'Import' $options 'DS_IMPORT_PASS'
        Copy-Item -LiteralPath (Join-Path $out 'import_report.json') -Destination (Join-Path $out 'import_before_replay.json') -Force
        Invoke-FormalSession 'ImportAgain' $options 'DS_IMPORT_PASS'
        $replay=Get-Content -LiteralPath (Join-Path $out 'import_report.json') -Raw -Encoding UTF8 | ConvertFrom-Json
        if (!$replay.passed -or $replay.reused.meshes -ne 1289 -or $replay.reused.textures -ne 193 -or
            $replay.reused.instances -ne 62 -or $replay.reused.data_assets -ne 2 -or @($replay.created_or_updated.PSObject.Properties).Count -gt 0) {
            throw 'Import was not idempotent'
        }
        Invoke-FormalSession 'Assembly' @('/Engine/Maps/Entry',"-ExecutePythonScript=$python/assemble_formal_maps.py",'-nullrhi') 'DS_ASSEMBLY_PASS'
    }
    Invoke-FormalSession 'Verify' @('/Engine/Maps/Entry',"-ExecutePythonScript=$python/verify_formal_maps.py",'-nullrhi') 'DS_VERIFY_PASS'
    $verify=Get-Content -LiteralPath (Join-Path $out 'verify_formal_maps.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    if (!$verify.passed -or $verify.process -eq $verify.assembly_process) { throw 'Independent readback failed' }
    $auto=Join-Path $out 'Automation'
    Invoke-FormalSession 'Automation' @('/Engine/Maps/Entry','-nullrhi','-NoLoadingScreen','-ExecCmds=Automation RunTests Demolition;Quit','-TestExit=Automation Test Queue Empty',"-ReportExportPath=$auto") 'TEST COMPLETE. EXIT CODE: 0'
    $tests=Get-Content -LiteralPath (Join-Path $auto 'index.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($tests.succeeded -lt 8 -or $tests.failed -or $tests.notRun -or $tests.succeededWithWarnings) { throw 'Automation failed' }
    $summary.Cases=$tests.succeeded
    Invoke-FormalSession 'Career' @('-game','-nullrhi','-DemolitionFormalCheck','-ExecCmds=t.MaxFPS 90') 'DS_FORMAL_PASS'
    Invoke-FormalSession 'Walk' @('-game','-nullrhi','-DemolitionFormalCheck','-DemolitionWalkCheck','-ExecCmds=t.MaxFPS 75') 'DS_WALK_PASS'
    if (!$SkipRender) {
        $start=[DateTime]::UtcNow
        Invoke-FormalSession 'Render' @('-game','-RenderOffscreen','-windowed','-d3d11','-sm5','-ResX=1600','-ResY=900','-DemolitionFormalCheck','-DemolitionLoadShots','-ExecCmds=t.MaxFPS 60,r.Streaming.PoolSize 3500') 'DS_FORMAL_SHOTS_PASS'
        foreach ($name in 'L_BritishMuseum','L_WhiteHouse','L_HallOfSupremeHarmony') {
            $file = Get-Item -LiteralPath (Join-Path $out "$name.png")
            if ($file.Length -lt 4096 -or $file.LastWriteTimeUtc -lt $start) { throw "Missing current image $name" }
        }
    }
    $summary.passed=$true
    $summary.ended=[DateTime]::Now.ToString('o')
    Save-FormalSummary
    Write-Output 'PHASE4_VERIFIED'
}
finally { Pop-Location }

