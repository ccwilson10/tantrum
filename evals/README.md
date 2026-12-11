# Tantrum evaluations

Run from the repo root with Python 3.10+. The CLI uses only the standard library.

## Blind agent benchmark (manual, not CI)

1. Run `python -m evals sheets ../tantrum-run/submissions`. The ten authored,
   dictation-style prompt pairs use the same words in plain and marked form;
   they are not recordings or measured pipeline outputs.
2. Follow each sheet's instructions. Run both variants in independent sessions
   with identical model, starting workspace, and settings (including preamble,
   if any). Record those settings for publication. Complete all 60 responses
   across Claude Code, Cursor, and Devin, and record Devin's literal asterisk
   and bracket composer check as `true` or `false`.
3. Run `python -m evals blind ../tantrum-run/submissions ../tantrum-run/review.json ../tantrum-run/private/key.json`.
   Share **only** the review packet. Keep sheets, key, and any optional
   `--seed` private. The packet shuffles pairs and A/B positions and omits
   agent and variant metadata; response text could still contain clues.
4. Have a blind reviewer set each `choice` to `"A"`, `"B"`, or `"tie"`. Run
   `python -m evals summarize ../tantrum-run/review.json ../tantrum-run/private/key.json`.
   Publish the Markdown table and composer result in the README regardless of
   outcome. Treat the 30 comparisons as descriptive, not proof of a general effect.

## Threshold and VADER cutoff tuning

Run `python -m evals grid` to print the 27 settings combinations. They cross
the default thresholds `[1.0, 1.75, 2.5]` shifted together by −0.25, 0, or
+0.25; marking budgets 0.20, 0.25, or 0.30; and symmetric VADER cutoffs
0.30, 0.40, or 0.50. Run the actual pipeline for each combination on the
same clips, holding all other settings, transcription, and baseline fixed.

Put one JSON sidecar per clip in a labels directory. Use the pipeline's exact
word tokens (including punctuation), annotate stressed word indices (zero-based)
and label each sentence with the desired tone tag or `null`:

```json
{"id":"login-stressed","flat":false,"words":["Fix","the","login","test."],"stressed":[2],"tone_tags":["frustrated"]}
```

Include flat clips with `"flat":true` and `"stressed":[]`, as well as clips
with stressed words. Include tagged and untagged sentences for meaningful
cutoff tuning. Supply a single JSON array of pipeline runs; this is one entry:

```json
{
  "settings": {"thresholds":[1.0,1.75,2.5],"max_marked_fraction":0.25,"polarity_threshold":0.4},
  "clips": [
    {"id":"login-stressed","words":["Fix","the","login","test."],"levels":[0,0,2,0],"tone_tags":["frustrated"]}
  ]
}
```

Supply every labeled clip in every run. Export the **emitted** word levels
(0 for unmarked, 1–3 for marked, after budget and code-token protection),
and one final tone tag or `null` per sentence, in order. This contract
lets the harness measure the pipeline without reimplementing fusion or VADER.

Run `python -m evals tune runs.json labels/`. The JSON report includes
micro-averaged word precision and recall and exact tone-tag F1. Candidates
must have precision ≥0.80 and no flat clip with level 2 or 3. Among those,
prefer higher recall, then precision, then tone-tag F1, then fewer false
tags, then the spec defaults; remaining ties use grid order. With no
eligible candidate the report has `"selected":null` and the command exits 1.

Tests: `python -m pytest evals/tests`.
