param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$CommandArguments
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'language.ps1')

Initialize-NssConsole

$repo = Split-Path -Parent $PSScriptRoot
$candidates = @(
    (Join-Path $repo 'build\Release\nss.exe'),
    (Join-Path $repo 'build\nss.exe'),
    (Join-Path $repo 'build\Debug\nss.exe'),
    (Join-Path $repo 'build\Release\neurofs.exe'),
    (Join-Path $repo 'build\neurofs.exe')
)
$core = $candidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $core) {
    $language = Get-NssLanguage -Values $CommandArguments
    throw (Get-NssMessage 'NSS core is not built. Run .\scripts\build.ps1 first.' 'NSS-Core fehlt. Zuerst .\scripts\build.ps1 ausführen.')
}

$newDefault = Join-Path $env:LOCALAPPDATA 'NSS\knowledge.db'
$legacyDefault = Join-Path $env:LOCALAPPDATA 'NeuroFS\knowledge.db'
$database = if ($env:NSS_DB) {
    $env:NSS_DB
} elseif ($env:NEUROFS_DB) {
    $env:NEUROFS_DB
} elseif (Test-Path -LiteralPath $newDefault) {
    $newDefault
} elseif (Test-Path -LiteralPath $legacyDefault) {
    $legacyDefault
} else {
    $newDefault
}
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $database) | Out-Null

& $core --db $database @CommandArguments
exit $LASTEXITCODE
