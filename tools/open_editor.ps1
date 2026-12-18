[CmdletBinding()]
param([string]$Engine = (Join-Path $env:USERPROFILE 'Epic Games\UE_5.9\Engine'),[switch]$VerifyStartup,[switch]$UpgradeC)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'launch_common.ps1')
$root = Split-Path -Parent $PSScriptRoot
$editor = Get-DemolitionEditor -Engine $Engine -Root $root
$project = Join-Path $root 'DemolitionSimulator.uproject'
$options = @(('"'+$project+'"'),'-d3d12','-sm6','-NoLiveCoding')
# UE 5.9's startup smoke suite compares localized text to English literals.
# Restore the requested UI language on the first editor tick. No INI writes.
$language=Get-DemolitionEditorLanguage -Root $root
if ($language -match '^zh([-_]|$)') { $options+=@('-language=en',"-ExecCmds=LANGUAGE=$language") }
if ($VerifyStartup) {
    $log=if ($UpgradeC){'UpgradeC\Window_Editor'}else{'UpgradeB\EditorWindow'}
    $options+=@('-unattended','-NoP4',('"-abslog='+$root+'\Saved\'+$log+'.log"'),('"-ExecutePythonScript='+$root+'\Content\Python\verify_window_b.py"'))
}
Start-Process -FilePath $editor -ArgumentList $options -WorkingDirectory $root -WindowStyle Normal -PassThru |
    Select-Object Id,ProcessName
