#!/bin/sh
set -eu

repo_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
python=${NSS_PYTHON:-${NEUROFS_PYTHON:-python3}}
command -v "$python" >/dev/null 2>&1 || {
  echo "Python 3 was not found. Set NSS_PYTHON to its executable." >&2
  exit 1
}
exec "$python" -X utf8 -u "$repo_dir/ui/server.py" "$@"
