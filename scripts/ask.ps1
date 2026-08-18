param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$CommandArguments
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$answer = Join-Path $repo 'tools\nss_answer.py'

$python = if ($env:NSS_PYTHON) { $env:NSS_PYTHON } elseif ($env:NEUROFS_PYTHON) { $env:NEUROFS_PYTHON } else { 'python' }
if (-not (Get-Command $python -ErrorAction SilentlyContinue)) {
    throw 'Python 3 is required for the NSS answer and context layer.'
}

& $python $answer @CommandArguments
exit $LASTEXITCODE
