param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$CommandArguments
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$candidates = @(
    (Join-Path $repo 'build\Release\neurofs.exe'),
    (Join-Path $repo 'build\neurofs.exe'),
    (Join-Path $repo 'build\Debug\neurofs.exe')
)
$core = $candidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $core) {
    throw 'NeuroFS core is not built. Run .\scripts\build.ps1 first.'
}

$database = if ($env:NEUROFS_DB) {
    $env:NEUROFS_DB
} else {
    Join-Path $env:LOCALAPPDATA 'NeuroFS\knowledge.db'
}
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $database) | Out-Null

& $core --db $database @CommandArguments
exit $LASTEXITCODE
