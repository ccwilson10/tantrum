from collections.abc import Sequence
from dataclasses import dataclass
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
from numpy.typing import NDArray

from .features import WordProsody

BASELINE_PATH = Path.home() / ".meltdown/baseline.json"
_BASELINE_VERSION = 2
_FLOORS = np.array([3.0, 1.0, 1.5, 2.0])
Baseline = list[list[float | None]]


@dataclass(frozen=True)
class Normalized:
    loudness: float
    pitch_level: float | None
    pitch_range: float | None
    rate: float


def _matrix(features: Sequence[WordProsody]) -> NDArray[np.float64]:
    return np.asarray([
        [word.rms_loudness_db if word.rms_loudness_db is not None else word.loudness_db,
         word.f0_semitones, word.f0_range, word.syllable_rate]
        for word in features
    ], dtype=np.float64).reshape(-1, 4)


def _stats(matrix: NDArray[np.float64]) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    medians = np.full(4, np.nan)
    scales = _FLOORS.copy()
    for idx, column in enumerate(matrix.T):
        valid = column[np.isfinite(column)]
        if valid.size:
            medians[idx] = np.median(valid)
            scales[idx] = max(scales[idx], np.median(np.abs(valid - medians[idx])))
    return medians, scales


def normalize(features: list[WordProsody], baseline: Baseline) -> list[Normalized]:
    matrix = _matrix(features)
    medians, scales = _stats(matrix)
    scores = (matrix - medians) / scales
    if len(baseline) >= 20:
        speaker_medians, speaker_scales = _stats(np.asarray(baseline, dtype=np.float64))
        speaker = (matrix - speaker_medians) / speaker_scales
        scores = np.where(np.isfinite(speaker), 0.5 * (scores + speaker), scores)
    return [
        Normalized(float(db), float(f0) if np.isfinite(f0) else None,
                   float(move) if np.isfinite(move) else None, float(rate))
        for db, f0, move, rate in scores
    ]


def utterance_baseline(features: list[WordProsody]) -> list[float | None]:
    medians, _ = _stats(_matrix(features))
    return [float(value) if np.isfinite(value) else None for value in medians]


def read_baseline(path: Path = BASELINE_PATH) -> Baseline:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    if isinstance(data, list):
        return []
    if not isinstance(data, dict) or data.get("version") != _BASELINE_VERSION:
        raise ValueError(f"Invalid speaker baseline: {path}")
    data = data.get("samples")
    if not isinstance(data, list) or any(
        not isinstance(row, list) or len(row) != 4
        or any(value is not None and (type(value) not in (int, float) or not np.isfinite(value))
               for value in row)
        for row in data
    ):
        raise ValueError(f"Invalid speaker baseline: {path}")
    return data[-200:]


def save_baseline(
    baseline: Baseline, sample: list[float | None], path: Path = BASELINE_PATH
) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    draft: Path | None = None
    try:
        with NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", delete=False) as file:
            draft = Path(file.name)
            json.dump({"version": _BASELINE_VERSION, "samples": (baseline + [sample])[-200:]},
                      file, allow_nan=False)
        draft.replace(path)
    finally:
        if draft is not None:
            draft.unlink(missing_ok=True)
