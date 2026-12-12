from collections.abc import Iterable
from dataclasses import dataclass
import re
from typing import Protocol

import numpy as np


@dataclass(frozen=True)
class Word:
    text: str
    start: float
    end: float
    prob: float
    sentence_idx: int


class Transcriber(Protocol):
    def transcribe(self, audio: np.ndarray, sr: int) -> list[Word]: ...


class WordStream(Protocol):
    def add(self, frame: np.ndarray) -> None: ...

    def finish(self) -> list[Word]: ...


def sentence_words(timed_words: Iterable[tuple[str, float, float, float]]) -> list[Word]:
    words = []
    sentence = 0
    for text, start, end, prob in timed_words:
        text = text.strip()
        if text:
            words.append(Word(text, start, end, prob, sentence))
            if re.search(r"""[.!?]["')\]]*$""", text):
                sentence += 1
    return words
