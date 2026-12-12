#!/usr/bin/env bash
set -euo pipefail

script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
work=$(mktemp -d "${TMPDIR:-/tmp}/meltdown-packaging-test.XXXXXX")
trap 'rm -rf -- "$work"' EXIT

export RELEASE_OUTPUT_DIR="$work/no output"
export GITHUB_REPO=example/meltdown
export APP_BUNDLE_PATH="$work/prebuilt Meltdown.app"
release_plan=$("$script_dir/release.sh" --dry-run 1.2.3)
[[ $release_plan == *'prebuilt universal release bundle'* ]]
[[ $release_plan == *'draft GitHub release v1.2.3 in example/meltdown'* ]]
[[ $release_plan == *'Meltdown-1.2.3.dmg'* && $release_plan == *'Casks/meltdown.rb'* ]]
[[ ! -e $RELEASE_OUTPUT_DIR ]]

dmg="$work/Meltdown-1.2.3.dmg"
appcast="$work/appcast.xml"
cast_plan=$("$script_dir/generate-appcast.sh" --dry-run 1.2.3 42 13.0 "$dmg" "$appcast")
[[ $cast_plan == *'version 1.2.3, build 42, macOS 13.0+'* ]]
[[ ! -e $appcast ]]

if "$script_dir/release.sh" --dry-run v1.2.3 >/dev/null 2>&1 ||
   "$script_dir/generate-appcast.sh" --dry-run 1.2.3 0 13.0 "$dmg" "$appcast" >/dev/null 2>&1; then
  echo "Invalid version or build accepted." >&2
  exit 1
fi
echo "PASS: release and appcast dry-runs are read-only and reject invalid versions/builds."

printf 'fake-image' > "$dmg"
stub="$work/sign_update"
cat > "$stub" <<'BASH'
#!/usr/bin/env bash
set -euo pipefail
[[ $1 == --ed-key-file && $2 == - && $3 == -p && -f $4 ]]
read -r key
[[ $key == fake-test-key ]]
printf "%086d==\n" 0
BASH
chmod +x "$stub"
SPARKLE_PRIVATE_KEY=fake-test-key SPARKLE_SIGN_UPDATE="$stub" \
  "$script_dir/generate-appcast.sh" 1.2.3 42 13.0 "$dmg" "$appcast"

python3 - "$appcast" <<'PY'
import sys
from xml.etree import ElementTree

feed = ElementTree.parse(sys.argv[1])
ns = {"sparkle": "http://www.andymatuschak.org/xml-namespaces/sparkle"}
item = feed.find("./channel/item")
assert item is not None
assert item.findtext("sparkle:version", namespaces=ns) == "42"
assert item.findtext("sparkle:shortVersionString", namespaces=ns) == "1.2.3"
assert item.findtext("sparkle:minimumSystemVersion", namespaces=ns) == "13.0"
enclosure = item.find("enclosure")
assert enclosure is not None
assert enclosure.get("url") == "https://github.com/example/meltdown/releases/download/v1.2.3/Meltdown-1.2.3.dmg"
assert enclosure.get("length") == str(len(b"fake-image"))
assert enclosure.get(f"{{{ns['sparkle']}}}edSignature") == "0" * 86 + "=="
PY
echo "PASS: appcast XML renders the expected update with a stub Sparkle signer."

sha=$(printf '%064d' 0)
cask=$(bash "$script_dir/render-cask.sh" 1.2.3 "$sha" "$GITHUB_REPO" 13.0)
[[ $cask == *'depends_on macos: :ventura'* ]]
[[ $cask == *'version "1.2.3"'* ]]
[[ $cask == *"sha256 \"$sha\""* ]]
[[ $cask == *"github.com/$GITHUB_REPO/releases/"* ]]
[[ $cask == *'cask "meltdown"'* && $cask == *'app "Meltdown.app"'* ]]
[[ $cask == *'Meltdown-#{version}.dmg'* ]]
[[ $cask != *@MACOS_CODENAME@* ]]
cask=$(bash "$script_dir/render-cask.sh" 1.2.3 "$sha" "$GITHUB_REPO" 14.0.0)
[[ $cask == *'depends_on macos: :sonoma'* ]]
if bash "$script_dir/render-cask.sh" 1.2.3 "$sha" "$GITHUB_REPO" 14.1 >/dev/null 2>&1; then
  echo "Cask must not round a macOS patch minimum down to its major release." >&2
  exit 1
fi
echo "PASS: cask derives its minimum macOS codename and rejects unsupported minima."
