#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 4 ]]; then
  echo "Usage: $0 VERSION SHA256 OWNER/REPO MIN_SYSTEM" >&2
  exit 2
fi

# Homebrew's cask comparator accepts release codenames, not patch versions.
case $4 in
  11|11.0|11.0.0) codename=big_sur ;;
  12|12.0|12.0.0) codename=monterey ;;
  13|13.0|13.0.0) codename=ventura ;;
  14|14.0|14.0.0) codename=sonoma ;;
  15|15.0|15.0.0) codename=sequoia ;;
  26|26.0|26.0.0) codename=tahoe ;;
  *)
    printf 'Cannot render a Homebrew cask for macOS minimum %s; use a supported major release.\n' "$4" >&2
    exit 1
    ;;
esac

script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
sed -e "s|@VERSION@|$1|g" -e "s|@SHA256@|$2|g" -e "s|@REPO@|$3|g" \
    -e "s|@MACOS_CODENAME@|$codename|g" "$script_dir/meltdown.rb.in"
