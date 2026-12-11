# Tantrum for macOS

Hold **⌥ Space** to dictate and release to paste. Tantrum uses loudness, pitch and speaking rate to mark words you stressed, and adds tone tags only when sentiment and intensity are both strong. The app runs Speech on-device; it does not store audio or send it to a server. It needs no Python, API key or third-party runtime.

```text
Plain:  okay why is the login test still failing
Marked: [frustrated] okay why is the login test ***STILL FAILING*** [/]
```

## Build and run

On macOS 13 or later, with the Xcode command-line tools installed:

```sh
cd macos
swift build
swift test
bash bundle.sh                # use --universal to build arm64 + x86_64
open dist/Tantrum.app
```

Use the bundle, not the raw SwiftPM executable, for the system permission prompts. In the menu-bar checklist:

1. Allow Microphone and Speech Recognition. English (US) on-device recognition must be supported and available on this Mac; enable English Dictation in Keyboard settings if needed. Tantrum never falls back to network transcription.
2. Optionally grant Accessibility for auto-paste. Without it, or if Secure Input is active or the frontmost app changed, Tantrum copies the result and shows a ⌘V reminder. Terminal targets receive single-line output to avoid accidental line submission; other apps keep line breaks. Auto-paste restores the original clipboard after a short delay unless someone has changed it since.
3. Run **Test a line** to compare plain and marked output. Optionally choose **Calibrate voice** and speak normally for five seconds. Tantrum then blends the saved speaker baseline with each utterance's own baseline. Without calibration it starts speaker normalization after 20 utterances; the rolling history keeps at most 200 utterance summaries in `~/.tantrum/baseline.json`.

**Copy preamble** and **Add to this project** explain the markup to agents. The latter appends to the first available `CLAUDE.md`, `AGENTS.md`, or `.cursorrules`, or creates `AGENTS.md`.

The script ad-hoc signs the app for local use. For public distribution, sign with Developer ID and notarize a drag-to-Applications DMG for GitHub Releases; ad-hoc builds aren't a Gatekeeper-ready release.

## Performance and scope

```sh
swift run -c release tantrum-bench
```

The synthetic benchmark separates per-frame feature extraction from post-capture alignment, scoring and rendering. It runs on Linux too, but does not measure Apple ASR finalization, the audio device, or clipboard delivery. Release-to-paste latency and the clean-Mac install flow need native measurements. The app currently uses `SFSpeechRecognizer` on all supported macOS versions; SpeechAnalyzer and Sparkle are not bundled.
