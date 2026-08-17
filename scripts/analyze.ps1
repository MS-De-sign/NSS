param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$CommandArguments
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$analyzer = Join-Path $repo 'tools\neurofs_ingest.py'

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw 'Python 3 is required for the NeuroFS 0.5 ingestion layer.'
}

& python $analyzer @CommandArguments
exit $LASTEXITCODE
