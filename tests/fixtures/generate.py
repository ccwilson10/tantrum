import json
from pathlib import Path
import subprocess
import wave

import numpy as np

FIXTURE_DIR = Path(__file__).resolve().parent
ROOT = FIXTURE_DIR.parents[1]
SAMPLE_RATE = 16000
LINES = (
    ("Please run the", "login", "test again before you change any files"),
    ("I really need the", "backup", "before we try to fix the server"),
    ("Can you check the", "report", "and tell me what went wrong today"),
)
BENCH_TEXT = "Okay why is the login test still failing I asked you to fix that an hour ago just revert the whole thing"


def say(text: str) -> np.ndarray:
    output = subprocess.run([
        "ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"flite=text='{text}':voice=slt",
        "-ar", str(SAMPLE_RATE), "-ac", "1", "-f", "s16le", "pipe:1",
    ], capture_output=True, check=True).stdout
    return np.frombuffer(output, dtype="<i2").astype(np.float64)


def trim(audio: np.ndarray) -> np.ndarray:
    active = np.flatnonzero(np.abs(audio) > 100)
    margin = SAMPLE_RATE // 40
    return audio[max(0, active[0] - margin):active[-1] + margin + 1]


def save(path: Path, audio: np.ndarray) -> None:
    with wave.open(str(path), "wb") as file:
        file.setparams((1, 2, SAMPLE_RATE, 0, "NONE", "not compressed"))
        file.writeframes(np.clip(audio, -32768, 32767).astype("<i2").tobytes())


def main() -> None:
    save(ROOT / "tantrum/sample.wav", say(BENCH_TEXT))
    for lead, target, tail in LINES:
        parts = [trim(say(chunk)) for chunk in (lead, target, tail)]
        for stressed in (False, True):
            levels = (0.22, 0.88 if stressed else 0.22, 0.22)
            stem = f"{target}-{'stressed' if stressed else 'flat'}"
            quiet = np.zeros(SAMPLE_RATE // 10)
            chunks = [part * gain * 25000 / np.max(np.abs(part))
                      for part, gain in zip(parts, levels, strict=True)]
            save(FIXTURE_DIR / f"{stem}.wav", np.concatenate([quiet, *chunks, quiet]))
            (FIXTURE_DIR / f"{stem}.json").write_text(json.dumps({
                "prompt": f"{lead} {target} {tail}",
                "stressed_words": [target] if stressed else [],
            }, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
