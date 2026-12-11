from threading import Lock

import numpy as np

from .base import Word, sentence_words


class MoonshineTranscriber:
    def __init__(self) -> None:
        try:
            from moonshine_voice import ModelArch, Transcriber, get_model_for_language
        except ImportError as error:
            raise RuntimeError("Install Tantrum with the [moonshine] extra, or use --asr whisper.") from error

        path, arch = get_model_for_language("en", ModelArch.TINY_STREAMING, include_word_timestamps=True)
        self._model = Transcriber(path, arch, options={"word_timestamps": "true"})
        self._lock = Lock()

    def transcribe(self, audio: np.ndarray, sr: int) -> list[Word]:
        with self._lock:
            transcript = self._model.transcribe_without_streaming(audio.tolist(), sr)
        timed_words = []
        for line in transcript.lines:
            if line.text.strip() and not line.words:
                raise RuntimeError("Moonshine returned no word timestamps. Try --asr whisper.")
            for word in line.words or []:
                timed_words.append((word.word, word.start, word.end, word.confidence))
        return sentence_words(timed_words)
