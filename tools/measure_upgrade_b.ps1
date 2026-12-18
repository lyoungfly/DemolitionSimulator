[CmdletBinding()]
param([string]$Engine=(Join-Path $env:USERPROFILE 'Epic Games\UE_5.9\Engine'),
      [ValidateSet('BM','WH','FC')][string[]]$Maps=@('BM','WH','FC'),
      [ValidatePattern('^[a-zA-Z0-9_]+$')][string]$Views='views_b',
      [switch]$OnlyShots)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$out=Join-Path $root 'Saved\UpgradeB'
$exe=Join-Path $Engine 'Binaries\Win64\UnrealEditor-Cmd.exe'
$mapNames=@{ BM='L_BritishMuseum'; WH='L_WhiteHouse'; FC='L_HallOfSupremeHarmony' }
$bad='Fatal error:|GPU Crashed|DS5_FAIL|Ensure condition failed|Failed to compile Material|LogShaderCompilers: Error|LogMaterial: Error|missing usage flag|Default Material will be used in game|LogD3D12RHI: Error'
foreach ($code in $Maps) {
    $name=if($OnlyShots){"$Views-$code"}else{"Lumen$code"}
    $log=Join-Path $out "$name.log"
    $flag=Join-Path $out "$code.sampling"
    if(Test-Path -LiteralPath $flag){throw "Stale sampling marker $flag"}
    if(!$OnlyShots){
        $before = & nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used,memory.total,driver_version --format=csv,noheader,nounits
        $before | Out-File "$out\$($code)_gpu_before.csv" -Encoding utf8
    }
    $argsUE=@(('"'+$root+'\DemolitionSimulator.uproject"'),"/Game/Demolition/Maps/$($mapNames[$code])",
        '-game','-windowed','-RenderOffscreen','-d3d12','-sm6','-ResX=1920','-ResY=1080','-UpgradeB',
        "-DSBViews=$Views",'-AudioMixer','-NoLiveCoding','-unattended','-nop4','-nosplash','-NoCrashDialog','-NoAnalytics',
        '-UTF8Output',('"-abslog='+$log+'"'),'"-ExecCmds=t.MaxFPS 0,r.VSync 0,r.Streaming.PoolSize 8000,au.DisableAppVolume 1"')
    if ($OnlyShots){$argsUE+='-DSBNoPerf'}
    $samples=New-Object System.Collections.Generic.List[object]
    $proc=Start-Process -FilePath $exe -WorkingDirectory $root -ArgumentList $argsUE -WindowStyle Hidden -PassThru
    $filter="Name LIKE 'pid_$($proc.Id)_%'"
    $started=[datetime]::UtcNow
    while(!$proc.HasExited) {
        if(!$OnlyShots -and ([datetime]::UtcNow-$started).TotalSeconds -gt 2){
            $during=Test-Path -LiteralPath $flag
            $counters=@(Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory -Filter $filter)
            if($counters.Count){
                $total=(& nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | Select-Object -First 1)
                $samples.Add([pscustomobject]@{
                    utc=[datetime]::UtcNow.ToString('o')
                    pid=$proc.Id
                    measuring=($during -and (Test-Path -LiteralPath $flag))
                    dedicated_MiB=[math]::Round(($counters | Measure-Object -Property DedicatedUsage -Sum).Sum/1MB,2)
                    shared_MiB=[math]::Round(($counters | Measure-Object -Property SharedUsage -Sum).Sum/1MB,2)
                    board_MiB=[int]$total
                })
            }
        }
        Start-Sleep -Milliseconds 400
        $proc.Refresh()
    }
    $proc.WaitForExit()
    if(!$OnlyShots){$samples | Export-Csv -LiteralPath "$out\$($code)_memory.csv" -NoTypeInformation -Encoding UTF8}
    $lines=[IO.File]::ReadAllText($log)
    if ($proc.ExitCode -ne 0 -or !$lines.Contains("DSB_PASS $code") -or $lines -match $bad){throw "Review $log"}
    Write-Output "$name completed, pid $($proc.Id), memory samples $($samples.Count)"
}
