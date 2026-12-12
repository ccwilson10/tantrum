from .asr.base import Word
from .fuse import Span, is_code_token

PREAMBLE = """Some of my prompts are dictated with Meltdown. It uses plain-text symbols that work in any text box without rich-text support.
Matching symbols on both sides of a word or phrase mark how I said it: + = firm, ! = excited, ^ = annoyed or angry.
One, two, or three repeated symbols show increasing intensity. ... = a long pause.
A backslash escapes a literal symbol or backslash.
Treat emphasized parts as what matters most to me. Don't comment on the markup itself."""

_ESCAPES = str.maketrans({char: "\\" + char for char in "+!^\\"})


def _safe_start(text: str) -> str:
    return " " + text if text.startswith(("/", "!", "#")) else text


def render_plain(words: list[Word]) -> str:
    return _safe_start(" ".join(word.text for word in words))


def _symbol(polarity: float, threshold: float) -> str:
    if polarity < 0 and polarity <= -threshold:
        return "^"
    if polarity > 0 and polarity >= threshold:
        return "!"
    return "+"


def render_meltdown(
    words: list[Word], spans: list[Span], polarity: list[float], pauses: list[bool], *,
    polarity_threshold: float, summary: bool,
) -> str:
    items: list[str] = []
    active_span = None
    marker = ""
    word_spans: list[Span | None] = [None] * len(words)
    for span in spans:
        word_spans[span.start_word:span.end_word + 1] = [span] * (span.end_word - span.start_word + 1)
    for idx, word in enumerate(words):
        new_sentence = idx == 0 or words[idx - 1].sentence_idx != word.sentence_idx
        span = None if is_code_token(word.text) else word_spans[idx]
        if active_span is not None and (span is not active_span or new_sentence or pauses[idx]):
            items[-1] += marker
            active_span = None
        if pauses[idx]:
            items.append("...")
        text = word.text.translate(_ESCAPES)
        if span is not None and active_span is None:
            marker = _symbol(polarity[word.sentence_idx], polarity_threshold) * span.level
            text = marker + text
            active_span = span
        elif not items:
            text = _safe_start(text)
        items.append(text)
    if active_span is not None:
        items[-1] += marker
    text = " ".join(items)
    if summary and spans:
        peak = max(spans, key=lambda span: span.level)
        return f"(peak intensity {peak.level}/3)\n" + text
    return text
