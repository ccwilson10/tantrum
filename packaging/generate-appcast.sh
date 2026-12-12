#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: $0 [--dry-run] VERSION BUILD MIN_SYSTEM DMG APPCAST"
}

dry_run=false
case ${1:-} in
  --help|-h) usage; exit 0 ;;
  --dry-run) dry_run=true; shift ;;
esac
if [[ $# != 5 ]]; then usage >&2; exit 2; fi

version=$1
build=$2
min_system=$3
dmg=$4
output=$5
repo=${GITHUB_REPO:-ccwilson10/meltdown}
sign_update=${SPARKLE_SIGN_UPDATE:-sign_update}
version_pattern='^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$'

if [[ ! $version =~ $version_pattern ||
      ! $build =~ ^[1-9][0-9]*$ ||
      ! $min_system =~ ^[0-9]+(\.[0-9]+){0,2}$ ||
      ! $repo =~ ^[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+$ ]]; then
  echo "Expected a stable X.Y.Z version, integer build, macOS version and owner/repo." >&2
  exit 2
fi

if $dry_run; then
  printf 'Sparkle: sign %q with %q; write %q (version %s, build %s, macOS %s+)\n' \
    "$dmg" "$sign_update" "$output" "$version" "$build" "$min_system"
  printf 'Download: https://github.com/%s/releases/download/v%s/Meltdown-%s.dmg\n' \
    "$repo" "$version" "$version"
  exit 0
fi

[[ -f $dmg ]] || { echo "Missing DMG: $dmg" >&2; exit 1; }
command -v "$sign_update" >/dev/null || { echo "Set SPARKLE_SIGN_UPDATE to Sparkle's sign_update." >&2; exit 1; }
: "${SPARKLE_PRIVATE_KEY:?Set the Sparkle EdDSA private key in the environment.}"

if ! signature=$(printf '%s\n' "$SPARKLE_PRIVATE_KEY" | "$sign_update" --ed-key-file - -p "$dmg" 2>/dev/null) ||
   [[ ! $signature =~ ^[A-Za-z0-9+/]{86}==$ ]]; then
  echo "Sparkle failed to produce a valid EdDSA signature." >&2
  exit 1
fi
length=$(wc -c < "$dmg" | tr -d '[:space:]')
if [[ ! $length =~ ^[1-9][0-9]*$ ]]; then
  echo "DMG is empty or unreadable: $dmg" >&2
  exit 1
fi

script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
date=$(LC_ALL=C date -u '+%a, %d %b %Y %H:%M:%S GMT')
sed -e "s|@REPO@|$repo|g" -e "s|@VERSION@|$version|g" \
    -e "s|@BUILD@|$build|g" -e "s|@MIN_SYSTEM@|$min_system|g" \
    -e "s|@DATE@|$date|g" -e "s|@SIGNATURE@|$signature|g" \
    -e "s|@LENGTH@|$length|g" "$script_dir/appcast.xml.in" > "$output"
