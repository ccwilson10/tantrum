# Release from a Mac

Ship one universal, signed, notarized DMG. The GitHub release serves the direct download and the Sparkle appcast. The Homebrew tap points at the same versioned DMG. No GitHub Actions or updater server.

## Setup

- Install Xcode, its command-line tools, and an authenticated GitHub CLI with release access.
- Install the Developer ID Application certificate and private key in your signing keychain. Export `DEVELOPER_ID_APPLICATION` with the full identity (including Team ID).
- Create a `notarytool store-credentials` profile using your Apple notarization credentials; export its **name** as `NOTARYTOOL_PROFILE`. Keep credentials in Keychain, not in a checked-in config or command history.
- Use [Sparkle's tools](https://sparkle-project.org/documentation/publishing/) to generate an EdDSA key pair. Embed the public key in the app as `SUPublicEDKey` and supply its matching private key through `SPARKLE_PRIVATE_KEY` from your secret store. Set `SPARKLE_SIGN_UPDATE` to the path to Sparkle's `sign_update` if it isn't on PATH. Don't enable shell tracing with secrets loaded.
- Configure Sparkle in the app with `SUFeedURL=https://github.com/ccwilson10/meltdown/releases/latest/download/appcast.xml`. Set the app's marketing version to the release version and use a strictly increasing integer `CFBundleVersion`. The script reads `LSMinimumSystemVersion` for both the appcast and cask. For the cask, use a major macOS release minimum (e.g. `13.0`); unsupported minima fail instead of being rounded down. Check that dictation works without network.
- If the app includes Sparkle or other embedded code, build it with its Xcode signing phases configured to sign nested code for Developer ID distribution before packaging. The script re-signs the outer bundle while preserving its entitlements; it does not recursively re-sign helpers with the app's entitlements.

## Build the draft

From the repository root at the approved release commit, create and push its tag, then run:

```sh
git tag -a v0.1.0 -m 'Meltdown 0.1.0'
git push origin refs/tags/v0.1.0
./packaging/release.sh --dry-run 0.1.0
./packaging/release.sh 0.1.0
```

Set `APP_BUNDLE_PATH` to a universal, release-ready app built from the tagged source. If using an Xcode project instead, the defaults are `macos/Meltdown.xcodeproj`, scheme `Meltdown`, and product `Meltdown.app`. Override the project and scheme with `XCODE_PROJECT` and `XCODE_SCHEME`. Use `RELEASE_OUTPUT_DIR` to pick a new output directory (default `dist/vX.Y.Z`), preferably outside the checkout if keeping builds for later. For testing a fork, set `GITHUB_REPO=owner/repo` and update the built app's feed URL to match.

The current native project uses Swift Package Manager. Its `(cd macos && bash bundle.sh --universal)` command produces a local development app. The native build must ship with the Meltdown name and integrate Sparkle with the two public updater settings above before release. The packaging script names the staged bundle `Meltdown.app` but does not change the app's internal name or add the Sparkle framework.

Dry-run is read-only, works on Linux, and doesn't check credentials or create a tag. The real run checks out nothing: it requires a clean checkout at the tag, signs the app and DMG, submits the DMG to Apple, staples and verifies the ticket, hashes the final DMG, and signs the appcast enclosure with Sparkle. It creates a **draft** GitHub release with the DMG, checksum and single-item full-update appcast. The generated tap cask is at `Casks/meltdown.rb` under the output directory. If notarization fails, inspect `notary-result.json` there and request the details with `xcrun notarytool log` and the submission ID.

## Verify and publish

1. Verify `shasum -a 256 -c Meltdown-X.Y.Z.dmg.sha256` from the output directory. Test the same DMG on a clean Mac: mount it, drag to Applications, launch normally with Gatekeeper enabled, disconnect from the network, exercise mic access, paste and clipboard fallback. Test both supported processor architectures.
2. Review the draft assets, notes, supported macOS versions, and demo. Publish the stable release as **Latest** on [GitHub Releases](https://github.com/ccwilson10/meltdown/releases). Do not mark it as a prerelease: Sparkle's URL follows the latest stable release.
3. Check that the stable appcast URL above serves the current XML and that its enclosure downloads the exact checksummed DMG. Verify the update from an older signed install when available. This one-item feed is for a single stable channel and full DMG updates; it does not offer older compatible versions when the new app needs a newer OS.
4. Copy the generated cask into `Casks/meltdown.rb` in the public `ccwilson10/homebrew-meltdown` repository, review the diff and push the tap. On a Mac, audit it with `brew audit --cask ccwilson10/meltdown/meltdown` and install with `brew install --cask ccwilson10/meltdown/meltdown`.

If a stable build is broken, stop promoting it and make the prior good release Latest again if available. This stops new Sparkle offers but does not downgrade installed copies. Revert the tap separately and ship a fix under a higher marketing version and build number; don't silently replace versioned DMG bytes.
