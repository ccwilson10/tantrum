# Tantrum

Push-to-talk dictation that keeps the emphasis in your voice. Hold a hotkey, speak, and release to put Markdown-flavored text in the focused field. No integration with Claude Code, Cursor, Devin, or any other editor is needed.

| Plain dictation | With Tantrum |
| --- | --- |
| why is the login test still failing | why is the login test `***STILL FAILING***` |

**[Download for macOS](https://github.com/ccwilson10/tantrum/releases/latest)**

## Install

The DMG and Homebrew instructions apply once the first macOS release and tap are published. If no release is listed, use the source instructions below.

- **DMG:** Download `Tantrum-X.Y.Z.dmg` from GitHub Releases, drag Tantrum to Applications, and open it from there. The release is intended to be signed and notarized, with no separate model download.
- **Homebrew:** Once the tap is live, run `brew install --cask ccwilson10/tantrum/tantrum`.
- **From source:** See [CONTRIBUTING.md](CONTRIBUTING.md) for the native build and the Python reference CLI.

## Quickstart

1. Open Tantrum from Applications and allow microphone access. Accessibility access is optional and enables automatic paste.
2. Focus a text field. Hold **⌥ Space**, say “the login test is **still failing**” with extra stress on the last words, then release.
3. Review the text before sending it. If auto-paste is unavailable, use **⌘V** to paste from the clipboard.

Use plain mode if you want unmarked text. Marked mode uses Markdown emphasis for stress, an ellipsis for a long pause, and can tag high-intensity sentences such as `[frustrated]…[/]`. These are hints, not emotion detection.

## How it works

Speech recognition and lightweight measurements of loudness, pitch, and timing run while you speak. Tantrum lines the measurements up with word timestamps, scores text polarity separately, then renders the result. See the [architecture](docs/architecture.md) and [FAQ](docs/faq.md).

## Privacy

Dictation is processed locally, without an account, API key, or telemetry. Optional update checks contact GitHub; your dictation is not sent with those checks. The app you paste into has its own privacy policy. See the [privacy guide](docs/privacy.md).

## License

[MIT](LICENSE).
