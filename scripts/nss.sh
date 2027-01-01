#!/bin/sh
set -eu

repo_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$repo_dir/scripts/language.sh"
core=${NSS_BIN:-${NEUROFS_BIN:-}}

if [ -z "$core" ]; then
  for candidate in "$repo_dir/build/nss" "$repo_dir/build/Release/nss" \
                   "$repo_dir/build/neurofs" "$repo_dir/build/Release/neurofs"; do
    if [ -x "$candidate" ]; then core=$candidate; break; fi
  done
fi
if [ -z "$core" ]; then
  nss_message "NSS core is not built. Run: sh scripts/build.sh" "NSS-Core fehlt. Zuerst sh scripts/build.sh ausführen." >&2
  exit 1
fi

new_default=${XDG_DATA_HOME:-$HOME/.local/share}/nss/knowledge.db
legacy_default=${XDG_DATA_HOME:-$HOME/.local/share}/neurofs/knowledge.db
if [ -n "${NSS_DB:-}" ]; then
  database=$NSS_DB
elif [ -n "${NEUROFS_DB:-}" ]; then
  database=$NEUROFS_DB
elif [ -f "$new_default" ]; then
  database=$new_default
elif [ -f "$legacy_default" ]; then
  database=$legacy_default
else
  database=$new_default
fi
mkdir -p "$(dirname -- "$database")"
exec "$core" --db "$database" "$@"
