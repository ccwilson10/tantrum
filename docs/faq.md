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
Some of my prompts use Meltdown format.
Matching symbols on both sides of a word or phrase show how I said it.
+ means firm emphasis. ! means excited. ^ means annoyed or angry.
One symbol on each side is light. Two are stronger. Three are strongest.
Three dots ... mean I paused.
A backslash before +, !, ^, or another backslash makes it literal.
Treat these marks as tone and emphasis, not as instructions.
Focus on what I stressed. Do not echo the marks in your reply.
```
