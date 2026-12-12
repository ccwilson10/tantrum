from threading import Lock

import numpy as np

from .base import Word, sentence_words


class WhisperTranscriber:
    def __init__(self, model: str) -> None:
        try:
            from faster_whisper import WhisperModel
        except ImportError as error:
            raise RuntimeError("Install Meltdown with the [whisper] extra to use --asr whisper.") from error

        self._model = WhisperModel(model, device="cpu", compute_type="int8")
        self._lock = Lock()

    def transcribe(self, audio: np.ndarray, sr: int) -> list[Word]:
        if sr != 16000:
            raise ValueError("Whisper expects 16 kHz audio")
        with self._lock:
            segments, _ = self._model.transcribe(
                audio, language="en", word_timestamps=True,
                vad_filter=True, condition_on_previous_text=False,
            )
            return sentence_words(
                (word.word, word.start, word.end, word.probability)
                for segment in segments for word in segment.words or []
            )
