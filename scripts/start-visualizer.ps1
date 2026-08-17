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
} elseif ($env:NEUROFS_DB) {
    $env:NEUROFS_DB
} else {
    Join-Path $env:LOCALAPPDATA 'NeuroFS\knowledge.db'
}

$arguments = @($server, '--db', $databasePath, '--port', $Port)
if ($NoBrowser) {
    $arguments += '--no-browser'
}

& python @arguments
exit $LASTEXITCODE
