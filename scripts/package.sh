#!/bin/sh
set -eu

repo_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
output_dir=$repo_dir/dist
skip_build=0

while [ "$#" -gt 0 ]; do
  case "$1" in
    --output) [ "$#" -ge 2 ] || { echo "--output requires a path" >&2; exit 2; }; output_dir=$2; shift 2 ;;
    --skip-build) skip_build=1; shift ;;
    *) echo "Usage: sh scripts/package.sh [--output PATH] [--skip-build]" >&2; exit 2 ;;
  esac
done

version=$(tr -d '\r\n' < "$repo_dir/VERSION")
architecture=$(uname -m)
package_name=NSS-$version-linux-$architecture
stage=$output_dir/$package_name
archive=$output_dir/$package_name.tar.gz
checksum=$archive.sha256

if [ "$skip_build" -eq 0 ]; then
  sh "$repo_dir/scripts/build.sh" --tests
fi

core=
for candidate in "$repo_dir/build/nss" "$repo_dir/build/Release/nss"; do
  if [ -x "$candidate" ]; then core=$candidate; break; fi
done
[ -n "$core" ] || { echo "Release core was not found. Run scripts/build.sh first." >&2; exit 1; }
[ ! -e "$stage" ] && [ ! -e "$archive" ] && [ ! -e "$checksum" ] || {
  echo "Release output already exists for $package_name. Choose an empty output directory." >&2
  exit 1
}

mkdir -p "$stage/build"
cp "$core" "$stage/build/nss"
cp "$repo_dir/VERSION" "$repo_dir/README.md" "$stage/"
mkdir -p "$stage/docs" "$stage/scripts" "$stage/tools" "$stage/ui"
cp "$repo_dir"/docs/*.md "$repo_dir"/docs/*.sql "$stage/docs/"
for name in analyze.ps1 analyze.sh ask.ps1 ask.sh nss.ps1 nss.sh neurofs.ps1 neurofs.sh start-mcp.ps1 start-mcp.sh start-visualizer.ps1 start-visualizer.sh; do
  cp "$repo_dir/scripts/$name" "$stage/scripts/"
done
for name in nss_answer.py nss_benchmark.py nss_ingest.py nss_mcp.py neurofs_answer.py neurofs_benchmark.py neurofs_ingest.py neurofs_mcp.py relation_semantics.py claim_qualifiers.py source_references.py; do
  cp "$repo_dir/tools/$name" "$stage/tools/"
done
for name in app.js index.html server.py styles.css; do
  cp "$repo_dir/ui/$name" "$stage/ui/"
done
chmod +x "$stage/build/nss" "$stage/scripts/"*.sh

tar -C "$output_dir" -czf "$archive" "$package_name"
if command -v sha256sum >/dev/null 2>&1; then
  (cd "$output_dir" && sha256sum "$(basename "$archive")") > "$checksum"
else
  (cd "$output_dir" && shasum -a 256 "$(basename "$archive")") > "$checksum"
fi

echo "NSS $version package: $archive"
cat "$checksum"
