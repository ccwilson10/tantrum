# Architecture

Meltdown is a local capture → scores → text pipeline. The Python reference uses FFmpeg to decode audio files, Moonshine Streaming tiny by default (or faster-whisper) to obtain word timestamps, and VADER to score the words. The Mac menu-bar app uses Apple's on-device Speech for English and a small local word list with rules for tone. Both use signal math, not another model, to measure stress.

The intended streaming path is:

1. **Capture:** Open the mic while the hotkey is held. Stream 16 kHz mono frames to speech recognition and prosody extraction in parallel.
2. **Transcribe:** Keep an on-device recognizer warm during speech. Use word timestamps to line up the text with the acoustic features. The design favors streaming Moonshine for latency, with batch Whisper as a reference option.
3. **Score:** Measure relative loudness, pitch, timing and pauses; normalize against the utterance and, when available, a local speaker baseline. Use lightweight text sentiment (VADER in the reference design) for polarity. Loudness or pitch alone cannot distinguish frustration from excitement.
4. **Write the marks.** Use voice stress to choose the number of marks and word choice to pick the tone. Wrap words or phrases in `+`, `!`, or `^`. Write a long pause as `...`. Keep filenames and identifiers intact and escape literal marks with a backslash.
5. **Deliver:** On release, finish the last audio chunk, render, and paste into the focused field. Fall back to the clipboard when auto-paste isn't available. Meltdown doesn't submit the text.

## Smallest useful release

Start with one macOS app, one English recognizer that runs on the device, plain text emphasis, and a clipboard fallback. The [README](../README.md) shows the symbols and the [agent prompt](faq.md#teach-your-agent) explains them. Use the same signed DMG for direct download, Homebrew, and full Sparkle updates to avoid a separate updater backend.

The design aims for work during speech, not a batch job on release. About 10 ms from release to paste and under 100 MB of model weights are design targets, not measured claims. The Python reference uses Moonshine's batch transcription API, even with the streaming model, so its benchmark does not measure live latency. Verify the chosen build on real Macs and publish the test setup alongside results.
