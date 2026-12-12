# Meltdown

Meltdown is a Mac dictation app. Say “this is still broken” and really hit “still.” You get `this is +++still+++ broken`.

I got the idea watching xQc build a Roblox game with agent swarms. If he yells “this is still broken,” the agents should know they've already tried to fix it. Regular dictation leaves out the yelling.

## Meltdown format

It's pseudo Markdown. The marks are there to be read, not rendered. They work in a chat box or terminal, even without a rich text editor.

Put the same marks on both sides of a word or phrase. One on each side is a little, two is more, and three is a lot.

| How you said it | A little | More | A lot |
| --- | --- | --- | --- |
| Firm | `+still+` | `++still++` | `+++still+++` |
| Excited | `!we fixed it!` | `!!we fixed it!!` | `!!!we fixed it!!!` |
| Annoyed or angry | `^not again^` | `^^not again^^` | `^^^not again^^^` |

Three dots (`...`) are a long pause. No need for all caps. You can type the marks yourself.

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

## How it works

The Mac app uses Apple Speech to turn spoken English into text. It looks for changes in volume, pitch, and timing. A small word list and a few rules help it tell excitement from frustration. Then it pastes the result where you were typing. Sending it is still your problem.

The Python tool uses Moonshine Streaming tiny for speech by default, or `faster-whisper` if you prefer. It uses VADER to tell how positive or negative the words are. Both the Mac app and the Python tool measure changes in your voice directly from the audio. They don't need another model for that.

See the [architecture notes](docs/architecture.md) or the [FAQ](docs/faq.md).

## Install

When the Mac release is out, [download the DMG](https://github.com/ccwilson10/meltdown/releases/latest) and drag Meltdown to Applications. Once the tap is live, you can install it with Homebrew.

```sh
brew install --cask ccwilson10/meltdown/meltdown
```

To build it yourself, see the [contributor guide](CONTRIBUTING.md).

## Use it

Open Meltdown and allow Microphone and Speech Recognition access. Click where you want the text. Hold Option and Space while you talk. Let go when you're done.

If you allow Accessibility access, Meltdown pastes for you. If not, press Command and V.

## Privacy

The Mac app and Python tool process your speech on your device. No account or tracking. The Python tool may download a model the first time you run it, and the Mac app can go online to check for updates. Neither sends your dictation.

The [browser demo](web/) is separate. If you turn on voice input there, your browser may send speech to its speech service. See the [privacy notes](docs/privacy.md).

## License

[MIT](LICENSE).

Made with [Devin](https://devin.ai).
