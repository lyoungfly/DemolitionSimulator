[CmdletBinding()]
param(
    [string]$Engine=(Join-Path $env:USERPROFILE 'Epic Games\UE_5.9\Engine'),
    [ValidateSet('All','Build','Automation','Verify','Career','Ring','Audio','Windows','Report')][string]$Stage='All',
    [ValidateSet('BM','WH','FC')][string[]]$Maps=@('BM','WH','FC'),
    [ValidateSet('BM','WH','FC','DX11','Editor')][string[]]$Windows=@('BM','WH','FC','DX11','Editor')
)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot 'launch_common.ps1')
$out=Join-Path $root 'Saved\UpgradeC'
$project=Join-Path $root 'DemolitionSimulator.uproject'
$exe=Join-Path $Engine 'Binaries\Win64\UnrealEditor-Cmd.exe'
$language=Get-DemolitionEditorLanguage -Root $root
$levels=@{BM='L_BritishMuseum'; WH='L_WhiteHouse'; FC='L_HallOfSupremeHarmony'}
$bad='DS5_FAIL|Fatal error:|GPU Crashed|Ensure condition failed|Traceback \(most recent call last\)|Failed to compile Material|missing usage flag|Default Material will be used in game|Log\w+: Error:|Warning:.*(\[VSM\]|Virtual Shadow Map|Non-Nanite Marking Job Queue)'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$archive=Join-Path $root ('Saved\PreUpgradeC\Runs\'+(Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
function Backup-ValidationLog([string]$Name) {
    foreach ($ext in 'log','session.json') {
        $path=Join-Path $out "$Name.$ext"
        if (Test-Path -LiteralPath $path -PathType Leaf) {
            New-Item -ItemType Directory -Path $archive -Force | Out-Null
            Move-Item -LiteralPath $path -Destination $archive
        }
    }
}
function Write-SessionResult([string]$Name,$Process,[string]$Marker,$Titles,[double]$Duration) {
    $log=[IO.File]::ReadAllText("$out\$Name.log")
    $record=[ordered]@{name=$Name;pid=$Process.Id;exit=$Process.ExitCode;seconds=[math]::Round($Duration,2)
        windows=$Titles;marker=$Marker;passed=($Process.ExitCode -eq 0 -and $log.Contains($Marker) -and $log -notmatch $bad)}
    if ($Name -like 'Window_*' -and !$Titles.Count){$record.passed=$false}
    $record | ConvertTo-Json -Depth 5 | Set-Content "$out\$Name.session.json" -Encoding UTF8
    if (!$record.passed) {throw "Inspect $Name.log"}
    Write-Output "$Name $Marker ($($record.seconds)s)"
}
function Invoke-Validation([string]$Name,[string[]]$Options,[string]$Marker) {
    Backup-ValidationLog $Name
    $watch=[Diagnostics.Stopwatch]::StartNew()
    # The automation and readback processes need no texture-authoring or MCP tools.
    if ($Options -notcontains '-game') {
        $Options+='-DisablePlugins=AIAssistant,AllToolsets,TextureGraph,TextureGraphToolset,ModelContextProtocol,MCPClientToolset,LiveDebugViewMcp'
        if ($language -match '^zh([-_]|$)') {
            $Options+='-language=en'
            $cmd=$Options | Where-Object {$_ -like '-ExecCmds=*'} | Select-Object -First 1
            $restore="LANGUAGE=$language"
            if ($cmd) {$Options=@($Options | Where-Object {$_ -ne $cmd});$restore+=','+$cmd.Substring(10)}
            $Options+="-ExecCmds=$restore"
        }
    }
    $ueArgs=@($project)+$Options+@('-NoLiveCoding','-NoAnalytics','-UTF8Output','-nop4','-nosplash','-unattended','-NoCrashDialog',"-abslog=$out\$Name.log")
    $quoted=$ueArgs | ForEach-Object {'"'+$_+'"'}
    $proc=Start-Process -FilePath $exe -WorkingDirectory $root -ArgumentList $quoted -WindowStyle Hidden -PassThru
    $null=$proc.Handle
    $samples=New-Object System.Collections.Generic.List[object]
    $filter="Name LIKE 'pid_$($proc.Id)_%'"
    while (!$proc.HasExited) {
        if ($Name -eq 'Career' -and $watch.Elapsed.TotalSeconds -ge 3) {
            $phase='live'
            foreach ($map in 'BM','WH','FC') {if(Test-Path -LiteralPath "$out\$map.sampling"){$phase=$map}}
            $data=@(Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory -Filter $filter)
            if ($data.Count -and ($phase -eq 'live' -or (Test-Path -LiteralPath "$out\$phase.sampling"))) {
                $samples.Add([pscustomobject]@{utc=[DateTime]::UtcNow.ToString('o');pid=$proc.Id;phase=$phase
                    dedicated_MiB=[math]::Round(($data|Measure-Object -Property DedicatedUsage -Sum).Sum/1MB,2)
                    shared_MiB=[math]::Round(($data|Measure-Object -Property SharedUsage -Sum).Sum/1MB,2)})
            }
        }
        if ($watch.Elapsed.TotalMinutes -gt 18) {throw "$Name timed out. Check PID $($proc.Id)"}
        Start-Sleep -Milliseconds 350
        $proc.Refresh()
    }
    $proc.WaitForExit()
    if ($samples.Count) {$samples | Export-Csv -NoTypeInformation -Encoding UTF8 -LiteralPath "$out\memory.csv"}
    Write-SessionResult $Name $proc $Marker @{} $watch.Elapsed.TotalSeconds
}
function Test-Launcher([string]$Mode) {
    Backup-ValidationLog "Window_$Mode"
    $watch=[Diagnostics.Stopwatch]::StartNew()
    $params=@{Engine=$Engine; VerifyStartup=$true; UpgradeC=$true}
    if ($Mode -eq 'Editor') {
        $launch=& "$PSScriptRoot\open_editor.ps1" @params
        $marker='DSB_EDITOR_WINDOW_PASS'
    } else {
        if ($Mode -eq 'DX11') {$params.LegacyDX11=$true}
        if ($Mode -in 'WH','FC') {$params.Map=$Mode}
        $launch=& "$PSScriptRoot\play_game.ps1" @params
        $marker=if($Mode -eq 'DX11'){'DSB_PASS BM'}else{"DSB_PASS $Mode"}
    }
    $proc=Get-Process -Id $launch.Id
    $null=$proc.Handle
    $titles=@{}
    while (!$proc.HasExited) {
        $proc.Refresh()
        if ($proc.MainWindowHandle -ne 0 -and $proc.MainWindowTitle) {$titles[$proc.MainWindowTitle]=[int64]$proc.MainWindowHandle}
        if ($watch.Elapsed.TotalSeconds -gt 420) {throw "Check launch PID $($proc.Id)"}
        Start-Sleep -Milliseconds 250
    }
    $proc.WaitForExit()
    Write-SessionResult "Window_$Mode" $proc $marker $titles $watch.Elapsed.TotalSeconds
}
Push-Location $root
try {
    if ($Stage -in 'All','Build') {
        Backup-ValidationLog Build
        Get-ChildItem -LiteralPath Source -Filter '*.cpp' -Recurse -File | ForEach-Object {$_.LastWriteTimeUtc=[datetime]::UtcNow}
        & "$Engine\Build\BatchFiles\Build.bat" DemolitionSimulatorEditor Win64 Development $project -WaitMutex -NoHotReloadFromIDE -MaxParallelActions=4 2>&1 | Out-File "$out\Build.log" -Encoding utf8
        if ($LASTEXITCODE -or [IO.File]::ReadAllText("$out\Build.log") -notmatch 'Result: Succeeded') {throw 'Check Build.log'}
    }
    if ($Stage -in 'All','Automation') {
        Invoke-Validation Automation @('/Engine/Maps/Entry','-nullrhi','-nosound','-NoLoadingScreen','-ExecCmds=Automation RunTests Demolition;Quit','-TestExit=Automation Test Queue Empty',"-ReportExportPath=$out\Automation") 'TEST COMPLETE. EXIT CODE: 0'
    }
    if ($Stage -in 'All','Verify') {
        $script=(Join-Path $root 'Content\Python\verify_formal_maps.py').Replace('\','/')
        Invoke-Validation Verify @('/Engine/Maps/Entry',"-ExecutePythonScript=$script",'-UpgradeBReadback','-UpgradeCReadback','-nullrhi','-nosound') 'DS_VERIFY_PASS'
    }
    $render=@('-game','-RenderOffscreen','-windowed','-d3d12','-sm6','-ResX=1920','-ResY=1080','-UpgradeC','-AudioMixer','-ExecCmds=t.MaxFPS 0,r.VSync 0,r.Streaming.PoolSize 8000,au.DisableAppVolume 1')
    if ($Stage -in 'All','Career') {
        Invoke-Validation Career (@('/Game/Demolition/Maps/L_BritishMuseum','-DemolitionPhase5')+$render) 'DS5_PASS'
    }
    if ($Stage -in 'All','Ring') {
        foreach ($k in $Maps) {
            Invoke-Validation "Ring_$k" (@("/Game/Demolition/Maps/$($levels[$k])",'-UpgradeB','-DSBNoPerf','-DSBViews=ring_c')+$render) "DSB_PASS $k"
        }
    }
    if ($Stage -in 'All','Audio') {
        New-Item -ItemType Directory -Force -Path "$out\Audio" | Out-Null
        foreach ($k in 'BM','FC') {
            Invoke-Validation "Audio_$k" (@("/Game/Demolition/Maps/$($levels[$k])",'-UpgradeA','-UpgradeBAudio','-corelimit=6')+$render) "DSA_PASS $k"
        }
    }
    if ($Stage -in 'All','Windows') {
        foreach ($k in $Windows) {Test-Launcher $k}
    }
    if ($Stage -in 'All','Report') {
        & "$PSScriptRoot\compare_upgrade_c.ps1"
        & py -3.11 -X utf8 "$PSScriptRoot\verify_upgrade_c.py"
        if($LASTEXITCODE){throw 'Final report validation failed'}
    }
} finally { Pop-Location }
