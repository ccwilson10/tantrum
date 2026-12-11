import argparse
import json
from pathlib import Path
import re

from tantrum.capture import decode
from tantrum.config import Config
from tantrum.pipeline import run


def main() -> None:
    parser = argparse.ArgumentParser(description="Score fixture stress detection without speaker history.")
    parser.add_argument("--asr", choices=("moonshine", "whisper"), default="moonshine")
    parser.add_argument("--fixtures", type=Path, default=Path(__file__).parent)
    args = parser.parse_args()
    true_positive = false_positive = false_negative = flat_strong = 0
    config = Config(asr=args.asr)
    for sidecar in sorted(args.fixtures.glob("*.json")):
        fixture = json.loads(sidecar.read_text(encoding="utf-8"))
        result = run(decode(sidecar.with_suffix(".wav")), config)
        marked = [re.sub(r"^\W+|\W+$", "", result.words[idx].text.lower())
                  for span in result.spans for idx in range(span.start_word, span.end_word + 1)]
        missing = list(fixture["stressed_words"])
        for word in marked:
            if word in missing:
                missing.remove(word)
                true_positive += 1
            else:
                false_positive += 1
        false_negative += len(missing)
        flat_strong += int(not fixture["stressed_words"] and any(span.level >= 2 for span in result.spans))
        print(f"{sidecar.stem}: {result.marked}")
    precision = true_positive / max(1, true_positive + false_positive)
    recall = true_positive / max(1, true_positive + false_negative)
    print(f"Precision {precision:.2f} | Recall {recall:.2f} | Flat clips with strong spans: {flat_strong}")


if __name__ == "__main__":
    main()
