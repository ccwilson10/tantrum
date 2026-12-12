from pathlib import Path
import subprocess

import numpy as np
from numpy.typing import NDArray

SAMPLE_RATE = 16000
MIN_SECONDS = 0.4


def decode(source: Path | bytes, *, max_seconds: float | None = None) -> NDArray[np.float32]:
    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin"]
    content = None
    if isinstance(source, bytes):
        command += ["-protocol_whitelist", "pipe", "-format_whitelist", "matroska,webm,ogg,mov,mp4,m4a,wav",
                    "-i", "pipe:0"]
        content = source
    else:
        command += ["-i", str(source.resolve())]
    if max_seconds is not None:
        command += ["-t", str(max_seconds + 0.1)]
    command += ["-map", "0:a:0", "-ac", "1", "-ar", str(SAMPLE_RATE), "-f", "f32le", "pipe:1"]
    try:
        result = subprocess.run(command, input=content, capture_output=True, check=True, timeout=30)
    except FileNotFoundError as error:
        raise RuntimeError("ffmpeg is required to decode audio.") from error
    except subprocess.CalledProcessError as error:
        raise ValueError("Could not decode the audio file.") from error
    except subprocess.TimeoutExpired as error:
        raise ValueError("Audio decoding took too long.") from error
    audio = np.frombuffer(result.stdout, dtype="<f4")
    if max_seconds is not None and audio.size > max_seconds * SAMPLE_RATE:
        raise ValueError(f"Recording must be at most {max_seconds:g} seconds.")
    return audio
