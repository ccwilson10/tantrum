# Privacy

- **Microphone:** Tantrum records when you hold push-to-talk, not continuously. It needs macOS Microphone permission to capture speech.
- **Audio and text:** Dictation processing takes place on your device. The normal capture path holds audio in memory and discards it after the utterance. If you explicitly save audio in developer tooling, the resulting files are yours to manage.
- **Paste:** Accessibility is only needed for automatic paste. With clipboard fallback, the dictated text remains on the system clipboard until replaced. Review text before sending it; clipboard history tools and the destination app have their own data policies.
- **Settings:** Preferences and any learned speaker-baseline statistics stay local. They are not recordings. Use the app's data removal control, where provided, to clear stored preferences and baseline before uninstalling.
- **Network:** No account or telemetry. The Sparkle update channel contacts GitHub when updates are checked or downloaded. Those requests don't include your dictation. Disable automatic update checks if you want the app to stay offline; you can still install a newer DMG manually.
