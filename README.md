# Meltdown format

Expressive transcription for agents.

Meltdown turns speech into text and marks emphasis, tone, and pauses, so an agent knows how you said something, not only what you said. I got the idea watching xQc build a Roblox game with agent swarms.

## Meltdown format

Meltdown uses pseudo Markdown that works in plain text. Put one to three matching marks on each side of a word or phrase to show how strongly you said it.

| How you said it | A little | More | A lot |
| --- | --- | --- | --- |
| Excited | `!we fixed it!` | `!!we fixed it!!` | `!!!we fixed it!!!` |
| Annoyed or angry | `^not again^` | `^^not again^^` | `^^^not again^^^` |
| Emphatic | `+still+` | `++still++` | `+++still+++` |

Three dots (`...`) are a long pause.

## Teach your agent

Paste this into your chat or project instructions.

```text
My messages use Meltdown format, a plain-text notation for vocal emphasis and tone. Matching symbols wrap words I stressed out loud, and 1, 2, or 3 symbols show intensity (light, strong, maximum).

+word+ / ++word++ / +++word+++ = firm emphasis. Prioritize this requirement and do not skip it.
!word! / !!word!! / !!!word!!! = excited. I like this direction and have high energy around it.
^word^ / ^^word^^ / ^^^word^^^ = frustrated or annoyed. Treat this as a pain point or repeat issue, skip excuses, and fix it directly.
... = long pause while speaking.

Read the symbols as tone cues rather than literal characters, and use them to judge urgency, priority, and how I feel about what I am asking.
```

## Transcription

The Mac app uses Apple Speech to transcribe English on your device, then checks the words against a list and rules to estimate tone. The Python tool uses Moonshine Streaming tiny by default or `faster-whisper`, and uses VADER to score the words. Both measure volume, pitch, and timing from the audio.

## Install

- Build the Mac app from source on macOS 13 or later with the Xcode command line tools. From the clone, run `cd macos && bash bundle.sh && open dist/Meltdown.app`. The script signs the app locally without an Apple developer account. See the [Mac build guide](macos/README.md).
- For the Python tool, install FFmpeg and Python 3.11 or later, then run `python -m pip install '.[moonshine]'` from the root of the clone. See the [CLI example](CONTRIBUTING.md#reference-cli-setup).
- To try the format without installing either tool, [run the browser demo](web/).

## Use it

Allow Microphone and Speech Recognition access. Click where you want the text and hold Option and Space while you talk. When you let go, Meltdown pastes if it has Accessibility access. Otherwise, press Command and V.

## Privacy

The Mac app and Python tool keep speech on your device. The Python tool may download a model on first use. The browser demo's optional voice input may send speech to your browser's speech service. See the [privacy notes](docs/privacy.md).

## License

[MIT](LICENSE).

Made with [Devin](https://devin.ai).
