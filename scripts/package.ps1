[CmdletBinding(PositionalBinding=$false)]
param(
    [string]$OutputDirectory = 'dist',
    [switch]$SkipBuild,
    [Parameter(ValueFromRemainingArguments=$true)][string[]]$Options
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'language.ps1')
$parsed = Get-NssOptions -Values $Options -MaxPositionals 1
$language = $parsed.Language
if ($parsed.Positionals.Count) { $OutputDirectory = $parsed.Positionals[0] }
$repo = Split-Path -Parent $PSScriptRoot
$version = (Get-Content -LiteralPath (Join-Path $repo 'VERSION') -Raw).Trim()
$architecture = switch ($env:PROCESSOR_ARCHITECTURE) {
    'ARM64' { 'arm64' }
    default { 'x64' }
}
$packageName = "NSS-$version-windows-$architecture"
$output = if ([IO.Path]::IsPathRooted($OutputDirectory)) {
    [IO.Path]::GetFullPath($OutputDirectory)
} else {
    [IO.Path]::GetFullPath((Join-Path $repo $OutputDirectory))
}
$stage = Join-Path $output $packageName
$archive = Join-Path $output "$packageName.zip"
$checksum = "$archive.sha256"

if (-not $SkipBuild) {
    $buildOptions = if ($language) { @('--language', $language) }
    & (Join-Path $repo 'scripts\build.ps1') -Tests @buildOptions
    if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage 'Release build or tests failed.' 'Erstellung oder Tests fehlgeschlagen.') }
}

$coreCandidates = @(
    (Join-Path $repo 'build\Release\nss.exe'),
    (Join-Path $repo 'build\nss.exe')
)
$core = $coreCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $core) { throw (Get-NssMessage 'Release core was not found. Run scripts\build.ps1 first.' 'Der Release-Core fehlt. Zuerst scripts\build.ps1 ausführen.') }
if ((Test-Path -LiteralPath $stage) -or (Test-Path -LiteralPath $archive) -or
    (Test-Path -LiteralPath $checksum)) {
    throw (Get-NssMessage "Release output already exists for $packageName. Choose an empty output directory." "Für $packageName existiert bereits ein Paket. Bitte einen leeren Ausgabeordner wählen.")
}

New-Item -ItemType Directory -Force -Path (Join-Path $stage 'build\Release') | Out-Null
Copy-Item -LiteralPath $core -Destination (Join-Path $stage 'build\Release\nss.exe')
Copy-Item -LiteralPath (Join-Path $repo 'VERSION') -Destination $stage
Copy-Item -LiteralPath (Join-Path $repo 'README.md') -Destination $stage
Copy-Item -LiteralPath (Join-Path $repo 'LICENSE') -Destination $stage
New-Item -ItemType Directory -Force -Path (Join-Path $stage 'docs') | Out-Null
Get-ChildItem -LiteralPath (Join-Path $repo 'docs') -File |
    Where-Object { $_.Extension -in @('.md', '.sql') } |
    Copy-Item -Destination (Join-Path $stage 'docs')
foreach ($directory in @('assets', 'examples', 'fixtures', 'learning\2026-12-09')) {
    New-Item -ItemType Directory -Force -Path (Join-Path $stage "docs\$directory") | Out-Null
}
Copy-Item -Path (Join-Path $repo 'docs\learning\2026-12-09\*.md') -Destination (Join-Path $stage 'docs\learning\2026-12-09')
# Bundle only the public data used in the reports. The binary package has no tests tree.
foreach ($file in Get-Content -LiteralPath (Join-Path $repo 'scripts\docs-data.txt')) {
    $target = $file -replace '^tests/data/', 'docs/fixtures/'
    Copy-Item -LiteralPath (Join-Path $repo $file) -Destination (Join-Path $stage $target)
}
Get-ChildItem -LiteralPath (Join-Path $stage 'docs') -Recurse -Filter '*.md' -File | ForEach-Object {
    $body = [IO.File]::ReadAllText($_.FullName)
    if ($body.Contains('../tests/data/')) {
        [IO.File]::WriteAllText($_.FullName, $body.Replace('../tests/data/', 'fixtures/'), [Text.UTF8Encoding]::new($false))
    }
}
foreach ($file in @('assets\nss-visualizer.png', 'assets\nss-visualizer.en.png', 'assets\bitcoin.svg', 'examples\network.json', 'examples\learn.txt')) {
    Copy-Item -LiteralPath (Join-Path $repo "docs\$file") -Destination (Join-Path $stage "docs\$file")
}
foreach ($directory in @('scripts', 'tools', 'ui')) {
    New-Item -ItemType Directory -Force -Path (Join-Path $stage $directory) | Out-Null
}
foreach ($name in @('language.ps1', 'language.sh', 'analyze.ps1', 'analyze.sh', 'ask.ps1', 'ask.sh',
                     'nss.ps1', 'nss.sh', 'neurofs.ps1', 'neurofs.sh', 'start-mcp.ps1', 'start-mcp.sh', 'start-visualizer.ps1',
                     'start-visualizer.sh')) {
    Copy-Item -LiteralPath (Join-Path $repo "scripts\$name") -Destination (Join-Path $stage 'scripts')
}
foreach ($name in @('nss_language.py', 'nss_messages.py', 'nss_diagnostics.py', 'nss_relations.py',
                     'nss_answer.py', 'nss_benchmark.py', 'nss_ingest.py', 'nss_mcp.py',
                     'neurofs_answer.py', 'neurofs_benchmark.py', 'neurofs_ingest.py',
                     'neurofs_mcp.py', 'relation_semantics.py', 'claim_qualifiers.py', 'source_references.py')) {
    Copy-Item -LiteralPath (Join-Path $repo "tools\$name") -Destination (Join-Path $stage 'tools')
}
foreach ($name in @('app.js', 'index.html', 'server.py', 'styles.css')) {
    Copy-Item -LiteralPath (Join-Path $repo "ui\$name") -Destination (Join-Path $stage 'ui')
}

Compress-Archive -LiteralPath $stage -DestinationPath $archive -CompressionLevel Optimal
$stream = [IO.File]::OpenRead($archive)
try {
    $sha256 = [Security.Cryptography.SHA256]::Create()
    try {
        $hash = ($sha256.ComputeHash($stream) | ForEach-Object { $_.ToString('x2') }) -join ''
    } finally {
        $sha256.Dispose()
    }
} finally {
    $stream.Dispose()
}
Set-Content -LiteralPath $checksum -Value "$hash  $([IO.Path]::GetFileName($archive))" -Encoding ascii

Write-Host (Get-NssMessage "NSS $version package: $archive" "NSS $version Paket: $archive")
Write-Host "SHA-256: $hash"
