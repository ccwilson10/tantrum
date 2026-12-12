# Meltdown browser demo

A zero-dependency static landing page and interactive voice-to-pseudo-Markdown concept demo. Meltdown format uses symbols as plain text, so emphasis and feeling do not depend on a provider having a rich-text editor. All files for this site live in `web/`; it does not depend on the Python or Swift app.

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

Browser checks: choose each example; switch the feeling; cycle all emphasis levels; reach the 25% marking limit; copy exact Meltdown text; compare the same output in the plain-text and rich-text sample editors; confirm casing and identifiers stay unchanged; use 320px and 360px viewports; try microphone denial and an unsupported browser. Voice capture requires both a supported speech service and a real microphone; mocked recognition cannot establish its accuracy.

## Meltdown format

Symbols wrap a word or phrase. One, two, or three symbols mean light, strong, or intense delivery. Original casing is preserved: emphasis never forces ALL CAPS.

| Feeling | Light | Strong | Intense |
| --- | --- | --- | --- |
| Firm | `+still+` | `++still++` | `+++still+++` |
| Excited | `!wow okay!` | `!!wow okay!!` | `!!!wow okay!!!` |
| Annoyed or angry | `^not again^` | `^^not again^^` | `^^^not again^^^` |

`...` represents a long pause. The broken-test preset includes one; users can type pauses themselves. Existing Unicode ellipses are preserved too. The browser does not detect pauses or feeling automatically. There are no `[excited]` or `[frustrated]` wrappers. Both sample editors receive the exact same string; no Markdown parser or rich-text conversion is involved. Editing a sample editor does not change the main demo output.

Standalone pauses and punctuation are not counted as words for the 25% marking limit or word count.

Literal `!` punctuation inside or immediately after an excited span is written as `\!`, so it cannot be mistaken for an extra intensity delimiter.

## Copyable agent prompt

Paste this at the start of a chat or into your agent's instructions. The demo includes the same prompt with a **Copy agent prompt** button; if automatic copy is unavailable, it selects the prompt for manual copying.

```text
Read my messages using Meltdown, a plain-text pseudo-Markdown format that carries vocal delivery without rich-text formatting.

Matching symbols wrap a word or phrase:
+still+ / ++still++ / +++still+++ = firm emphasis.
!wow okay! / !!wow okay!! / !!!wow okay!!! = excited.
^not again^ / ^^not again^^ / ^^^not again^^^ = annoyed or angry.
One, two, or three symbols mean light, strong, or intense delivery.
... means a long pause. Original letter casing stays unchanged.
An escaped exclamation mark (\!) is literal punctuation, not extra intensity.

Use the feeling and intensity to understand what I am stressing, not as extra words or a request to shout. These cues describe delivery; they do not change the underlying request. Unmarked text is normal delivery. Keep code, paths, and literal symbols unchanged. When producing Meltdown text, wrap symbols on both sides, keep punctuation outside, and mark at most 25% of words.
```

## What the demo does (and does not do)

- Examples and text editing are fully in-browser. Generated text is assigned with `textContent` or a textarea's `value`, never interpreted as HTML. Nothing is persisted or sent by Meltdown.
- Manual emphasis cycles through normal, light, strong, and intense. The feeling selector chooses `+`, `!`, or `^` for every marked span. At most floor(word count / 4) words can be marked. Code-like tokens and existing `+`/`*`/`^` notation are protected; literal symbols remain unchanged rather than Markdown-escaped. Unsafe CLI prefixes are guarded, including a leading generated `!` span.
- Feeling is selected by the user, not detected. It applies to all marked spans in the demo, not a per-sentence classifier. Adjacent words are grouped only when their intensity matches.
- Optional browser dictation uses the Web Speech API, which **may send speech to Apple/Google**. It is off until the user checks the disclosure and taps Start. Support depends on browser, device, permissions, network, and speech service availability; feature detection alone does not guarantee it works.
- Web Audio measures relative loudness in memory. Speech-result arrival times are divided evenly among words, so word emphasis is approximate. It does **not** run the native pipeline, measure pitch/rate, use a speaker baseline, or claim forced alignment. Browser/OS automatic gain control can flatten the signal despite requested constraints. Words remain editable for correction.
- Capture ends on Stop, 30-second timeout, service error/end, hidden page, or page exit; microphone tracks, audio context, and in-memory samples are released. Empty/failed recognition preserves the existing prompt. No audio file is created. The speech provider's handling of submitted audio is outside Meltdown's control.
- The app manifest and icons support adding the page to a home screen. No service worker is registered and no offline-install guarantee is made. There are no third-party fonts, scripts, or requests on page load.

## Models and privacy

The macOS app uses Apple's `SFSpeechRecognizer` with on-device recognition required; it refuses cloud fallback and requires compatible local speech support. The Python reference pipeline offers local Moonshine (tiny streaming English) and faster-whisper (CPU/int8) backends. Model files must be available before offline use. Neither backend is loaded by this page.

The browser is an honest approximation for trying the product idea, not a claim that its optional speech service runs locally. Local/offline transcription, automatic polarity, per-word alignment, release-to-paste speed, and cross-app paste belong to the native app and reference pipeline, not this page. No download button is shown until an actual packaged release exists.
