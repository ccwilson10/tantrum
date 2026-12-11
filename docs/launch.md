# Launch checklist

Use the GitHub release as the one download destination. The Homebrew tap and Sparkle feed should both refer to those same signed bytes. See [the release guide](release.md) for commands.

## Before publishing

- [ ] Confirm the project and tap names. Create the public `ccwilson10/homebrew-tantrum` repository for the cask; do not imply the cask is in Homebrew's official catalog.
- [ ] Run the local release checks and test the universal DMG on clean Apple Silicon and Intel Macs. Verify microphone permission, optional Accessibility, offline dictation, and clipboard fallback. Measure time to first paste with a new user; the launch target is under one minute.
- [ ] Run the fixture and benchmark checks locally. Target at least 80% precision on stressed words, with no strong or shouting spans on the flat reads. Publish measured results and methodology, not the latency target as a claim.
- [ ] Compare the same ten prompts plain and marked in Claude Code, Cursor, and Devin. Check that the Devin input preserves the markup. Blind-review whether the replies address the intended emphasis; publish the results even if negative.
- [ ] Record a 30-second side-by-side in Claude Code: same frustrated line, plain vs marked. Show what was pasted; don't imply a better agent response unless the evaluation supports it. Add the clip to the release and pin the GitHub download above the fold in the README.
- [ ] Check the MIT license, contributor link, model and redistributable dependency notices, and a small `good first issue` for contributors.

## Publish

- [ ] Publish the GitHub release with the notarized DMG, checksum, appcast, compatibility notes, known limits, and demo URL.
- [ ] Update the tap from the generated `Casks/tantrum.rb`. Install from the public tap on a clean Mac and compare it with the direct download.
- [ ] Confirm the stable appcast URL and test a real update from the prior version when available.
- [ ] Post the demo and the GitHub link. Watch issues for installation and permission problems first.

## Draft copy

**Show HN:** Show HN: Tantrum – push-to-talk dictation that marks what you emphasize

> Regular dictation gives you the words but loses what you stressed. Tantrum adds Markdown emphasis based on how you said them, then pastes the text into whatever field is focused. Speech recognition and scoring run on your Mac. The GitHub repo has the macOS download and a plain-vs-marked demo: https://github.com/ccwilson10/tantrum

**Social:**

> “Why is this still failing?” hits differently when you stress *still*. Tantrum turns spoken emphasis into Markdown and pastes it into any text field. Local on Mac, open source: https://github.com/ccwilson10/tantrum
