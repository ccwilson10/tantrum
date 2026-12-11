# Architecture

Tantrum is a local capture → scores → text pipeline. The Python reference processes complete audio files: it uses FFmpeg to decode, Moonshine by default (or Whisper) to obtain word timestamps, and VADER when tone tags are enabled. It prints output to the terminal. The native menu-bar app is the separate push-to-talk workflow.

The intended streaming path is:

1. **Capture:** Open the mic while the hotkey is held. Stream 16 kHz mono frames to speech recognition and prosody extraction in parallel.
2. **Transcribe:** Keep an on-device recognizer warm during speech. Use word timestamps to line up the text with the acoustic features. The design favors streaming Moonshine for latency, with batch Whisper as a reference option.
3. **Score:** Measure relative loudness, pitch, timing and pauses; normalize against the utterance and, when available, a local speaker baseline. Use lightweight text sentiment (VADER in the reference design) for polarity. Loudness or pitch alone cannot distinguish frustration from excitement.
4. **Fuse and render:** Use prosody for emphasis and reserve tone tags for strong intensity plus strong polarity. Prefer unmarked text to false emphasis. Keep filenames and identifiers intact, escape literal asterisks, and guard leading command characters for agent CLIs.
5. **Deliver:** On release, finish the last audio chunk, render, and paste into the focused field. Fall back to the clipboard when auto-paste isn't available. Tantrum doesn't submit the text.

## Smallest useful release

Start with one macOS app, one English on-device recognizer, Markdown emphasis, and a clipboard fallback. Use the same signed DMG for direct download, Homebrew, and full Sparkle updates. This avoids a separate updater backend, plugin per agent, and another model for emotion detection. Keep optional tone tags only if the evaluation shows that they improve results; there is no need to block emphasis on that question. Defer other languages, platforms, and model variants.

The design aims for work during speech, not a batch job on release. About 10 ms from release to paste and under 100 MB of model weights are design targets, not measured claims. The Python reference uses Moonshine's batch transcription API, even with the streaming model, so its benchmark does not measure live latency. Verify the chosen build on real Macs and publish the test setup alongside results.
