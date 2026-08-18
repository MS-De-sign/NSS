param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$CommandArguments
)

$runner = Join-Path $PSScriptRoot 'nss.ps1'
& $runner @CommandArguments
exit $LASTEXITCODE
