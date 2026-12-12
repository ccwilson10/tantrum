# Meltdown

Expressive transcription for agents.

I got the idea for Meltdown watching xQc build a Roblox game with agent swarms. Such passionate, enthusiastic prompting was reduced to plain text. I wanted the agents to know he was screaming with the excitement of a general cornering an enemy commander.

So I made a plain text format for emotions. I think `this is +++still+++ broken` tells an agent something `this is still broken` doesn't. The agent has already had a go at fixing it, and the fix didn't work.

## Meltdown format

Put the same marks on both sides of a word or phrase. It's pseudo Markdown, except the marks are meant to stay visible so agents can read them as plain text. You can type them in a chat box or terminal without a rich text editor. One mark on each side is a little, two is more, and three is a lot.

| How you said it | A little | More | A lot |
| --- | --- | --- | --- |
| Excited | `!we fixed it!` | `!!we fixed it!!` | `!!!we fixed it!!!` |
| Annoyed or angry | `^not again^` | `^^not again^^` | `^^^not again^^^` |
| Emphatic | `+still+` | `++still++` | `+++still+++` |

Three dots (`...`) are a long pause.

## Teach your agent

Paste this into your chat or your agent's project instructions so it knows what the marks mean.

```text
My messages use Meltdown format, a plain-text notation for vocal emphasis and tone. Matching symbols wrap words I stressed out loud, and 1, 2, or 3 symbols show intensity (light, strong, maximum).

+word+ / ++word++ / +++word+++ = firm emphasis. Prioritize this requirement and do not skip it.
!word! / !!word!! / !!!word!!! = excited. I like this direction and have high energy around it.
^word^ / ^^word^^ / ^^^word^^^ = frustrated or annoyed. Treat this as a pain point or repeat issue, skip excuses, and fix it directly.
... = long pause while speaking.

Read the symbols as tone cues rather than literal characters, and use them to judge urgency, priority, and how I feel about what I am asking.
```

## Transcription

Typing the marks yourself is one thing, but the idea was to pick up anger, excitement, and emphasis from the recording itself. How loud you get relative to the rest of what you're saying, how your pace and pitch change, and whether the words sound positive or negative can all help Meltdown decide which marks to use.

That became Meltdown for Mac, a tiny, free, open source app that runs locally. It uses Apple Speech to transcribe English on your Mac and a small word list and a few rules to estimate tone. Then it pastes the text where you were working.

The Python tool uses Moonshine Streaming tiny by default or `faster-whisper` if you prefer. It uses VADER to score the sentiment of the words. Both the Mac app and the Python tool measure volume, pitch, and timing directly from the audio without another model.

See the [architecture notes](docs/architecture.md) or the [FAQ](docs/faq.md).

## Install

When the Mac release is out, [download the DMG](https://github.com/ccwilson10/meltdown/releases/latest) and drag Meltdown to Applications. Once the tap is live, you can install it with Homebrew.

```sh
brew install --cask ccwilson10/meltdown/meltdown
```

To build it yourself, see the [contributor guide](CONTRIBUTING.md).

## Use it

Open Meltdown and allow Microphone and Speech Recognition access. Click where you want the text, then hold Option and Space while you talk and let go when you're done.

If you allow Accessibility access, Meltdown pastes for you. If not, press Command and V.

## Privacy

The Mac app and Python tool process your speech on your device without an account or tracking. The Python tool may download a model on first use, and the Mac app can check for updates online, but neither sends your dictation.

The [browser demo](web/) is separate. If you turn on voice input there, your browser may send speech to its speech service. See the [privacy notes](docs/privacy.md).

## License

[MIT](LICENSE).

Made with [Devin](https://devin.ai).
