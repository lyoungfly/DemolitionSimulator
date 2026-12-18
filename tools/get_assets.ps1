[CmdletBinding()]
param(
    [switch]$IncludeExchange,
    [string]$Cache = (Join-Path (Split-Path -Parent $PSScriptRoot) '.tmp\asset-packs')
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$root = Split-Path -Parent $PSScriptRoot
$base = 'https://github.com/lyoungfly/DemolitionSimulator/releases/download/v2.0.0'
$manifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'asset-packs.json') -Raw | ConvertFrom-Json
$packs = @($manifest | Where-Object { $_.group -eq 'Content' -or $IncludeExchange })
New-Item -ItemType Directory -Force -Path $Cache | Out-Null
Add-Type -AssemblyName System.IO.Compression.FileSystem
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$number = 0
foreach ($pack in $packs) {
    $number++
    if ($pack.name -notmatch '^(Content|Exchange)-[0-9]{2}\.zip$') { throw 'Invalid asset pack name' }
    $zip = Join-Path $Cache $pack.name
    Write-Host "[$number/$($packs.Count)] $($pack.name)"
    if (!(Test-Path -LiteralPath $zip)) {
        $part = "$zip.part"
        & curl.exe --fail --location --retry 4 --continue-at - --output $part "$base/$($pack.name)"
        if ($LASTEXITCODE -ne 0) { throw "Download interrupted. Run the script again to resume $part" }
        if ((Get-FileHash -LiteralPath $part -Algorithm SHA256).Hash -ne $pack.sha256) {
            throw "Checksum mismatch. Move the incomplete download aside and retry: $part"
        }
        Move-Item -LiteralPath $part -Destination $zip
    } elseif ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $pack.sha256) {
        throw "Checksum mismatch. Move this file aside and retry: $zip"
    }
    $archive = [IO.Compression.ZipFile]::OpenRead($zip)
    try {
        if ($archive.Entries.Count -ne $pack.files) { throw "Wrong file count in $zip" }
        $prefix = [IO.Path]::GetFullPath((Join-Path $root $pack.group)) + '\'
        foreach ($entry in $archive.Entries) {
            $path = [IO.Path]::GetFullPath((Join-Path $root $entry.FullName))
            if (!$path.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)) { throw "Invalid path in $zip" }
            if (Test-Path -LiteralPath $path) {
                $stream = $entry.Open()
                try { $hash = (Get-FileHash -InputStream $stream -Algorithm SHA256).Hash }
                finally { $stream.Dispose() }
                if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $hash) {
                    throw "Local file differs. Back up and move it before reinstalling: $path"
                }
                continue
            }
            [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($path)) | Out-Null
            [IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $path)
        }
    } finally { $archive.Dispose() }
}
Write-Host "Installed $number verified packs. Cached archives are in $Cache"
