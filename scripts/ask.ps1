param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$CommandArguments
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$answer = Join-Path $repo 'tools\neurofs_answer.py'

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw 'Python 3 is required for the NeuroFS 0.9 answer and context layer.'
}

& python $answer @CommandArguments
exit $LASTEXITCODE
