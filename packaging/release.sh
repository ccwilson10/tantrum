#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: $0 [--dry-run] VERSION"
}

die() {
  echo "$*" >&2
  exit 1
}

dry_run=false
case ${1:-} in
  --help|-h) usage; exit 0 ;;
  --dry-run) dry_run=true; shift ;;
esac
version_pattern='^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$'
if [[ $# != 1 || ! $1 =~ $version_pattern ]]; then usage >&2; exit 2; fi

version=$1
tag=v$version
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
root=$(dirname -- "$script_dir")
repo=${GITHUB_REPO:-ccwilson10/tantrum}
project=${XCODE_PROJECT:-"$root/macos/Tantrum.xcodeproj"}
scheme=${XCODE_SCHEME:-Tantrum}
out_dir=${RELEASE_OUTPUT_DIR:-"$root/dist/$tag"}
dmg="$out_dir/Tantrum-$version.dmg"
cask="$out_dir/Casks/tantrum.rb"
appcast="$out_dir/appcast.xml"
prebuilt_app=${APP_BUNDLE_PATH:-}

[[ $repo =~ ^[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+$ ]] || die "GITHUB_REPO must be owner/repo."

if $dry_run; then
  if [[ -n $prebuilt_app ]]; then
    printf 'Use prebuilt universal release bundle: %q\n' "$prebuilt_app"
  else
    printf 'Build universal app from project %q, scheme %q\n' "$project" "$scheme"
  fi
  printf 'Sign and verify Tantrum.app; create, notarize, staple and assess %q\n' "$dmg"
  printf 'Write SHA-256, Homebrew cask %q and signed Sparkle enclosure in %q\n' "$cask" "$appcast"
  printf 'Create draft GitHub release %s in %s from its pushed tag\n' "$tag" "$repo"
  exit 0
fi

[[ $(uname -s) == Darwin ]] || die "Run the release on macOS, or pass --dry-run."
: "${DEVELOPER_ID_APPLICATION:?Set the Developer ID Application signing identity.}"
: "${NOTARYTOOL_PROFILE:?Set the notarytool keychain profile.}"
: "${SPARKLE_PRIVATE_KEY:?Set the Sparkle EdDSA private key in the environment.}"
command -v "${SPARKLE_SIGN_UPDATE:-sign_update}" >/dev/null || die "Set SPARKLE_SIGN_UPDATE to Sparkle's sign_update."

commit=$(git -C "$root" rev-parse --verify "refs/tags/$tag^{commit}")
[[ $(git -C "$root" rev-parse HEAD) == "$commit" ]] || die "Check out $tag before releasing."
[[ -z $(git -C "$root" status --porcelain) ]] || die "Release from a clean working tree."
gh auth status --hostname github.com

if [[ -z $prebuilt_app && ! -d $project ]]; then
  die "Xcode project not found: $project. Set XCODE_PROJECT or APP_BUNDLE_PATH."
fi
[[ ! -e $out_dir ]] || die "Output path already exists: $out_dir"
mkdir -p "$out_dir/Casks"
out_dir=$(cd -- "$out_dir" && pwd)
dmg="$out_dir/Tantrum-$version.dmg"
cask="$out_dir/Casks/tantrum.rb"
appcast="$out_dir/appcast.xml"
work=$(mktemp -d "${TMPDIR:-/tmp}/tantrum-release.XXXXXX")
trap 'rm -rf -- "$work"' EXIT

if [[ -n $prebuilt_app ]]; then
  source_app=$prebuilt_app
else
  xcodebuild -project "$project" -scheme "$scheme" -configuration Release \
    -derivedDataPath "$work/build" -destination 'generic/platform=macOS' \
    ARCHS='arm64 x86_64' ONLY_ACTIVE_ARCH=NO build
  source_app="$work/build/Build/Products/Release/Tantrum.app"
fi
[[ -d $source_app ]] || die "App bundle not found: $source_app"

stage="$work/dmg"
mkdir "$stage"
app="$stage/Tantrum.app"
ditto "$source_app" "$app"
plist="$app/Contents/Info.plist"
plist_value() {
  /usr/libexec/PlistBuddy -c "Print :$1" "$plist"
}

[[ $(plist_value CFBundleShortVersionString) == "$version" ]] || die "Bundle marketing version must equal $version."
build=$(plist_value CFBundleVersion)
min_system=$(plist_value LSMinimumSystemVersion)
executable=$(plist_value CFBundleExecutable)
feed="https://github.com/$repo/releases/latest/download/appcast.xml"
[[ $(plist_value SUFeedURL) == "$feed" ]] || die "Set SUFeedURL to $feed."
[[ -n $(plist_value SUPublicEDKey) ]] || die "Missing Sparkle public key (SUPublicEDKey)."
xcrun lipo -verify_arch arm64 x86_64 "$app/Contents/MacOS/$executable"
"$script_dir/generate-appcast.sh" --dry-run "$version" "$build" "$min_system" "$dmg" "$appcast"

codesign --force --options runtime --timestamp --preserve-metadata=entitlements \
  --sign "$DEVELOPER_ID_APPLICATION" "$app"
codesign --verify --deep --strict --verbose=2 "$app"
ln -s /Applications "$stage/Applications"
hdiutil create -volname Tantrum -srcfolder "$stage" -format UDZO "$dmg"
codesign --sign "$DEVELOPER_ID_APPLICATION" --timestamp "$dmg"

notary_result="$out_dir/notary-result.json"
if ! xcrun notarytool submit "$dmg" --keychain-profile "$NOTARYTOOL_PROFILE" \
    --wait --output-format json > "$notary_result" ||
   [[ $(plutil -extract status raw -o - "$notary_result") != Accepted ]]; then
  die "Notarization did not succeed; see $notary_result."
fi
xcrun stapler staple "$dmg"
xcrun stapler validate "$dmg"
spctl --assess --type open --context context:primary-signature --verbose=2 "$dmg"

filename="Tantrum-$version.dmg"
(cd -- "$out_dir" && shasum -a 256 "$filename" > "$filename.sha256")
read -r sha256 _ < "$dmg.sha256"
[[ $sha256 =~ ^[a-f0-9]{64}$ ]] || die "Could not read SHA-256."
sed -e "s|@VERSION@|$version|g" -e "s|@SHA256@|$sha256|g" \
    -e "s|@REPO@|$repo|g" "$script_dir/tantrum.rb.in" > "$cask"
"$script_dir/generate-appcast.sh" "$version" "$build" "$min_system" "$dmg" "$appcast"

gh release create "$tag" "$dmg" "$dmg.sha256" "$appcast" \
  --repo "$repo" --verify-tag --draft --title "Tantrum $version" --generate-notes
printf 'Draft created. Review and publish per docs/release.md. Generated tap cask: %s\n' "$cask"
