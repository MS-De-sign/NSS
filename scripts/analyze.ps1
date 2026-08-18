param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$CommandArguments
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$analyzer = Join-Path $repo 'tools\nss_ingest.py'

$python = if ($env:NSS_PYTHON) { $env:NSS_PYTHON } elseif ($env:NEUROFS_PYTHON) { $env:NEUROFS_PYTHON } else { 'python' }
if (-not (Get-Command $python -ErrorAction SilentlyContinue)) {
    throw 'Python 3 is required for the NSS ingestion layer.'
}

& $python $analyzer @CommandArguments
exit $LASTEXITCODE
