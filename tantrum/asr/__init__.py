from functools import lru_cache

from tantrum.config import Backend

from .base import Transcriber


@lru_cache(maxsize=2)
def load_transcriber(backend: Backend, model: str) -> Transcriber:
    if backend == "moonshine":
        from .moonshine import MoonshineTranscriber

        return MoonshineTranscriber()
    from .faster_whisper import WhisperTranscriber

    return WhisperTranscriber(model)
