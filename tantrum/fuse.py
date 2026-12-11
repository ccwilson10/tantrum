from bisect import bisect_right
from dataclasses import dataclass
import re

from .asr.base import Word
from .config import Config
from .prosody.normalize import Normalized


@dataclass(frozen=True)
class Span:
    start_word: int
    end_word: int
    level: int


def is_code_token(text: str) -> bool:
    return any(marker in text for marker in (".", "/", "_", "::", "()")) or bool(
        re.search(r"[a-z][A-Z]", text)
    )


def intensities(features: list[Normalized], config: Config) -> list[float]:
    weights = config.weights
    result = []
    for word in features:
        pitch = max((z for z in (word.pitch_level, word.pitch_range) if z is not None), default=0)
        result.append(weights["loudness"] * word.loudness + weights["pitch"] * pitch
                      + weights["rate"] * word.rate)
    return result


def find_spans(words: list[Word], scores: list[float], pauses: list[bool], config: Config) -> list[Span]:
    eligible = [not is_code_token(word.text) for word in words]
    levels = [bisect_right(config.thresholds, score) if ok else 0
              for score, ok in zip(scores, eligible, strict=True)]
    budget = int(len(words) * config.max_marked_fraction)
    ranked = sorted((score for score, level in zip(scores, levels) if level), reverse=True)
    if len(ranked) > budget:
        cutoff = ranked[budget]
        levels = [level if score > cutoff else 0 for score, level in zip(scores, levels)]
    remaining = budget - sum(level > 0 for level in levels)
    for idx in range(1, len(levels) - 1):
        if remaining == 0:
            break
        if (not levels[idx] and levels[idx-1] and levels[idx+1] and eligible[idx]
                and words[idx-1].sentence_idx == words[idx+1].sentence_idx
                and not pauses[idx] and not pauses[idx+1]):
            levels[idx] = min(levels[idx-1], levels[idx+1])
            remaining -= 1
    spans: list[Span] = []
    for idx, level in enumerate(levels):
        if not level:
            continue
        if (spans and spans[-1].end_word == idx - 1 and not pauses[idx]
                and words[idx-1].sentence_idx == words[idx].sentence_idx):
            prev = spans[-1]
            spans[-1] = Span(prev.start_word, idx, max(prev.level, level))
        else:
            spans.append(Span(idx, idx, level))
    return spans


def tone_tags(words: list[Word], spans: list[Span], polarity: list[float], config: Config) -> dict[int, str]:
    tags = {}
    for span in spans:
        if span.level < 2:
            continue
        sentence = words[span.start_word].sentence_idx
        score = polarity[sentence]
        if score < 0 and score <= -config.polarity_threshold:
            tags[sentence] = "frustrated"
        elif score > 0 and score >= config.polarity_threshold:
            tags[sentence] = "excited"
    return tags
