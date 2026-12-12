import argparse
import json
from pathlib import Path
import re

import numpy as np

from meltdown.asr.base import Word
from meltdown.capture import decode
from meltdown.config import Config
from meltdown.pipeline import run


class ReferenceTranscriber:
    def __init__(self, timings: list[list[str | float]]) -> None:
        self.words = [Word(str(text), float(start), float(end), 1, 0) for text, start, end in timings]

    def transcribe(self, audio: np.ndarray, sr: int) -> list[Word]:
        return self.words


def main() -> None:
    parser = argparse.ArgumentParser(description="Score fixture stress detection without speaker history.")
    parser.add_argument("--asr", choices=("moonshine", "whisper"), default="moonshine")
    parser.add_argument("--fixtures", type=Path, default=Path(__file__).parent)
    parser.add_argument("--reference", action="store_true", help="Use known fixture word boundaries.")
    parser.add_argument("--detail", action="store_true", help="Print per-word features and intensity.")
    args = parser.parse_args()
    true_positive = false_positive = false_negative = flat_strong = 0
    config = Config(asr=args.asr)
    for sidecar in sorted(args.fixtures.glob("*.json")):
        fixture = json.loads(sidecar.read_text(encoding="utf-8"))
        reference = ReferenceTranscriber(fixture["words"]) if args.reference else None
        try:
            result = run(decode(sidecar.with_suffix(".wav")), config, transcriber=reference)
        except RuntimeError as error:
            false_negative += len(fixture["stressed_words"])
            print(f"{sidecar.stem}: ASR failed: {error}")
            continue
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
        print(f"{sidecar.stem}: {result.meltdown}")
        if args.detail:
            for word, features, z, score in zip(result.words, result.prosody, result.normalized, result.intensity):
                pitch = "/".join("-" if cue is None else f"{cue:+.2f}" for cue in (z.pitch_level, z.pitch_range))
                print(f"  {word.text:<14} {word.start:5.2f}–{word.end:5.2f} s"
                      f"  {(features.rms_loudness_db if features.rms_loudness_db is not None else features.loudness_db):6.1f} dB"
                      f"  z loud {z.loudness:+5.2f} pitch {pitch:>12} rate {z.rate:+5.2f}  I {score:+5.2f}")
    precision = true_positive / max(1, true_positive + false_positive)
    recall = true_positive / max(1, true_positive + false_negative)
    print(f"Precision {precision:.2f} | Recall {recall:.2f} | Flat clips with strong spans: {flat_strong}")


if __name__ == "__main__":
    main()
