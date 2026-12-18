param([ValidateSet('BM','WH','FC','Automation')][string]$Map='BM',[ValidatePattern('^[a-zA-Z0-9_]+$')][string]$Tape='',[string]$Engine=(Join-Path $env:USERPROFILE 'Epic Games\UE_5.9\Engine'))
$ErrorActionPreference='Stop'
$root=Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$dest=Join-Path $root 'Trailer\logs'
if (!$Tape) {$Tape=$Map}
$project=Join-Path $root 'DemolitionSimulator.uproject'
$exe=Join-Path $Engine 'Binaries\Win64\UnrealEditor-Cmd.exe'
$levels=@{BM='L_BritishMuseum'; WH='L_WhiteHouse'; FC='L_HallOfSupremeHarmony'}
$log=Join-Path $dest "$Tape.log"
if ($Map -eq 'Automation') {
    . "$root\tools\launch_common.ps1"
    $language=Get-DemolitionEditorLanguage -Root $root
    $options=@('/Engine/Maps/Entry','-nullrhi','-nosound','-NoLoadingScreen','-DisablePlugins=AIAssistant,AllToolsets,TextureGraph,TextureGraphToolset,ModelContextProtocol,MCPClientToolset,LiveDebugViewMcp','-language=en',"-ExecCmds=LANGUAGE=$language,Automation RunTests Demolition;Quit",'-TestExit=Automation Test Queue Empty',"-ReportExportPath=$dest\Automation")
    $marker='TEST COMPLETE. EXIT CODE: 0'
} else {
    $options=@("/Game/Demolition/Maps/$($levels[$Map])",'-game','-DemolitionTrailer',"-DSTape=$Tape",'-d3d12','-sm6','-windowed','-RenderOffscreen','-ResX=1920','-ResY=1080','-ForceRes','-benchmark','-FPS=30','-nosound','-NoScreenMessages','-ExecCmds=t.MaxFPS 0,r.VSync 0,r.Streaming.PoolSize 4800,r.ScreenshotDelegate 1')
    $marker="DST_PASS $Map"
}
$ueArgs=@($project)+$options+@('-NoLiveCoding','-NoAnalytics','-UTF8Output','-nop4','-nosplash','-unattended','-NoCrashDialog',"-abslog=$log")
$quoted=$ueArgs | ForEach-Object {'"'+$_+'"'}
$proc=Start-Process -FilePath $exe -WorkingDirectory $root -ArgumentList $quoted -WindowStyle Hidden -PassThru
$null=$proc.Handle
Write-Output "UE $Map $Tape pid=$($proc.Id)"
$proc.WaitForExit()
$lines=[io.file]::ReadAllText($log)
$ok=($proc.ExitCode -eq 0 -and $lines.Contains($marker) -and $lines -notmatch 'DS5_FAIL|Fatal error:|GPU Crashed|Ensure condition failed|Failed to compile Material|Log\w+: Error:|Warning:.*(\[VSM\]|Virtual Shadow Map|Non-Nanite Marking Job Queue)')
[ordered]@{id=$Tape;map=$Map;exit=$proc.ExitCode;pid=$proc.Id;passed=$ok;args=$ueArgs} | ConvertTo-Json | Set-Content -Encoding UTF8 -LiteralPath "$dest\$Tape.session.json"
Select-String -Path $log -Pattern 'DST_DEVICE|DS5_FAIL|DST_AIM|DST_ROLL|DST_CUT|DST_WAVE|DST_PASS|TEST COMPLETE|Log\w+: Error:|Ensure condition failed' | ForEach-Object { $_.Line }
if (!$ok) {throw "Review $log"}
