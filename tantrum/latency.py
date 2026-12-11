from time import perf_counter

import numpy as np

from .asr.base import WordStream
from .capture import SAMPLE_RATE
from .config import Config
from .pipeline import finalize
from .prosody.features import FeatureStream, align
from .sentiment.base import Polarity


def measure_release(
    audio: np.ndarray, stream: WordStream, config: Config, polarity: Polarity
) -> dict[str, float]:
    if not len(audio):
        raise ValueError("Streaming benchmark needs audio.")
    track = FeatureStream(SAMPLE_RATE)
    frame_size = SAMPLE_RATE // 50
    tail = ((len(audio) - 1) // frame_size) * frame_size
    asr_ready = track_ready = 0.0
    for offset in range(0, tail, frame_size):
        frame = audio[offset:offset + frame_size]
        arrival = (offset + frame_size) / SAMPLE_RATE
        start = perf_counter()
        stream.add(frame)
        asr_ready = max(asr_ready, arrival) + perf_counter() - start
        start = perf_counter()
        track.add(frame)
        track_ready = max(track_ready, arrival) + perf_counter() - start

    release = len(audio) / SAMPLE_RATE
    asr_backlog = max(0.0, asr_ready - release) * 1000
    track_backlog = max(0.0, track_ready - release) * 1000
    start = perf_counter()
    stream.add(audio[tail:])
    words = stream.finish()
    asr_ms = (perf_counter() - start) * 1000
    if not any(word.end > word.start for word in words) or any(word.end < word.start for word in words):
        raise RuntimeError("Streaming benchmark ASR did not return usable word timestamps.")
    start = perf_counter()
    track.add(audio[tail:])
    ready = track.finish()
    prosody_ms = (perf_counter() - start) * 1000
    start = perf_counter()
    features = align(ready, words)
    result = finalize(words, features, config, polarity)
    finalize_ms = (perf_counter() - start) * 1000
    if not result.text:
        raise RuntimeError("Streaming benchmark did not render any text.")
    return {
        "ASR backlog": asr_backlog,
        "ASR flush": asr_ms,
        "prosody backlog": track_backlog,
        "prosody tail": prosody_ms,
        "align + finalize": finalize_ms,
        "release-to-text": max(asr_backlog + asr_ms, track_backlog + prosody_ms) + finalize_ms,
    }
