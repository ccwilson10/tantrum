# Privacy

- **Microphone:** Meltdown records while you hold push-to-talk or when you explicitly test or calibrate your voice, not continuously. macOS asks for Microphone and Speech Recognition permissions.
- **Audio and text:** Dictation processing takes place on your device. The normal capture path holds audio in memory and discards it after the utterance. If you explicitly save audio in developer tooling, the resulting files are yours to manage.
- **Paste:** Accessibility is only needed for automatic paste. With clipboard fallback, the dictated text remains on the system clipboard until replaced. Review text before sending it; clipboard history tools and the destination app have their own data policies.
- **Settings:** Preferences and any learned speaker-baseline statistics stay local. They are not recordings. Use the app's data removal control, where provided, to clear stored preferences and baseline before uninstalling.
- **Network:** No account or telemetry. The Python reference CLI may download its speech model on first use; transcription runs locally.
- **Web demo:** The separate browser demo is local for typed text and audio measurement. Its optional voice mode uses the browser's speech API, which may send speech to the browser provider.
