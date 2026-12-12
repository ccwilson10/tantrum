# Meltdown

Meltdown types what you say and how you say it.

Normal dictation hears you yell "this is still broken" and types it politely. Meltdown gives it a few more asterisks.

## Meltdown format

Meltdown is a pseudo Markdown format made of plain text. More symbols mean more emphasis. A long pause becomes three dots. You don't need a rich text editor or even Markdown support. The symbols show up in a chat box, a terminal, or a plain text field.

Here's the format we're building. The symbols sit next to the words, so we don't have to put them in all caps.

| You sound | A little | More | A lot |
| --- | --- | --- | --- |
| Firm | `*still*` | `**still**` | `***still***` |
| Excited | `!wow okay!` | `!!wow okay!!` | `!!!wow okay!!!` |
| Annoyed or angry | `^hmm that's annoying^` | `^^why is this broken^^` | `^^^im so angry^^^` |

Today's builds already use asterisks for three levels of emphasis. They still use caps for the strongest level and can add `[excited]` or `[frustrated]` tags instead of the mood symbols above. An AI can use the words and marks together to pick up on things like anger versus annoyance or joy versus relief.

## How it works

1. Meltdown turns your speech into words.
2. It checks where you got louder, changed pitch, sped up, or paused.
3. It adds marks and pastes into the field you're typing in. It never hits Send.

That works in Claude Code, Cursor, Devin, or any plain text box that accepts paste. See the [architecture notes](docs/architecture.md) and [FAQ](docs/faq.md) for details.

## Why this exists

I got the idea watching xQc build a Roblox game with an agent swarm. If he yells “this is *still* broken,” his swarm ought to know which word he leaned on. I built Meltdown with [Devin][devin] and a swarm of my own.

## What's inside

On Mac, Apple's on-device Speech turns English speech into words. A small built-in word list and a few rules help choose tone tags.

The Python tool uses Moonshine Streaming tiny by default or faster-whisper if you choose it. It uses VADER to score how positive or negative the words are. Both tools measure volume, pitch, and timing with audio math, not another model.

Transcription and scoring run on your device in the Mac app and Python tool. Neither sends your speech to a cloud AI. The [browser demo](web/) is separate. Its optional voice mode may use your browser's online speech service.

## Install

When the first Mac release is out, [download the DMG][releases] and drag Meltdown to Applications. Once the Homebrew tap is live, you can also run this.

```sh
brew install --cask ccwilson10/meltdown/meltdown
```

To build it yourself, see the [contributor guide](CONTRIBUTING.md).

## Use it

Open the app and allow Microphone and Speech Recognition access. Click where you want the text. Hold Option and Space, talk, then let go.

If you allow Accessibility access, Meltdown pastes for you. If not, press Command and V.

## Privacy

No account or tracking. The Python tool may download a speech model on first use, and app update checks go online. Neither sends what you said. Your rants stay between you and your computer until you decide to share them. See [privacy](docs/privacy.md).

## License

[MIT](LICENSE).

[releases]: https://github.com/ccwilson10/meltdown/releases/latest
[devin]: https://devin.ai
