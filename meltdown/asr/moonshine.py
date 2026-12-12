from collections.abc import Iterator
from contextlib import contextmanager
from threading import Lock
from typing import TYPE_CHECKING

import numpy as np

from .base import Word, WordStream, sentence_words

if TYPE_CHECKING:
    from moonshine_voice import Transcript
    from moonshine_voice.transcriber import Stream


def _words(transcript: "Transcript") -> list[Word]:
    timed_words = []
    for line in transcript.lines:
        if line.text.strip() and not line.words:
            raise RuntimeError("Moonshine returned no word timestamps. Try --asr whisper.")
        for word in line.words or []:
            timed_words.append((word.word, word.start, word.end, word.confidence))
    return sentence_words(timed_words)


class _MoonshineStream:
    def __init__(self, stream: "Stream", sr: int) -> None:
        self._stream, self._sr = stream, sr

    def add(self, frame: np.ndarray) -> None:
        self._stream.add_audio(frame.tolist(), self._sr)

    def finish(self) -> list[Word]:
        final = self._stream.stop()
        if final is None:
            raise RuntimeError("Moonshine did not return a final transcript.")
        return _words(final)


class MoonshineTranscriber:
    def __init__(self) -> None:
        try:
            from moonshine_voice import ModelArch, Transcriber, get_model_for_language
        except ImportError as error:
            raise RuntimeError("Install Meltdown with the [moonshine] extra, or use --asr whisper.") from error

        path, arch = get_model_for_language("en", ModelArch.TINY_STREAMING, include_word_timestamps=True)
        self._model = Transcriber(path, arch, options={
            "word_timestamps": "true",
            "use_speculative_decoding": "false",
        })
        self._lock = Lock()

    def transcribe(self, audio: np.ndarray, sr: int) -> list[Word]:
        with self._lock:
            transcript = self._model.transcribe_without_streaming(audio.tolist(), sr)
        return _words(transcript)

    @contextmanager
    def stream(self, sr: int) -> Iterator[WordStream]:
        with self._lock, self._model.create_stream() as stream:
            stream.start()
            yield _MoonshineStream(stream, sr)
