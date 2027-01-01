[CmdletBinding(PositionalBinding=$false)]
param(
    [string]$Database,
    [int]$Port = 8765,
    [switch]$NoBrowser,
    [Parameter(ValueFromRemainingArguments=$true)][string[]]$Options
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'language.ps1')
Initialize-NssConsole
$parsed = Get-NssOptions -Values $Options -MaxPositionals 2
$language = $parsed.Language
if ($parsed.Positionals.Count) { $Database = $parsed.Positionals[0] }
if ($parsed.Positionals.Count -gt 1) { $Port = [int]$parsed.Positionals[1] }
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
if ($language) { $arguments += @('--language', $language) }
if ($NoBrowser) {
    $arguments += '--no-browser'
}

$python = if ($env:NSS_PYTHON) { $env:NSS_PYTHON } elseif ($env:NEUROFS_PYTHON) { $env:NEUROFS_PYTHON } else { 'python' }
if (-not (Get-Command $python -ErrorAction SilentlyContinue)) {
    throw (Get-NssMessage 'Python 3 is required for the visualizer.' 'Die 3D-Ansicht erfordert Python 3.')
}
& $python -X utf8 -u @arguments
exit $LASTEXITCODE
