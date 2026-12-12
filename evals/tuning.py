from itertools import product

from .json_io import read_json


DEFAULT = ((1.0, 1.75, 2.5), 0.25, 0.4)
GRID = tuple(product(
    ((0.75, 1.50, 2.25), DEFAULT[0], (1.25, 2.0, 2.75)),
    (0.20, DEFAULT[1], 0.30),
    (0.30, DEFAULT[2], 0.50),
))
TONES = (None, "firm", "excited", "annoyed")


def settings_json(settings):
    thresholds, budget, polarity = settings
    return {
        "thresholds": list(thresholds),
        "max_marked_fraction": budget,
        "polarity_threshold": polarity,
    }


def load_labels(labels_dir):
    labels = {}
    for path in sorted(labels_dir.glob("*.json")):
        label = read_json(path)
        clip_id = label["id"]
        if not isinstance(clip_id, str) or not clip_id or clip_id in labels:
            raise ValueError(f"{path}: missing or duplicate clip id")
        words = label["words"]
        stressed = label["stressed"]
        if not isinstance(words, list) or not words or any(
            not isinstance(word, str) or not word for word in words
        ):
            raise ValueError(f"{path}: expected a nonempty array of word tokens")
        if not isinstance(stressed, list) or any(
            type(i) is not int or not 0 <= i < len(words) for i in stressed
        ) or len(set(stressed)) != len(stressed):
            raise ValueError(f"{path}: expected distinct zero-based stressed word indices")
        if type(label["flat"]) is not bool or (label["flat"] and stressed):
            raise ValueError(f"{path}: flat must be boolean; flat clips have no stressed words")
        check_tones(label["sentence_tones"], path)
        labels[clip_id] = label
    if not any(label["flat"] for label in labels.values()) or not any(
        label["stressed"] for label in labels.values()
    ):
        raise ValueError("sidecars must include a flat clip and at least one stressed word")
    return labels


def check_tones(tones, context):
    if not isinstance(tones, list) or not tones or any(tone not in TONES for tone in tones):
        raise ValueError(f"{context}: expected a list of sentence tones (null, firm, excited, annoyed)")


def score(clips, labels):
    true_positive = predicted = actual = flat_strong = 0
    tone_tp = tone_predicted = tone_actual = tone_mismatches = 0
    seen = set()
    for clip in clips:
        clip_id = clip["id"]
        if clip_id not in labels or clip_id in seen:
            raise ValueError(f"unexpected or duplicate output clip: {clip_id}")
        seen.add(clip_id)
        label = labels[clip_id]
        if clip["words"] != label["words"]:
            raise ValueError(f"{clip_id}: output words do not match the labeled tokens")
        levels = clip["levels"]
        if not isinstance(levels, list) or len(levels) != len(label["words"]) or any(
            type(level) is not int or not 0 <= level <= 3 for level in levels
        ):
            raise ValueError(f"{clip_id}: expected one emitted level (0–3) per word")

        marked = {i for i, level in enumerate(levels) if level > 0}
        stressed = set(label["stressed"])
        true_positive += len(marked & stressed)
        predicted += len(marked)
        actual += len(stressed)
        flat_strong += label["flat"] and any(level >= 2 for level in levels)

        tones = clip["sentence_tones"]
        expected_tones = label["sentence_tones"]
        check_tones(tones, clip_id)
        if len(tones) != len(expected_tones):
            raise ValueError(f"{clip_id}: output and label sentence counts differ")
        tone_mismatches += sum(expected != emitted for expected, emitted in zip(expected_tones, tones))
        actual_tones = {(i, tone) for i, tone in enumerate(expected_tones) if tone is not None}
        predicted_tones = {(i, tone) for i, tone in enumerate(tones) if tone is not None}
        tone_tp += len(actual_tones & predicted_tones)
        tone_predicted += len(predicted_tones)
        tone_actual += len(actual_tones)

    if seen != labels.keys():
        raise ValueError(f"missing output clips: {sorted(labels.keys() - seen)}")
    return {
        "precision": true_positive / predicted if predicted else 0.0,
        "recall": true_positive / actual,
        "flat_clips_with_level_2_or_3": flat_strong,
        "tone_f1": (2 * tone_tp / (tone_predicted + tone_actual)) if tone_predicted + tone_actual else 0.0,
        "tone_mismatches": tone_mismatches,
    }


def tune(runs_path, labels_dir):
    labels = load_labels(labels_dir)
    results = {}
    for run in read_json(runs_path):
        settings = run["settings"]
        candidate = (
            tuple(settings["thresholds"]), settings["max_marked_fraction"], settings["polarity_threshold"]
        )
        if candidate not in GRID or candidate in results:
            raise ValueError(f"unexpected or duplicate settings: {settings}")
        metrics = score(run["clips"], labels)
        metrics["eligible"] = (
            metrics["precision"] >= 0.80 and metrics["flat_clips_with_level_2_or_3"] == 0
        )
        results[candidate] = metrics
    if len(results) != len(GRID):
        raise ValueError(f"expected output for all {len(GRID)} grid settings; got {len(results)}")

    def rank(candidate):
        metrics = results[candidate]
        return (
            metrics["recall"], metrics["precision"], metrics["tone_f1"],
            -metrics["tone_mismatches"], candidate == DEFAULT,
        )

    best = max((candidate for candidate in GRID if results[candidate]["eligible"]), key=rank, default=None)
    return {
        "selected": settings_json(best) if best is not None else None,
        "results": [{"settings": settings_json(candidate), **results[candidate]} for candidate in GRID],
    }
