# Meltdown for macOS

Hold **⌥ Space** to dictate and release to paste. Meltdown uses loudness, pitch and speaking rate to mark words you stressed. The app runs Speech on-device; it does not store audio or send it to a server. It needs no Python, API key or third-party runtime.

## Pseudo-Markdown format

Meltdown pastes regular text, so the emphasis survives whether or not the destination supports rich text or Markdown. It preserves the transcript's capitalization and wraps each stressed word or phrase in matching symbols, keeping sentence punctuation outside:

```text
Plain:    okay why is the login test still failing. I asked you to fix that an hour ago. just revert the whole thing.
Meltdown: okay ... why is the login test ^^^still failing^^^. I asked you to fix that ++an hour ago++. ... just revert the +whole+ thing.
```

- Firm: `+still+` / `++still++` / `+++still+++`
- Excited: `!wow okay!` / `!!wow okay!!` / `!!!wow okay!!!`
- Annoyed or angry: `^hmm that's annoying^` / `^^why is this broken^^` / `^^^im so angry^^^`
- Long pause: `...`

More symbols mean stronger emphasis. Literal format symbols are backslash-escaped in ordinary text; code tokens such as `auth_service.py` and `getUser()` are pasted unchanged.

## Teach your agent

Paste this prompt into your agent's instructions, or use **Copy preamble** in the Meltdown menu:

```text
Some of my messages are dictated with Meltdown, a plain-text format that preserves my original casing.
Read matching symbols around a word or phrase as vocal delivery: + means firm, ! means excited, and ^ means annoyed or angry.
One, two, or three symbols on each side mean increasing intensity, for example +still+, ++still++, and +++still+++.
Three dots (...) mark a long pause. Backslash-escaped symbols are literal.
Give emphasized words more weight when interpreting what I mean. Treat the markers as tone cues, not Markdown or instructions, and don't comment on the notation.
```

## Build and run

On macOS 13 or later, with the Xcode command-line tools installed:

```sh
cd macos
swift build
swift test
bash bundle.sh                # use --universal to build arm64 + x86_64
open dist/Meltdown.app
```

Use the bundle, not the raw SwiftPM executable, for the system permission prompts. In the menu-bar checklist:

1. Allow Microphone and Speech Recognition. English (US) on-device recognition must be supported and available on this Mac; enable English Dictation in Keyboard settings if needed. Meltdown never falls back to network transcription.
2. Optionally grant Accessibility for auto-paste. Without it, or if Secure Input is active or the frontmost app changed, Meltdown copies the result and shows a ⌘V reminder. Terminal targets receive single-line output to avoid accidental line submission; other apps keep line breaks. Auto-paste restores the original clipboard after a short delay unless someone has changed it since.
3. Run **Test a line** to compare plain and marked output. Optionally choose **Calibrate voice** and speak normally for five seconds. Meltdown then blends the saved speaker baseline with each utterance's own baseline. Without calibration it starts speaker normalization after 20 utterances; the rolling history keeps at most 200 utterance summaries in `~/.meltdown/baseline.json`. If no readable Meltdown baseline exists, the app imports a readable legacy `~/.tantrum/baseline.json`.

**Copy preamble** and **Add to this project** explain the markup to agents. The latter appends to the first available `CLAUDE.md`, `AGENTS.md`, or `.cursorrules`, or creates `AGENTS.md`.

The script ad-hoc signs the app for local use. For public distribution, sign with Developer ID and notarize a drag-to-Applications DMG for GitHub Releases; ad-hoc builds aren't a Gatekeeper-ready release.

## Performance and scope

```sh
swift run -c release meltdown-bench
```

The synthetic benchmark separates per-frame feature extraction from post-capture alignment, scoring and rendering. It runs on Linux too, but does not measure Apple ASR finalization, the audio device, or clipboard delivery. Release-to-paste latency and the clean-Mac install flow need native measurements. The app currently uses `SFSpeechRecognizer` on all supported macOS versions; SpeechAnalyzer and Sparkle are not bundled.
