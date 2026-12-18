function Get-DemolitionEditor {
    param([string]$Engine,[string]$Root)
    $editor = Join-Path $Engine 'Binaries\Win64\UnrealEditor.exe'
    $build = Join-Path $Engine 'Build\BatchFiles\Build.bat'
    $project = Join-Path $Root 'DemolitionSimulator.uproject'
    if (!(Test-Path -LiteralPath $editor)) {
        throw "UE 5.9 not found. Pass -Engine 'D:\Epic Games\UE_5.9\Engine'."
    }
    $version = Get-Content -LiteralPath (Join-Path $Engine 'Build\Build.version') -Raw | ConvertFrom-Json
    if ($version.MajorVersion -ne 5 -or $version.MinorVersion -ne 9) { throw 'This project requires UE 5.9.' }
    $newest = (Get-ChildItem -LiteralPath (Join-Path $Root 'Source') -File -Recurse |
        Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 1).LastWriteTimeUtc
    foreach ($module in 'DemolitionSimulator','DemolitionSimulatorEditor') {
        $dll = Join-Path $Root "Binaries\Win64\UnrealEditor-$module.dll"
        if (!(Test-Path -LiteralPath $dll) -or (Get-Item -LiteralPath $dll).LastWriteTimeUtc -lt $newest) {
            & $build DemolitionSimulatorEditor Win64 Development $project -WaitMutex | Out-Host
            if ($LASTEXITCODE -ne 0) { throw 'Build failed. Check the UE 5.9 C++ toolchain and close the editor.' }
            break
        }
    }
    return $editor
}

function Get-DemolitionEditorLanguage {
    param([string]$Root)
    # Respect the same editor, engine, then OS preference order as UE 5.9.
    $sources=@(
        (Join-Path $env:LOCALAPPDATA 'UnrealEngine\5.9\Saved\Config\WindowsEditor\EditorSettings.ini'),
        (Join-Path $Root 'Saved\Config\WindowsEditor\Engine.ini'),
        (Join-Path $Root 'Config\DefaultEngine.ini')
    )
    foreach($file in $sources) {
        if (!(Test-Path -LiteralPath $file)) {continue}
        $section=[regex]::Match([IO.File]::ReadAllText($file),'(?ims)^\[Internationalization\]\s*(.*?)(?=^\[|\z)')
        if (!$section.Success) {continue}
        foreach($name in 'Language','Culture') {
            $setting=[regex]::Match($section.Groups[1].Value,"(?im)^$name\s*=\s*([a-z0-9_-]+)\s*$")
            if ($setting.Success) {return $setting.Groups[1].Value}
        }
    }
    return (Get-UICulture).Name
}
