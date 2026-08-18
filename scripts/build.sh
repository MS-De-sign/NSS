#!/bin/sh
set -eu

repo_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
run_tests=OFF

case "${1:-}" in
  --tests|-t) run_tests=ON ;;
  "") ;;
  *) echo "Usage: sh scripts/build.sh [--tests]" >&2; exit 2 ;;
esac

command -v cmake >/dev/null 2>&1 || {
  echo "CMake is required. Install CMake and a C++17 compiler." >&2
  exit 1
}

cmake -S "$repo_dir" -B "$repo_dir/build" \
  -DCMAKE_BUILD_TYPE=Release -DNEUROFS_BUILD_TESTS="$run_tests"
cmake --build "$repo_dir/build" --parallel

if [ "$run_tests" = ON ]; then
  ctest --test-dir "$repo_dir/build" --output-on-failure
fi

echo "NeuroFS core built: $repo_dir/build/neurofs"
