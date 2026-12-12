# FAQ

**Do I need an agent plugin or a rich text editor?** No. Meltdown pastes plain text into the focused field. The symbols are visible even if the editor doesn't render Markdown. A short explanation in your project's agent instructions can help the agent interpret the marks consistently.

**What if nothing pastes?** Check that you can record with the mic, focus a nonsensitive text field, and try **⌘V**. If that works, allow the app in **System Settings → Privacy & Security → Accessibility** for auto-paste. Some fields block paste; don't use password fields as the first-run test.

**Why was a word marked (or missed)?** Meltdown uses changes in loudness, pitch, and timing to estimate what you stressed. Mic gain, background noise, and speaking at one intensity throughout a sentence can weaken those signals. The plain mode is available when formatting would get in the way.

**Can it tell if I'm angry or sarcastic?** No. Tags such as `[frustrated]` reflect high intensity plus text polarity; they aren't judgments about the speaker. Sarcasm, quiet anger, and dialect or language coverage beyond the initial English scope are not promised.

**Do I need an internet connection?** Native dictation requires the Mac's English on-device speech recognition to be available; it does not fall back to network recognition. Downloading the app, fetching a model for the Python CLI on first use, or checking for app updates uses the network.

**What platforms does it ship on?** The desktop release starts with macOS; use the compatibility notes attached to the DMG. The Python reference CLI is for development, not an equivalent desktop installer.
