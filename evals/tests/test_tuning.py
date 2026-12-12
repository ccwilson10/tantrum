import json

import pytest

from evals.__main__ import main
from evals.json_io import write_json


@pytest.fixture
def inputs(tmp_path, capsys):
    assert main(["grid"]) == 0
    grid = json.loads(capsys.readouterr().out)
    labels = tmp_path / "labels"
    words = ["Please", "fix", "the", "broken", "login", "before", "the", "demo."]
    for clip_id, flat in [("flat", True), ("stressed", False)]:
        write_json(labels / f"{clip_id}.json", {
            "id": clip_id, "words": words, "flat": flat, "stressed": [] if flat else [3, 4],
            "sentence_tones": [None if flat else "annoyed"],
        })
    runs = []
    for candidate in grid:
        thresholds = candidate["thresholds"]
        budget = candidate["max_marked_fraction"]
        cutoff = candidate["polarity_threshold"]
        flat_levels = [0] * len(words)
        if thresholds[0] == 0.75:
            flat_levels[4] = 2
        levels = [0, 0, 0, 2, 1, 0, 0, 0]
        if budget == 0.20:
            levels[4] = 0
        if budget == 0.30:
            levels[5] = 1
        runs.append({
            "settings": candidate,
            "clips": [
                {"id": "flat", "words": words, "levels": flat_levels,
                 "sentence_tones": ["excited" if cutoff == 0.30 else None]},
                {"id": "stressed", "words": words, "levels": levels,
                 "sentence_tones": ["firm" if cutoff == 0.40 else "annoyed"]},
            ],
        })
    return tmp_path / "runs.json", labels, runs


def test_grid_selects_best_eligible_settings(inputs, capsys):
    path, labels, runs = inputs
    assert len(runs) == 27
    write_json(path, runs)
    assert main(["tune", str(path), str(labels)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["selected"] == {
        "thresholds": [1.0, 1.75, 2.5], "max_marked_fraction": 0.25, "polarity_threshold": 0.50,
    }
    assert any(row["flat_clips_with_level_2_or_3"] == 1 and not row["eligible"] for row in report["results"])
    assert any(row["precision"] == 2 / 3 and not row["eligible"] for row in report["results"])
    assert any(row["recall"] == 0.5 and row["eligible"] for row in report["results"])
    assert any(row["tone_f1"] == 1.0 for row in report["results"])


def test_tone_tie_break_counts_missed_tones(inputs, capsys):
    path, labels, runs = inputs
    words = ["Fix.", "Retry.", "Wait."]
    write_json(labels / "tones.json", {
        "id": "tones", "words": words, "flat": False, "stressed": [],
        "sentence_tones": ["annoyed", "firm", None],
    })
    for run in runs:
        cutoff = run["settings"]["polarity_threshold"]
        run["clips"][0]["sentence_tones"] = [None]
        run["clips"][1]["sentence_tones"] = ["annoyed"]
        run["clips"].append({
            "id": "tones", "words": words, "levels": [0, 0, 0],
            "sentence_tones": (
                ["annoyed", "excited", None] if cutoff == 0.50 else ["annoyed", None, "excited"]
            ),
        })
    write_json(path, runs)
    assert main(["tune", str(path), str(labels)]) == 0
    report = json.loads(capsys.readouterr().out)
    defaults = {
        "thresholds": [1.0, 1.75, 2.5], "max_marked_fraction": 0.25, "polarity_threshold": 0.40,
    }
    better = {**defaults, "polarity_threshold": 0.50}
    assert report["selected"] == better
    default_result = next(row for row in report["results"] if row["settings"] == defaults)
    better_result = next(row for row in report["results"] if row["settings"] == better)
    assert default_result["tone_f1"] == better_result["tone_f1"]
    assert default_result["tone_mismatches"] == 2
    assert better_result["tone_mismatches"] == 1


def test_tune_without_qualifying_candidate(inputs, capsys):
    path, labels, runs = inputs
    for run in runs:
        for clip in run["clips"]:
            clip["levels"] = [0] * len(clip["levels"])
    write_json(path, runs)
    assert main(["tune", str(path), str(labels)]) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["selected"] is None
    assert not any(row["eligible"] for row in report["results"])


def test_tune_rejects_misaligned_tokens(inputs, capsys):
    path, labels, runs = inputs
    runs[0]["clips"][0]["words"] = ["other", "words"]
    write_json(path, runs)
    with pytest.raises(SystemExit, match="2"):
        main(["tune", str(path), str(labels)])
    assert "output words do not match the labeled tokens" in capsys.readouterr().err
