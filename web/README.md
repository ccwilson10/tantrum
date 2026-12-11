# Tantrum browser demo

A zero-dependency static landing page and interactive voice-to-Markdown concept demo. All files for this site live in `web/`; it does not depend on the Python or Swift app.

## Run

From the repository root:

```sh
python3 -m http.server 4173 --bind 0.0.0.0 --directory web
```

Open `http://localhost:4173`. Microphone access requires localhost or HTTPS. No build, package install, account, API key, telemetry, or server-side code is needed. Serve the directory on any static HTTPS host (for example, Cloudflare Pages with no build command and output directory `web`). No GitHub Actions are included.

## Verify

```sh
node --test web/core.test.mjs
node --check web/app.mjs
```

Browser checks: choose each example; edit text; cycle emphasis; reach the 25% marking limit; copy exact Markdown; confirm identifiers cannot be marked; use a 360px-wide viewport; try microphone denial and an unsupported browser. Voice capture requires both a supported speech service and a real microphone; mocked recognition cannot establish its accuracy.

## What the demo does (and does not do)

- Examples and text editing are fully in-browser. Text is rendered with `textContent`, never interpreted as HTML. Nothing is persisted or sent by Tantrum.
- Manual emphasis cycles through normal, `*emphasis*`, `**strong**`, and `***SHOUTING***`. At most floor(word count / 4) words can be marked. Code-like tokens are protected, literal asterisks escaped, and unsafe CLI prefixes guarded.
- Tone is selected by the user, not detected. A tone wrapper appears only when a word has level 2 or 3 emphasis. It applies to the whole demo prompt, not a per-sentence classifier.
- Optional browser dictation uses the Web Speech API, which **may send speech to Apple/Google**. It is off until the user checks the disclosure and taps Start. Support depends on browser, device, permissions, network, and speech service availability; feature detection alone does not guarantee it works.
- Web Audio measures relative loudness in memory. Speech-result arrival times are divided evenly among words, so word emphasis is approximate. It does **not** run the native pipeline, measure pitch/rate, use a speaker baseline, or claim forced alignment. Browser/OS automatic gain control can flatten the signal despite requested constraints. Words remain editable for correction.
- Capture ends on Stop, 30-second timeout, service error/end, hidden page, or page exit; microphone tracks, audio context, and in-memory samples are released. Empty/failed recognition preserves the existing prompt. No audio file is created. The speech provider's handling of submitted audio is outside Tantrum's control.
- The app manifest and icons support adding the page to a home screen. No service worker is registered and no offline-install guarantee is made. There are no third-party fonts, scripts, or requests on page load.

The browser is an honest approximation for trying the product idea. Local/offline transcription, automatic polarity, per-word alignment, release-to-paste speed, and cross-app paste belong to the native app and reference pipeline, not this page. No download button is shown until an actual packaged release exists.
