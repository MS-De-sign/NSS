#!/bin/sh
set -eu

repo_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$repo_dir/scripts/language.sh"
output_dir=$repo_dir/dist
skip_build=0

while [ "$#" -gt 0 ]; do
  case "$1" in
    --language) shift 2 ;;
    --language=*) shift ;;
    --output) [ "$#" -ge 2 ] || { nss_message "--output requires a path" "--output erfordert einen Pfad" >&2; exit 2; }; output_dir=$2; shift 2 ;;
    --skip-build) skip_build=1; shift ;;
    *) nss_message "Usage: sh scripts/package.sh [--output PATH] [--skip-build] [--language german|english]" "Aufruf: sh scripts/package.sh [--output PFAD] [--skip-build] [--language german|english]" >&2; exit 2 ;;
  esac
done

version=$(tr -d '\r\n' < "$repo_dir/VERSION")
architecture=$(uname -m)
package_name=NSS-$version-linux-$architecture
stage=$output_dir/$package_name
archive=$output_dir/$package_name.tar.gz
checksum=$archive.sha256

if [ "$skip_build" -eq 0 ]; then
  set -- --tests
  if [ -n "$nss_language" ]; then set -- "$@" --language "$nss_language"; fi
  sh "$repo_dir/scripts/build.sh" "$@"
fi

core=
for candidate in "$repo_dir/build/nss" "$repo_dir/build/Release/nss"; do
  if [ -x "$candidate" ]; then core=$candidate; break; fi
done
[ -n "$core" ] || { nss_message "Release core was not found. Run scripts/build.sh first." "Release-Core fehlt. Zuerst scripts/build.sh ausführen." >&2; exit 1; }
[ ! -e "$stage" ] && [ ! -e "$archive" ] && [ ! -e "$checksum" ] || {
  nss_message "Release output already exists for $package_name. Choose an empty output directory." "Für $package_name existiert bereits ein Paket. Bitte einen leeren Ausgabeordner wählen." >&2
  exit 1
}

mkdir -p "$stage/build"
cp "$core" "$stage/build/nss"
cp "$repo_dir/VERSION" "$repo_dir/README.md" "$repo_dir/LICENSE" "$stage/"
mkdir -p "$stage/docs" "$stage/scripts" "$stage/tools" "$stage/ui"
cp "$repo_dir"/docs/*.md "$repo_dir"/docs/*.sql "$stage/docs/"
mkdir -p "$stage/docs/assets" "$stage/docs/examples" "$stage/docs/fixtures" "$stage/docs/learning/2026-12-09"
cp "$repo_dir"/docs/learning/2026-12-09/*.md "$stage/docs/learning/2026-12-09/"
# Bundle only the public data used in the reports. The binary package has no tests tree.
tr -d '\r' < "$repo_dir/scripts/docs-data.txt" | while IFS= read -r file || [ -n "$file" ]; do
  case "$file" in
    tests/data/*) target="docs/fixtures/${file##*/}" ;;
    *) target=$file ;;
  esac
  cp "$repo_dir/$file" "$stage/$target"
done
for page in "$stage"/docs/*.md "$stage"/docs/learning/2026-12-09/*.md; do
  sed 's@\.\./tests/data/@fixtures/@g' "$page" > "$page.tmp"
  mv "$page.tmp" "$page"
done
cp "$repo_dir/docs/assets/nss-visualizer.png" "$repo_dir/docs/assets/nss-visualizer.en.png" "$repo_dir/docs/assets/bitcoin.svg" "$stage/docs/assets/"
cp "$repo_dir/docs/examples/network.json" "$repo_dir/docs/examples/learn.txt" "$stage/docs/examples/"
for name in language.ps1 language.sh analyze.ps1 analyze.sh ask.ps1 ask.sh nss.ps1 nss.sh neurofs.ps1 neurofs.sh start-mcp.ps1 start-mcp.sh start-visualizer.ps1 start-visualizer.sh; do
  cp "$repo_dir/scripts/$name" "$stage/scripts/"
done
for name in nss_language.py nss_messages.py nss_diagnostics.py nss_relations.py nss_answer.py nss_benchmark.py nss_ingest.py nss_mcp.py neurofs_answer.py neurofs_benchmark.py neurofs_ingest.py neurofs_mcp.py relation_semantics.py claim_qualifiers.py source_references.py; do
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

nss_message "NSS $version package: $archive" "NSS $version Paket: $archive"
cat "$checksum"
