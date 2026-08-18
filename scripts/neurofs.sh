#!/bin/sh
set -eu

repo_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
core=${NEUROFS_BIN:-}

if [ -z "$core" ]; then
  for candidate in "$repo_dir/build/neurofs" "$repo_dir/build/Release/neurofs"; do
    if [ -x "$candidate" ]; then core=$candidate; break; fi
  done
fi
if [ -z "$core" ]; then
  echo "NeuroFS core is not built. Run: sh scripts/build.sh" >&2
  exit 1
fi

database=${NEUROFS_DB:-${XDG_DATA_HOME:-$HOME/.local/share}/neurofs/knowledge.db}
mkdir -p "$(dirname -- "$database")"
exec "$core" --db "$database" "$@"
