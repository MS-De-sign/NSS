param(
    [string]$Database,
    [int]$Port = 8765,
    [switch]$NoBrowser
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$server = Join-Path $repo 'ui\server.py'
$databasePath = if ($Database) {
    $Database
} elseif ($env:NSS_DB) {
    $env:NSS_DB
} elseif ($env:NEUROFS_DB) {
    $env:NEUROFS_DB
} else {
    $newDefault = Join-Path $env:LOCALAPPDATA 'NSS\knowledge.db'
    $legacyDefault = Join-Path $env:LOCALAPPDATA 'NeuroFS\knowledge.db'
    if ((Test-Path -LiteralPath $newDefault) -or -not (Test-Path -LiteralPath $legacyDefault)) {
        $newDefault
    } else {
        $legacyDefault
    }
}

$arguments = @($server, '--db', $databasePath, '--port', $Port)
if ($NoBrowser) {
    $arguments += '--no-browser'
}

& python -X utf8 -u @arguments
exit $LASTEXITCODE
