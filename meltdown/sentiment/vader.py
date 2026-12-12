from functools import lru_cache

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer


class Vader:
    def __init__(self) -> None:
        self._analyzer = SentimentIntensityAnalyzer()

    def score(self, sentences: list[str]) -> list[float]:
        return [float(self._analyzer.polarity_scores(text)["compound"]) for text in sentences]


@lru_cache(maxsize=1)
def load_vader() -> Vader:
    return Vader()
