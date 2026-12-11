from dataclasses import dataclass
import re

import numpy as np
from numpy.typing import NDArray

from tantrum.asr.base import Word


@dataclass(frozen=True)
class WordProsody:
    loudness_db: float
    f0_semitones: float | None
    f0_range: float | None
    syllable_rate: float
    pause_before_ms: float
    peak_loudness_db: float = -100.0


@dataclass(frozen=True)
class FeatureTrack:
    times: NDArray[np.float64]
    db: NDArray[np.float64]
    pitch: NDArray[np.float64]


def yin(frames: NDArray[np.float64], sr: int) -> NDArray[np.float64]:
    low, high = int(np.ceil(sr / 500)), int(sr / 75)
    window = frames.shape[1] - high
    energy = np.pad(np.cumsum(frames**2, axis=1), ((0, 0), (1, 0)))
    size = 1 << (frames.shape[1] + window - 2).bit_length()
    spectrum = np.fft.rfft(frames, n=size, axis=1)
    reference = np.fft.rfft(frames[:, :window], n=size, axis=1)
    corr = np.fft.irfft(spectrum * reference.conj(), n=size, axis=1)[:, :high+1]
    diff = np.maximum(energy[:, window:window+high+1] - energy[:, :high+1]
                      + energy[:, [window]] - 2 * corr, 0)
    diff[:, 0] = 0
    cmnd = np.ones_like(diff)
    cmnd[:, 1:] = diff[:, 1:] * np.arange(1, high+1) / np.maximum(
        np.cumsum(diff[:, 1:], axis=1), 1e-12
    )
    minima = (cmnd[:, low:high] < 0.15) & (cmnd[:, low:high] <= cmnd[:, low+1:high+1])
    lag = minima.argmax(axis=1) + low
    rows = np.arange(len(frames))
    left, center, right = (cmnd[rows, lag + offset] for offset in (-1, 0, 1))
    curvature = left + right - 2 * center
    delta = np.divide(left - right, 2 * curvature, out=np.zeros_like(center), where=curvature > 0)
    hz = sr / (lag + np.clip(delta, -0.5, 0.5))
    voiced = minima.any(axis=1) & (energy[:, window] / window > 1e-6)
    return np.where(voiced, 12 * np.log2(hz / 440), np.nan)


def extract(audio: np.ndarray, sr: int) -> FeatureTrack:
    hop = round(sr * 0.010)
    half_window = round(sr * 0.020)
    padded = np.pad(audio.astype(np.float64), half_window)
    frames = np.lib.stride_tricks.sliding_window_view(padded, 2 * half_window)[::hop]
    db = np.empty(len(frames))
    pitch = np.empty(len(frames))
    rms_half = round(sr * 0.010)
    for start in range(0, len(frames), 256):
        block = frames[start:start+256]
        rms_energy = np.mean(block[:, half_window-rms_half:half_window+rms_half] ** 2, axis=1)
        db[start:start+len(block)] = 10 * np.log10(np.maximum(rms_energy, 1e-10))
        pitch[start:start+len(block)] = yin(block, sr)
    return FeatureTrack(np.arange(len(frames), dtype=np.float64) * hop / sr, db, pitch)


def align(track: FeatureTrack, words: list[Word]) -> list[WordProsody]:
    result = []
    previous_end: float | None = None
    for word in words:
        first, last = track.times.searchsorted([word.start - 0.030, word.end + 0.030])
        db = track.db[first:last]
        pitch = track.pitch[first:last]
        pitch = pitch[np.isfinite(pitch)]
        syllables = max(1, len(re.findall(r"[aeiouy]+", word.text.lower())))
        result.append(WordProsody(
            loudness_db=float(np.mean(db)) if db.size else -100,
            peak_loudness_db=float(np.max(db)) if db.size else -100,
            f0_semitones=float(np.median(pitch)) if pitch.size else None,
            f0_range=float(np.ptp(pitch)) if pitch.size else None,
            syllable_rate=syllables / max(word.end - word.start, syllables / 12),
            pause_before_ms=0.0 if previous_end is None else 1000 * max(0, word.start - previous_end),
        ))
        previous_end = word.end
    return result
