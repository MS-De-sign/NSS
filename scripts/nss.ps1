param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$CommandArguments
)

$ErrorActionPreference = 'Stop'

# NSS writes UTF-8. Older Windows console code pages otherwise display valid
# UTF-8 bytes as mojibake such as "W├ñrme". Configure both PowerShell's native
# process encoding and the attached Windows console before starting the core.
if ($env:OS -eq 'Windows_NT') {
    $codePageTool = Get-Command 'chcp.com' -ErrorAction SilentlyContinue
    if ($codePageTool) {
        & $codePageTool.Source 65001 | Out-Null
    }
}
$utf8 = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = $utf8
[Console]::InputEncoding = $utf8
[Console]::OutputEncoding = $utf8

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
    throw 'NSS core is not built. Run .\scripts\build.ps1 first.'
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
