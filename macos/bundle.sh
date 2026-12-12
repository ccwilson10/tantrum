#!/usr/bin/env bash
set -euo pipefail

if [[ $(uname -s) != Darwin ]]; then
    echo "Bundling Meltdown.app requires macOS." >&2
    exit 1
fi

cd "$(dirname "$0")"
arch=()
case "${1:-}" in
    --universal) arch=(--arch arm64 --arch x86_64) ;;
    "") ;;
    *) echo "Usage: $0 [--universal]" >&2; exit 2 ;;
esac

swift build -c release --product Meltdown ${arch[@]+"${arch[@]}"}
bin=$(swift build -c release --show-bin-path ${arch[@]+"${arch[@]}"})
app="dist/Meltdown.app"
mkdir -p "$app/Contents/MacOS"
cp "$bin/Meltdown" "$app/Contents/MacOS/Meltdown"
cp Info.plist "$app/Contents/Info.plist"
/usr/bin/codesign --force --sign - "$app"
/usr/bin/codesign --verify --strict "$app"
echo "Built $app. Open it with: open \"$app\""
