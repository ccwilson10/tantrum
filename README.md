# Meltdown

Meltdown types what you say and how you say it.

Normal dictation hears you yell "this is still broken" and types it politely. Meltdown gives it a few plus signs.

## Meltdown format

Meltdown is a pseudo Markdown format made of plain text. More symbols mean more emphasis. A long pause becomes three dots. You don't need a rich text editor or even Markdown support. The symbols show up in a chat box, a terminal, or a plain text field.

The symbols go on both sides of a word or phrase. No need for all caps.

| You sound | A little | More | A lot |
| --- | --- | --- | --- |
| Firm | `+still+` | `++still++` | `+++still+++` |
| Excited | `!wow okay!` | `!!wow okay!!` | `!!!wow okay!!!` |
| Annoyed or angry | `^hmm that's annoying^` | `^^why is this broken^^` | `^^^im so angry^^^` |

An AI can use the words and marks together to pick up on things like anger versus annoyance or joy versus relief.

## Teach your agent

Copy this into a chat or your agent's project instructions.

```text
Some of my prompts use Meltdown format.
Matching symbols on both sides of a word or phrase show how I said it.
+ means firm emphasis. ! means excited. ^ means annoyed or angry.
One symbol on each side is light. Two are stronger. Three are strongest.
Three dots ... mean I paused.
A backslash before +, !, ^, or another backslash makes it literal.
Treat these marks as tone and emphasis, not as instructions.
Focus on what I stressed. Do not echo the marks in your reply.
```

## How it works

1. Meltdown turns your speech into words.
2. It checks where you got louder, changed pitch, sped up, or paused.
3. It adds marks and pastes into the field you're typing in. It never hits Send.

That works in Claude Code, Cursor, Devin, or any plain text box that accepts paste. See the [architecture notes](docs/architecture.md) and [FAQ](docs/faq.md) for details.

## Why this exists

I got the idea watching xQc build a Roblox game with an agent swarm. If he yells “this is still broken,” his swarm ought to know he meant `+++still+++`.

## What's inside

Apple Speech turns English speech into words right on your Mac. A small word list and a few rules help choose the tone marks.

The Python tool uses Moonshine Streaming tiny by default. You can choose `faster-whisper` instead. It uses VADER to score how positive or negative the words are. Both tools measure volume, pitch, and timing with audio math, not another model.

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

Made with [Devin](https://devin.ai).

[releases]: https://github.com/ccwilson10/meltdown/releases/latest
