# FAQ

**Do I need an agent plugin or a rich text editor?** No. Meltdown pastes plain text into the focused field. The symbols are visible even if the editor doesn't render Markdown. Use the [prompt below](#teach-your-agent) to explain the marks to your agent.

**What if nothing pastes?** Check that you can record with the mic, focus a nonsensitive text field, and try **⌘V**. If that works, allow the app in **System Settings → Privacy & Security → Accessibility** for auto-paste. Some fields block paste; don't use password fields as the first-run test.

**Why was a word marked (or missed)?** Meltdown uses changes in loudness, pitch, and timing to estimate what you stressed. Mic gain, background noise, and speaking at one intensity throughout a sentence can weaken those signals. The plain mode is available when formatting would get in the way.

**Can it tell if I'm angry or sarcastic?** No. Marks such as `^^not again^^` combine how much you stressed the words with how positive or negative the words sound. They do not tell the agent exactly what you feel.

**Do I need an internet connection?** Native dictation requires the Mac's English on-device speech recognition to be available; it does not fall back to network recognition. Downloading the app, fetching a model for the Python CLI on first use, or checking for app updates uses the network.

**What platforms does it ship on?** The desktop release starts with macOS; use the compatibility notes attached to the DMG. The Python reference CLI is for development, not an equivalent desktop installer.

## Teach your agent

Copy this into a chat or your agent's project instructions.

```text
My messages use Meltdown format, a plain-text notation for vocal emphasis and tone. Matching symbols wrap words I stressed out loud, and 1, 2, or 3 symbols show intensity (light, strong, maximum).

+word+ / ++word++ / +++word+++ = firm emphasis. Prioritize this requirement and do not skip it.
!word! / !!word!! / !!!word!!! = excited. I like this direction and have high energy around it.
^word^ / ^^word^^ / ^^^word^^^ = frustrated or annoyed. Treat this as a pain point or repeat issue, skip excuses, and fix it directly.
... = long pause while speaking.

Read the symbols as tone cues rather than literal characters, and use them to judge urgency, priority, and how I feel about what I am asking.
```
