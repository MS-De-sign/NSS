param(
    [string]$OutputDirectory = 'dist',
    [switch]$SkipBuild
)

$ErrorActionPreference = 'Stop'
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
    & (Join-Path $repo 'scripts\build.ps1') -Tests
    if ($LASTEXITCODE -ne 0) { throw 'Release build or tests failed.' }
}

$coreCandidates = @(
    (Join-Path $repo 'build\Release\nss.exe'),
    (Join-Path $repo 'build\nss.exe')
)
$core = $coreCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $core) { throw 'Release core was not found. Run scripts\build.ps1 first.' }
if ((Test-Path -LiteralPath $stage) -or (Test-Path -LiteralPath $archive) -or
    (Test-Path -LiteralPath $checksum)) {
    throw "Release output already exists for $packageName. Choose an empty output directory."
}

New-Item -ItemType Directory -Force -Path (Join-Path $stage 'build\Release') | Out-Null
Copy-Item -LiteralPath $core -Destination (Join-Path $stage 'build\Release\nss.exe')
Copy-Item -LiteralPath (Join-Path $repo 'VERSION') -Destination $stage
Copy-Item -LiteralPath (Join-Path $repo 'README.md') -Destination $stage
New-Item -ItemType Directory -Force -Path (Join-Path $stage 'docs') | Out-Null
Get-ChildItem -LiteralPath (Join-Path $repo 'docs') -File |
    Where-Object { $_.Extension -in @('.md', '.sql') } |
    Copy-Item -Destination (Join-Path $stage 'docs')
foreach ($directory in @('scripts', 'tools', 'ui')) {
    New-Item -ItemType Directory -Force -Path (Join-Path $stage $directory) | Out-Null
}
foreach ($name in @('analyze.ps1', 'analyze.sh', 'ask.ps1', 'ask.sh',
                     'nss.ps1', 'nss.sh', 'neurofs.ps1', 'neurofs.sh', 'start-mcp.ps1', 'start-mcp.sh', 'start-visualizer.ps1',
                     'start-visualizer.sh')) {
    Copy-Item -LiteralPath (Join-Path $repo "scripts\$name") -Destination (Join-Path $stage 'scripts')
}
foreach ($name in @('nss_answer.py', 'nss_benchmark.py', 'nss_ingest.py', 'nss_mcp.py',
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

Write-Host "NSS $version package: $archive"
Write-Host "SHA-256: $hash"
