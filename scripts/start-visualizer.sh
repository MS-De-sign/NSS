#!/bin/sh
set -eu

repo_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$repo_dir/scripts/language.sh"
python=${NSS_PYTHON:-${NEUROFS_PYTHON:-python3}}
command -v "$python" >/dev/null 2>&1 || {
  nss_message "Python 3 was not found. Set NSS_PYTHON to its executable." "Python 3 fehlt. NSS_PYTHON auf die ausführbare Datei setzen." >&2
  exit 1
}
exec "$python" -X utf8 -u "$repo_dir/ui/server.py" "$@"
