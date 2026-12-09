param(
    [switch]$Tests
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$build = Join-Path $repo 'build\Release'
New-Item -ItemType Directory -Force -Path $build | Out-Null

$cmake = Get-Command cmake -ErrorAction SilentlyContinue
if ($cmake) {
    & $cmake.Source -S $repo -B (Join-Path $repo 'build')
    & $cmake.Source --build (Join-Path $repo 'build') --config Release
    if ($LASTEXITCODE -ne 0) { throw 'CMake build failed.' }
    if ($Tests) {
        $ctest = Get-Command ctest -ErrorAction Stop
        & $ctest.Source --test-dir (Join-Path $repo 'build') -C Release --output-on-failure
        if ($LASTEXITCODE -ne 0) { throw 'Tests failed.' }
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
    throw 'No CMake or Zig compiler found. Install CMake with a C++17 compiler, or set NSS_ZIG.'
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
if ($LASTEXITCODE -ne 0) { throw 'SQLite compilation failed.' }
& $zig c++ -std=c++17 -O2 -Wall -Wextra -Wpedantic -Wno-nullability-completeness "-I$include" "-I$sqlite" -c (Join-Path $repo 'src\database.cpp') -o $databaseObject
if ($LASTEXITCODE -ne 0) { throw 'Core compilation failed.' }
& $zig c++ -std=c++17 -O2 -Wall -Wextra -Wpedantic -Wno-nullability-completeness "-I$include" "-I$sqlite" -c (Join-Path $repo 'src\main.cpp') -o $mainObject
if ($LASTEXITCODE -ne 0) { throw 'CLI compilation failed.' }
$unicodeEntry = @()
if ($env:OS -eq 'Windows_NT') { $unicodeEntry += '-municode' }
& $zig c++ @unicodeEntry -Wno-nullability-completeness $databaseObject $mainObject $sqliteObject -o (Join-Path $build 'nss.exe')
if ($LASTEXITCODE -ne 0) { throw 'Core link failed.' }
Copy-Item -LiteralPath (Join-Path $build 'nss.exe') -Destination (Join-Path $build 'neurofs.exe') -Force

if ($Tests) {
    & $zig c++ -std=c++17 -O2 -Wall -Wextra -Wpedantic -Wno-nullability-completeness "-I$include" "-I$sqlite" -c (Join-Path $repo 'tests\database_tests.cpp') -o $testsObject
    if ($LASTEXITCODE -ne 0) { throw 'Test compilation failed.' }
    & $zig c++ -Wno-nullability-completeness $databaseObject $testsObject $sqliteObject -o (Join-Path $build 'neurofs_tests.exe')
    if ($LASTEXITCODE -ne 0) { throw 'Test link failed.' }
    & (Join-Path $build 'neurofs_tests.exe')
    if ($LASTEXITCODE -ne 0) { throw 'Tests failed.' }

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
        if ($LASTEXITCODE -ne 0) { throw 'MCP server tests failed.' }
        & $python (Join-Path $repo 'tests\mcp_launcher_tests.py') --neurofs (Join-Path $build 'nss.exe') --launcher (Join-Path $repo 'scripts\start-mcp.ps1')
        if ($LASTEXITCODE -ne 0) { throw 'MCP launcher tests failed.' }
        & $python (Join-Path $repo 'tests\qualifier_tests.py') --neurofs (Join-Path $build 'nss.exe')
        if ($LASTEXITCODE -ne 0) { throw 'Qualified assertion tests failed.' }
        & $python (Join-Path $repo 'tests\learning_evaluation_tests.py')
        if ($LASTEXITCODE -ne 0) { throw 'Learning evaluation tests failed.' }
        & $python (Join-Path $repo 'tests\ingest_tests.py') --neurofs (Join-Path $build 'nss.exe')
        if ($LASTEXITCODE -ne 0) { throw 'Ingestion tests failed.' }
        & $python (Join-Path $repo 'tests\answer_tests.py') --neurofs (Join-Path $build 'nss.exe')
        if ($LASTEXITCODE -ne 0) { throw 'Answer tests failed.' }
        & $python (Join-Path $repo 'tests\activation_tests.py') --neurofs (Join-Path $build 'nss.exe')
        if ($LASTEXITCODE -ne 0) { throw '0.9 activation tests failed.' }
        & $python (Join-Path $repo 'tests\database_admin_tests.py') --neurofs (Join-Path $build 'nss.exe')
        if ($LASTEXITCODE -ne 0) { throw 'Database administration tests failed.' }
        & $python (Join-Path $repo 'tests\learn_batch_tests.py') --neurofs (Join-Path $build 'nss.exe')
        if ($LASTEXITCODE -ne 0) { throw 'Learn batch tests failed.' }
        & $python (Join-Path $repo 'tests\benchmark_tests.py') --neurofs (Join-Path $build 'nss.exe')
        if ($LASTEXITCODE -ne 0) { throw 'Benchmark tests failed.' }
        & $python (Join-Path $repo 'tests\release_e2e_tests.py') --neurofs (Join-Path $build 'nss.exe')
        if ($LASTEXITCODE -ne 0) { throw '1.4.29 release end-to-end test failed.' }
        & $python (Join-Path $repo 'tests\package_tests.py') --neurofs (Join-Path $build 'nss.exe')
        if ($LASTEXITCODE -ne 0) { throw '1.0 package test failed.' }
        & $python (Join-Path $repo 'tests\migration_08_tests.py') --neurofs (Join-Path $build 'nss.exe')
        if ($LASTEXITCODE -ne 0) { throw '0.8 migration tests failed.' }
        & $python (Join-Path $repo 'tests\visualizer_tests.py')
        if ($LASTEXITCODE -ne 0) { throw 'Visualizer tests failed.' }
    } else {
        Write-Warning 'Python 3 not found; MCP tests were skipped.'
    }
}

Write-Host "NSS core built: $(Join-Path $build 'nss.exe')"
