param([Parameter(ValueFromRemainingArguments=$true)][string[]]$CommandArguments)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'language.ps1')
$repo = Split-Path -Parent $PSScriptRoot
$server = Join-Path $repo 'tools\nss_mcp.py'

$python = if ($env:NSS_PYTHON) {
    $env:NSS_PYTHON
} elseif ($env:NEUROFS_PYTHON) {
    $env:NEUROFS_PYTHON
} else {
    $command = Get-Command python -ErrorAction SilentlyContinue
    if ($command) {
        $command.Source
    } else {
        $bundled = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
        if (Test-Path -LiteralPath $bundled) { $bundled }
    }
}
if (-not $python) {
    $language = Get-NssLanguage -Values $CommandArguments
    throw (Get-NssMessage 'Python 3 was not found. Set NSS_PYTHON to python.exe.' 'Python 3 fehlt. NSS_PYTHON auf die ausführbare Datei setzen.')
}

& $python -X utf8 $server @CommandArguments
exit $LASTEXITCODE
