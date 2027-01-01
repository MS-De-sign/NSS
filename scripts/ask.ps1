param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$CommandArguments
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'language.ps1')
Initialize-NssConsole
$repo = Split-Path -Parent $PSScriptRoot
$answer = Join-Path $repo 'tools\nss_answer.py'

$python = if ($env:NSS_PYTHON) { $env:NSS_PYTHON } elseif ($env:NEUROFS_PYTHON) { $env:NEUROFS_PYTHON } else { 'python' }
if (-not (Get-Command $python -ErrorAction SilentlyContinue)) {
    $language = Get-NssLanguage -Values $CommandArguments
    throw (Get-NssMessage 'Python 3 is required for the NSS answer and context layer.' 'Python 3 fehlt. NSS_PYTHON auf die ausführbare Datei setzen.')
}

& $python -X utf8 $answer @CommandArguments
exit $LASTEXITCODE
