#!/usr/bin/env bash
set -euo pipefail

if [[ $(uname -s) != Darwin ]]; then
    echo "Bundling Tantrum.app requires macOS." >&2
    exit 1
fi

cd "$(dirname "$0")"
arch=()
case "${1:-}" in
    --universal) arch=(--arch arm64 --arch x86_64) ;;
    "") ;;
    *) echo "Usage: $0 [--universal]" >&2; exit 2 ;;
esac

swift build -c release --product Tantrum ${arch[@]+"${arch[@]}"}
bin=$(swift build -c release --show-bin-path ${arch[@]+"${arch[@]}"})
app="dist/Tantrum.app"
mkdir -p "$app/Contents/MacOS"
cp "$bin/Tantrum" "$app/Contents/MacOS/Tantrum"
cp Info.plist "$app/Contents/Info.plist"
/usr/bin/codesign --force --sign - "$app"
/usr/bin/codesign --verify --strict "$app"
echo "Built $app. Open it with: open \"$app\""
