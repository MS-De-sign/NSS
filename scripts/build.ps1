[CmdletBinding(PositionalBinding=$false)]
param(
    [switch]$Tests,
    [Parameter(ValueFromRemainingArguments=$true)][string[]]$Options
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'language.ps1')
$parsed = Get-NssOptions -Values $Options -MaxPositionals 0
$language = $parsed.Language
$repo = Split-Path -Parent $PSScriptRoot
$build = Join-Path $repo 'build\Release'
New-Item -ItemType Directory -Force -Path $build | Out-Null

$cmake = Get-Command cmake -ErrorAction SilentlyContinue
if ($cmake) {
    & $cmake.Source -S $repo -B (Join-Path $repo 'build')
    & $cmake.Source --build (Join-Path $repo 'build') --config Release
    if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage 'CMake build failed.' 'CMake-Build fehlgeschlagen.') }
    if ($Tests) {
        $ctest = Get-Command ctest -ErrorAction Stop
        & $ctest.Source --test-dir (Join-Path $repo 'build') -C Release --output-on-failure
        if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage 'Tests failed.' 'Tests fehlgeschlagen.') }
    }
    exit 0
}

$zigCandidates = @()
if ($env:NSS_ZIG) { $zigCandidates += $env:NSS_ZIG }
if ($env:NEUROFS_ZIG) { $zigCandidates += $env:NEUROFS_ZIG }
$zigCommand = Get-Command zig -ErrorAction SilentlyContinue
if ($zigCommand) { $zigCandidates += $zigCommand.Source }
$zigCandidates += (Join-Path $repo 'build\toolchain\zig\ziglang\zig.exe')
$zigCandidates += (Join-Path $repo '..\zig\ziglang\zig.exe')
$zig = $null
foreach ($candidate in $zigCandidates) {
    try {
        if (Test-Path -LiteralPath $candidate) {
            $zig = $candidate
            break
        }
    } catch {
        # An inaccessible legacy compiler path must not hide a later usable one.
        continue
    }
}
if (-not $zig) {
    throw (Get-NssMessage 'No CMake or Zig compiler found. Install CMake with a C++17 compiler, or set NSS_ZIG.' 'CMake oder Zig fehlt. CMake und einen C++17-Compiler installieren oder NSS_ZIG setzen.')
}

$include = Join-Path $repo 'include'
$sqlite = Join-Path $repo 'third_party\sqlite'
$env:ZIG_GLOBAL_CACHE_DIR = Join-Path $build '.zig-global-cache'
$env:ZIG_LOCAL_CACHE_DIR = Join-Path $build '.zig-local-cache'
New-Item -ItemType Directory -Force -Path $env:ZIG_GLOBAL_CACHE_DIR | Out-Null
New-Item -ItemType Directory -Force -Path $env:ZIG_LOCAL_CACHE_DIR | Out-Null
$sqliteObject = Join-Path $build 'sqlite3.o'
$databaseObject = Join-Path $build 'database.o'
$mainObject = Join-Path $build 'main.o'
$testsObject = Join-Path $build 'database_tests.o'

& $zig cc -std=c17 -O2 -D_CRT_SECURE_NO_WARNINGS "-I$sqlite" -c (Join-Path $sqlite 'sqlite3.c') -o $sqliteObject
if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage 'SQLite compilation failed.' 'SQLite-Kompilierung fehlgeschlagen.') }
& $zig c++ -std=c++17 -O2 -Wall -Wextra -Wpedantic -Wno-nullability-completeness "-I$include" "-I$sqlite" -c (Join-Path $repo 'src\database.cpp') -o $databaseObject
if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage 'Core compilation failed.' 'Core-Kompilierung fehlgeschlagen.') }
& $zig c++ -std=c++17 -O2 -Wall -Wextra -Wpedantic -Wno-nullability-completeness "-I$include" "-I$sqlite" -c (Join-Path $repo 'src\main.cpp') -o $mainObject
if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage 'CLI compilation failed.' 'CLI-Kompilierung fehlgeschlagen.') }
$unicodeEntry = @()
if ($env:OS -eq 'Windows_NT') { $unicodeEntry += '-municode' }
& $zig c++ @unicodeEntry -Wno-nullability-completeness $databaseObject $mainObject $sqliteObject -o (Join-Path $build 'nss.exe')
if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage 'Core link failed.' 'Core-Verknüpfung fehlgeschlagen.') }
Copy-Item -LiteralPath (Join-Path $build 'nss.exe') -Destination (Join-Path $build 'neurofs.exe') -Force

