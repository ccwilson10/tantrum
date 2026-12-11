# FAQ

**Do I need an agent plugin?** No. Tantrum sends text to the focused field rather than talking to an agent API. The markup works without a preamble; a short explanation in your project's agent instructions can help the agent interpret it consistently.

**What if nothing pastes?** Check that you can record with the mic, focus a nonsensitive text field, and try **⌘V**. If that works, allow Tantrum in **System Settings → Privacy & Security → Accessibility** for auto-paste. Some fields block paste; don't use password fields as the first-run test.

**Why was a word marked (or missed)?** Tantrum uses changes in loudness, pitch, and timing to estimate what you stressed. Mic gain, background noise, and speaking at one intensity throughout a sentence can weaken those signals. The plain mode is available when formatting would get in the way.

**Can it tell if I'm angry or sarcastic?** No. Tags such as `[frustrated]` reflect high intensity plus text polarity; they aren't judgments about the speaker. Sarcasm, quiet anger, and dialect or language coverage beyond the initial English scope are not promised.

**Do I need an internet connection?** The native release is designed to include what it needs for dictation. Downloading the app or checking for updates uses the network. Installing a development environment can involve additional downloads.

**What platforms does it ship on?** The desktop release starts with macOS; use the compatibility notes attached to the DMG. The Python reference CLI is for development, not an equivalent desktop installer.
