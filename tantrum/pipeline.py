from dataclasses import asdict, dataclass, field
import json
from time import perf_counter

import numpy as np

from .asr import load_transcriber
from .asr.base import Transcriber, Word
from .capture import MIN_SECONDS, SAMPLE_RATE
from .config import Config
from .fuse import Span, find_spans, intensities, tone_tags
from .prosody.features import WordProsody, align, extract
from .prosody.normalize import Baseline, Normalized, normalize
from .render import render_marked, render_plain
from .sentiment.base import Polarity
from .sentiment.vader import load_vader


@dataclass
class Result:
    words: list[Word] = field(default_factory=list)
    intensity: list[float] = field(default_factory=list)
    spans: list[Span] = field(default_factory=list)
    sentence_polarity: list[float] = field(default_factory=list)
    tags: dict[int, str] = field(default_factory=dict)
    text: str = ""
    plain: str = ""
    marked: str = ""
    prosody: list[WordProsody] = field(default_factory=list)
    normalized: list[Normalized] = field(default_factory=list)


def run(
    audio: np.ndarray, config: Config, *,
    transcriber: Transcriber | None = None, polarity: Polarity | None = None,
    baseline: Baseline | None = None, timings: dict[str, float] | None = None,
) -> Result:
    """Analyze mono float audio at 16 kHz without saving audio or speaker state."""
    if audio.ndim != 1 or not np.isfinite(audio).all():
        raise ValueError("Expected finite mono audio.")
    if audio.size < MIN_SECONDS * SAMPLE_RATE:
        return Result(text=json.dumps(asdict(Result()), ensure_ascii=False, indent=2)
                      if config.mode == "debug" else "")

    start = previous = perf_counter()

    def elapsed(stage: str) -> None:
        nonlocal previous
        if timings is not None:
            now = perf_counter()
            timings[stage] = (now - previous) * 1000
            previous = now

    transcriber = transcriber if transcriber is not None else load_transcriber(config.asr, config.model)
    polarity = polarity if polarity is not None else load_vader()
    elapsed("setup")
    words = transcriber.transcribe(audio, SAMPLE_RATE)
    elapsed("asr")
    features = align(extract(audio, SAMPLE_RATE), words) if words else []
    elapsed("prosody")
    result = finalize(words, features, config, polarity, baseline=baseline, timings=timings)
    if timings is not None:
        timings["pipeline"] = (perf_counter() - start) * 1000
    return result


def finalize(
    words: list[Word], features: list[WordProsody], config: Config, polarity: Polarity, *,
    baseline: Baseline | None = None, timings: dict[str, float] | None = None,
) -> Result:
    previous = perf_counter()

    def elapsed(stage: str) -> None:
        nonlocal previous
        if timings is not None:
            now = perf_counter()
            timings[stage] = (now - previous) * 1000
            previous = now

    normalized = normalize(features, baseline or [])
    elapsed("normalize")

    sentences: list[list[str]] = []
    for word in words:
        if word.sentence_idx == len(sentences):
            sentences.append([])
        sentences[word.sentence_idx].append(word.text)
    sentence_polarity = polarity.score([" ".join(sentence) for sentence in sentences])
    elapsed("polarity")

    scores = intensities(normalized, config)
    pauses = [feature.pause_before_ms >= config.pause_ms for feature in features]
    spans = find_spans(words, scores, pauses, config)
    tags = tone_tags(words, spans, sentence_polarity, config) if config.tags else {}
    elapsed("fuse")

    plain = render_plain(words)
    marked = render_marked(words, spans, tags, pauses, config.summary)
    result = Result(words, scores, spans, sentence_polarity, tags, "", plain, marked, features, normalized)
    if config.mode == "debug":
        result.text = json.dumps(asdict(result), ensure_ascii=False, indent=2)
    else:
        result.text = plain if config.mode == "plain" else marked
    elapsed("render")
    return result
