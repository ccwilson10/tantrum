# Meltdown for macOS

## Build and run from source

You need macOS 13 or later and the Xcode command-line tools (`xcode-select --install`).
From the repository root:

```sh
cd macos
swift build
swift test
./bundle.sh
open dist/Meltdown.app
```

The script ad-hoc signs the app for local use. Open the app bundle rather than
the raw SwiftPM executable so macOS can show the permission prompts.

## Set up dictation

1. Open the Meltdown menu-bar menu and allow **Microphone** and **Speech Recognition**.
   If English (US) on-device recognition is unavailable, enable English Dictation
   in Keyboard settings. Meltdown does not fall back to network transcription.
2. Optionally grant **Accessibility** for auto-paste. When auto-paste isn't
   available, Meltdown copies the result to the clipboard; press **⌘V** to paste it.
3. Use **Test a line** to check your setup. To dictate into another app, hold
   **⌥ Space**, speak, then release.
