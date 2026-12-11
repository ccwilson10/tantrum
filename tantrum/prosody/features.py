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
    rms_loudness_db: float | None = None


@dataclass(frozen=True)
class FeatureTrack:
    times: NDArray[np.float64]
    db: NDArray[np.float64]
    pitch: NDArray[np.float64]


_PITCH_HALF_WINDOW = 0.020
_MAX_SYLLABLES_PER_SECOND = 8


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


def _measure(
    frames: NDArray[np.float64], sr: int, half_window: int
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    db = np.empty(len(frames))
    pitch = np.empty(len(frames))
    rms_half = round(sr * 0.010)
    for start in range(0, len(frames), 256):
        block = frames[start:start+256]
        rms_energy = np.mean(block[:, half_window-rms_half:half_window+rms_half] ** 2, axis=1)
        db[start:start+len(block)] = 10 * np.log10(np.maximum(rms_energy, 1e-10))
        pitch[start:start+len(block)] = yin(block, sr)
    return db, pitch


class FeatureStream:
    def __init__(self, sr: int) -> None:
        self._sr = sr
        self._hop = round(sr * 0.010)
        self._half = round(sr * _PITCH_HALF_WINDOW)
        self._buffer = np.zeros(self._half)
        self._db: list[NDArray[np.float64]] = []
        self._pitch: list[NDArray[np.float64]] = []

    def add(self, audio: np.ndarray) -> None:
        buffer = np.concatenate((self._buffer, audio))
        width = 2 * self._half
        if len(buffer) < width:
            self._buffer = buffer
            return
        frames = np.lib.stride_tricks.sliding_window_view(buffer, width)[::self._hop]
        db, pitch = _measure(frames, self._sr, self._half)
        self._db.append(db)
        self._pitch.append(pitch)
        self._buffer = buffer[len(frames) * self._hop:].copy()

    def finish(self) -> FeatureTrack:
        self.add(np.zeros(self._half))
        db = np.concatenate(self._db)
        pitch = np.concatenate(self._pitch)
        return FeatureTrack(np.arange(len(db), dtype=np.float64) * self._hop / self._sr, db, pitch)


def extract(audio: np.ndarray, sr: int) -> FeatureTrack:
    stream = FeatureStream(sr)
    stream.add(audio)
    return stream.finish()


def align(track: FeatureTrack, words: list[Word]) -> list[WordProsody]:
    result = []
    previous_end: float | None = None
    for word in words:
        pause = 0.0 if previous_end is None else 1000 * max(0, word.start - previous_end)
        if word.end <= word.start:
            result.append(WordProsody(-100, None, None, 0, pause))
            continue
        first, last = track.times.searchsorted([word.start - 0.030, word.end + 0.030])
        db = track.db[first:last]
        core_start, core_end = track.times.searchsorted([word.start + 0.010, word.end - 0.010])
        if core_start >= core_end:
            core_start, core_end = track.times.searchsorted([word.start, word.end])
            if core_start == core_end:
                midpoint = (word.start + word.end) / 2
                left = max(0, core_start - 1)
                right = min(core_end, len(track.times) - 1)
                core_start = left if midpoint - track.times[left] <= track.times[right] - midpoint else right
                core_end = core_start + 1
        core_db = track.db[core_start:core_end]
        pitch_start, pitch_end = track.times.searchsorted(
            [word.start + _PITCH_HALF_WINDOW, word.end - _PITCH_HALF_WINDOW]
        )
        pitch = track.pitch[pitch_start:pitch_end]
        pitch = pitch[np.isfinite(pitch)]
        if not pitch.size:
            core_start, core_end = track.times.searchsorted([word.start, word.end])
            core_pitch = track.pitch[core_start:core_end]
            pitch_level = core_pitch[np.isfinite(core_pitch)]
        else:
            pitch_level = pitch
        syllables = max(1, len(re.findall(r"[aeiouy]+", word.text.lower())))
        result.append(WordProsody(
            loudness_db=float(np.mean(db)) if db.size else -100,
            peak_loudness_db=float(np.max(db)) if db.size else -100,
            rms_loudness_db=float(10 * np.log10(np.mean(10 ** (core_db / 10)))),
            f0_semitones=float(np.median(pitch_level)) if pitch_level.size else None,
            f0_range=float(np.ptp(pitch)) if pitch.size >= 5 else None,
            syllable_rate=min(syllables / (word.end - word.start), _MAX_SYLLABLES_PER_SECOND),
            pause_before_ms=pause,
        ))
        previous_end = word.end
    return result
