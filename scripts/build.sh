#!/bin/sh
set -eu

repo_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$repo_dir/scripts/language.sh"
run_tests=OFF

while [ "$#" -gt 0 ]; do
  case "$1" in
    --language) shift 2 ;;
    --language=*) shift ;;
    --tests|-t) run_tests=ON; shift ;;
    *) nss_message "Usage: sh scripts/build.sh [--tests] [--language german|english]" "Aufruf: sh scripts/build.sh [--tests] [--language german|english]" >&2; exit 2 ;;
  esac
done

command -v cmake >/dev/null 2>&1 || {
  nss_message "CMake is required. Install CMake and a C++17 compiler." "CMake und ein C++17-Compiler sind erforderlich." >&2
  exit 1
}

cmake -S "$repo_dir" -B "$repo_dir/build" \
  -DCMAKE_BUILD_TYPE=Release -DNSS_BUILD_TESTS="$run_tests"
cmake --build "$repo_dir/build" --parallel

if [ "$run_tests" = ON ]; then
  ctest --test-dir "$repo_dir/build" --output-on-failure
fi

nss_message "NSS core built: $repo_dir/build/nss" "NSS-Core erstellt: $repo_dir/build/nss"
