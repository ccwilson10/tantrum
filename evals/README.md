# Meltdown evaluations

Run from the repo root with Python 3.10+. The CLI uses only the standard library.

## Blind agent benchmark (manual, not CI)

1. Run `python -m evals sheets ../meltdown-run/submissions`. The ten authored,
   dictation-style prompt pairs use the same words in plain and marked form;
   they are not recordings or measured pipeline outputs. Meltdown's
   pseudo-Markdown is plain text and needs no rich-text editor. Wrap the word
   or phrase on both sides with matching symbols; repeat them one to three
   times for intensity:

   - Firm: `+still+`, `++still++`, `+++still+++`.
   - Excited: `!wow okay!`, `!!wow okay!!`, `!!!wow okay!!!`.
   - Annoyed or angry: `^hmm that's annoying^`, `^^why is this broken^^`, `^^^im so angry^^^`.
   - Long pause: `...`.

   Keep the original capitalization at every level.
2. Follow each sheet's instructions. Run both variants in independent sessions
   with identical model, starting workspace, and settings (including preamble,
   if any). Record those settings for publication. Complete all 60 responses
   across Claude Code, Cursor, and Devin, and record whether Devin's composer
   preserves the literal `+ ! ^ ...` symbols as `true` or `false`.
   Regenerate any sheets and review artifacts from older benchmark formats;
   they do not verify the current markup.
3. Run `python -m evals blind ../meltdown-run/submissions ../meltdown-run/review.json ../meltdown-run/private/key.json`.
   Share **only** the review packet. Keep sheets, key, and any optional
   `--seed` private. The packet shuffles pairs and A/B positions and omits
   agent and variant metadata; response text could still contain clues.
4. Have a blind reviewer set each `choice` to `"A"`, `"B"`, or `"tie"`. Run
   `python -m evals summarize ../meltdown-run/review.json ../meltdown-run/private/key.json`.
   Publish the Markdown table and composer result in the README regardless of
   outcome. Treat the 30 comparisons as descriptive, not proof of a general effect.

### Copyable agent preamble (optional)

If you use this preamble, give it to the agent in both the plain and marked runs.

```text
I use Meltdown to show how I said a phrase. Matching symbols on both sides
mark firm emphasis (+still+), excitement (!wow okay!), or annoyance or
anger (^why is this broken^). Two or three repeats on each side mean stronger
delivery. Three dots (...) mean a long pause. Read the marked words in
context and pay particular attention to the parts I emphasized.
```

## Threshold and VADER cutoff tuning

Run `python -m evals grid` to print the 27 settings combinations. They cross
the default thresholds `[1.0, 1.75, 2.5]` shifted together by −0.25, 0, or
+0.25; marking budgets 0.20, 0.25, or 0.30; and symmetric VADER cutoffs
0.30, 0.40, or 0.50. Run the actual pipeline for each combination on the
same clips, holding all other settings, transcription, and baseline fixed.

Put one JSON sidecar per clip in a labels directory. Use the pipeline's exact
word tokens (including punctuation), annotate stressed word indices (zero-based)
and label each sentence with its intended tone: `"firm"`, `"excited"`,
`"annoyed"` (including anger), or `null` if no emphasis is intended:

```json
{"id":"login-stressed","flat":false,"words":["Fix","the","login","test."],"stressed":[2],"sentence_tones":["annoyed"]}
```

Include flat clips with `"flat":true` and `"stressed":[]`, as well as clips
with stressed words. Include sentences with and without an emotional tone for meaningful
cutoff tuning. Supply a single JSON array of pipeline runs; this is one entry:

```json
{
  "settings": {"thresholds":[1.0,1.75,2.5],"max_marked_fraction":0.25,"polarity_threshold":0.4},
  "clips": [
    {"id":"login-stressed","words":["Fix","the","login","test."],"levels":[0,0,2,0],"sentence_tones":["annoyed"]}
  ]
}
```

Supply every labeled clip in every run. Export the **emitted** word levels
(0 for unmarked, 1–3 for marked, after budget and code-token protection),
and one emitted tone per sentence, in order. Use `"excited"` or `"annoyed"`
if the sentence has that emphasis, `"firm"` if it has only firm emphasis,
and `null` if it has no emphasis. This contract
lets the harness measure the pipeline without reimplementing fusion or VADER.

Run `python -m evals tune runs.json labels/`. The JSON report includes
micro-averaged word precision and recall and exact sentence-tone F1. Candidates
must have precision ≥0.80 and no flat clip with level 2 or 3. Among those,
prefer higher recall, then precision, then sentence-tone F1, then fewer
incorrect tones, then the spec defaults; remaining ties use grid order. With no
eligible candidate the report has `"selected":null` and the command exits 1.

Tests: `python -m pytest evals/tests`.