if ($Tests) {
    & $zig c++ -std=c++17 -O2 -Wall -Wextra -Wpedantic -Wno-nullability-completeness "-I$include" "-I$sqlite" -c (Join-Path $repo 'tests\database_tests.cpp') -o $testsObject
    if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage 'Test compilation failed.' 'Test-Kompilierung fehlgeschlagen.') }
    & $zig c++ -Wno-nullability-completeness $databaseObject $testsObject $sqliteObject -o (Join-Path $build 'neurofs_tests.exe')
    if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage 'Test link failed.' 'Test-Verknüpfung fehlgeschlagen.') }
    & (Join-Path $build 'neurofs_tests.exe')
    if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage 'Tests failed.' 'Tests fehlgeschlagen.') }

    $python = if ($env:NSS_PYTHON) {
        $env:NSS_PYTHON
    } elseif ($env:NEUROFS_PYTHON) {
        $env:NEUROFS_PYTHON
    } else {
        $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
        if ($pythonCommand) {
            $pythonCommand.Source
        } else {
            $bundledPython = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
            if (Test-Path -LiteralPath $bundledPython) { $bundledPython }
        }
    }
    if ($python) {
        & $python (Join-Path $repo 'tests\mcp_server_tests.py') --neurofs (Join-Path $build 'nss.exe')
        if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage 'MCP server tests failed.' 'Tests für MCP-Server fehlgeschlagen.') }
        & $python (Join-Path $repo 'tests\mcp_launcher_tests.py') --neurofs (Join-Path $build 'nss.exe') --launcher (Join-Path $repo 'scripts\start-mcp.ps1')
        if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage 'MCP launcher tests failed.' 'Tests für MCP-Startskript fehlgeschlagen.') }
        & $python (Join-Path $repo 'tests\qualifier_tests.py') --neurofs (Join-Path $build 'nss.exe')
        if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage 'Qualified assertion tests failed.' 'Tests für Aussagen mit Einschränkungen fehlgeschlagen.') }
        & $python (Join-Path $repo 'tests\learning_evaluation_tests.py')
        if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage 'Learning evaluation tests failed.' 'Tests für Lernbewertung fehlgeschlagen.') }
        & $python (Join-Path $repo 'tests\ingest_tests.py') --neurofs (Join-Path $build 'nss.exe')
        if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage 'Ingestion tests failed.' 'Tests für Textanalyse fehlgeschlagen.') }
        & $python (Join-Path $repo 'tests\answer_tests.py') --neurofs (Join-Path $build 'nss.exe')
        if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage 'Answer tests failed.' 'Tests für Antworten fehlgeschlagen.') }
        & $python (Join-Path $repo 'tests\language_tests.py') --neurofs (Join-Path $build 'nss.exe')
        if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage 'Language tests failed.' 'Sprachtests fehlgeschlagen.') }
        & $python (Join-Path $repo 'tests\activation_tests.py') --neurofs (Join-Path $build 'nss.exe')
        if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage '0.9 activation tests failed.' 'Tests für Aktivierung fehlgeschlagen.') }
        & $python (Join-Path $repo 'tests\database_admin_tests.py') --neurofs (Join-Path $build 'nss.exe')
        if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage 'Database administration tests failed.' 'Tests für Datenbankverwaltung fehlgeschlagen.') }
        & $python (Join-Path $repo 'tests\learn_batch_tests.py') --neurofs (Join-Path $build 'nss.exe')
        if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage 'Learn batch tests failed.' 'Tests für Stapelverarbeitung fehlgeschlagen.') }
        & $python (Join-Path $repo 'tests\benchmark_tests.py') --neurofs (Join-Path $build 'nss.exe')
        if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage 'Benchmark tests failed.' 'Benchmark-Tests fehlgeschlagen.') }
        & $python (Join-Path $repo 'tests\release_e2e_tests.py') --neurofs (Join-Path $build 'nss.exe')
        if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage 'Release end-to-end test failed.' 'Gesamttest der Veröffentlichung fehlgeschlagen.') }
        & $python (Join-Path $repo 'tests\package_tests.py') --neurofs (Join-Path $build 'nss.exe')
        if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage 'Package test failed.' 'Pakettest fehlgeschlagen.') }
        & $python (Join-Path $repo 'tests\migration_08_tests.py') --neurofs (Join-Path $build 'nss.exe')
        if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage '0.8 migration tests failed.' 'Tests für Migration fehlgeschlagen.') }
        & $python (Join-Path $repo 'tests\visualizer_tests.py')
        if ($LASTEXITCODE -ne 0) { throw (Get-NssMessage 'Visualizer tests failed.' 'Tests für 3D-Ansicht fehlgeschlagen.') }
    } else {
        Write-Warning (Get-NssMessage 'Python 3 was not found. Python tests were skipped.' 'Python 3 fehlt. Die Python-Tests wurden übersprungen.')
    }
}

Write-Host "$(Get-NssMessage 'NSS core built' 'NSS-Core erstellt'): $(Join-Path $build 'nss.exe')"
