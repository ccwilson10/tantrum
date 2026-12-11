from typing import Protocol


class Polarity(Protocol):
    def score(self, sentences: list[str]) -> list[float]: ...
