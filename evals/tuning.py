from itertools import product

from .json_io import read_json


DEFAULT = ((1.0, 1.75, 2.5), 0.25, 0.4)
GRID = tuple(product(
    ((0.75, 1.50, 2.25), DEFAULT[0], (1.25, 2.0, 2.75)),
    (0.20, DEFAULT[1], 0.30),
    (0.30, DEFAULT[2], 0.50),
))
TAGS = (None, "frustrated", "excited")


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
        check_tags(label["tone_tags"], path)
        labels[clip_id] = label
    if not any(label["flat"] for label in labels.values()) or not any(
        label["stressed"] for label in labels.values()
    ):
        raise ValueError("sidecars must include a flat clip and at least one stressed word")
    return labels


def check_tags(tags, context):
    if not isinstance(tags, list) or not tags or any(tag not in TAGS for tag in tags):
        raise ValueError(f"{context}: expected a list of sentence tags (null, frustrated, excited)")


def score(clips, labels):
    true_positive = predicted = actual = flat_strong = 0
    tag_tp = tag_predicted = tag_actual = 0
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

        tags = clip["tone_tags"]
        check_tags(tags, clip_id)
        if len(tags) != len(label["tone_tags"]):
            raise ValueError(f"{clip_id}: output and label sentence counts differ")
        actual_tags = {(i, tag) for i, tag in enumerate(label["tone_tags"]) if tag is not None}
        predicted_tags = {(i, tag) for i, tag in enumerate(tags) if tag is not None}
        tag_tp += len(actual_tags & predicted_tags)
        tag_predicted += len(predicted_tags)
        tag_actual += len(actual_tags)

    if seen != labels.keys():
        raise ValueError(f"missing output clips: {sorted(labels.keys() - seen)}")
    return {
        "precision": true_positive / predicted if predicted else 0.0,
        "recall": true_positive / actual,
        "flat_clips_with_level_2_or_3": flat_strong,
        "tone_tag_f1": (2 * tag_tp / (tag_predicted + tag_actual)) if tag_predicted + tag_actual else 0.0,
        "false_tone_tags": tag_predicted - tag_tp,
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
            metrics["recall"], metrics["precision"], metrics["tone_tag_f1"],
            -metrics["false_tone_tags"], candidate == DEFAULT,
        )

    best = max((candidate for candidate in GRID if results[candidate]["eligible"]), key=rank, default=None)
    return {
        "selected": settings_json(best) if best is not None else None,
        "results": [{"settings": settings_json(candidate), **results[candidate]} for candidate in GRID],
    }
