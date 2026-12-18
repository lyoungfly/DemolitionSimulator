[CmdletBinding()]
param(
    [ValidateSet('BM','WH','FC')][string]$Map,
    [ValidateRange(640,16384)][int]$ResX = 1920,
    [ValidateRange(360,8640)][int]$ResY = 1080,
    [switch]$Fullscreen,[switch]$Borderless,[switch]$LegacyDX11,[switch]$VerifyStartup,[switch]$UpgradeC,
    [string]$Engine = (Join-Path $env:USERPROFILE 'Epic Games\UE_5.9\Engine')
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'launch_common.ps1')
$root = Split-Path -Parent $PSScriptRoot
$editor = Get-DemolitionEditor -Engine $Engine -Root $root
$project = Join-Path $root 'DemolitionSimulator.uproject'
$maps = @{ BM='L_BritishMuseum'; WH='L_WhiteHouse'; FC='L_HallOfSupremeHarmony' }
# Entry delegates the CRC-checked two-slot choice to the game's save subsystem.
$level = '/Game/Demolition/Maps/L_BritishMuseum'
if ($Map) { $level = '/Game/Demolition/Maps/' + $maps[$Map] }
elseif ((Test-Path -LiteralPath (Join-Path $root 'Saved\SaveGames\DS_Career_0.sav')) -or
        (Test-Path -LiteralPath (Join-Path $root 'Saved\SaveGames\DS_Career_1.sav'))) { $level = '/Engine/Maps/Entry' }
if ($Fullscreen -and $Borderless) { throw 'Select one window mode.' }
$options = @(('"'+$project+'"'), $level, '-game', "-ResX=$ResX", "-ResY=$ResY",
             '-nosplash', '-NoLiveCoding', '-NoP4', '"-ExecCmds=r.Streaming.PoolSize 8000"')
if ($Fullscreen) { $options+='-fullscreen' } else { $options+='-windowed' }
if ($Borderless) {
    # GameEngine.cpp reads the project setting when it constructs the Slate window.
    $options+='-ini:Game:[/Script/EngineSettings.GeneralProjectSettings]:bUseBorderlessWindow=True'
}
if ($LegacyDX11) { $options+=@('-d3d11','-sm5') } else { $options+=@('-d3d12','-sm6') }
if ($VerifyStartup) {
    $log='UpgradeB\GameWindow'
    if ($UpgradeC) {
        $options+='-UpgradeC'
        $name=if($LegacyDX11){'DX11'}elseif($Map){$Map}else{'BM'}
        $log='UpgradeC\Window_'+$name
    }
    $options+=@('-UpgradeBWindow','-unattended',('"-abslog='+$root+'\Saved\'+$log+'.log"'))
}
Start-Process -FilePath $editor -ArgumentList $options -WorkingDirectory $root -WindowStyle Normal -PassThru |
    Select-Object Id,ProcessName
