import re

from .asr.base import Word
from .fuse import Span, is_code_token

PREAMBLE = """Some of my prompts are dictated with Tantrum, which marks how I said things.
*word* = emphasis, **word** = strong emphasis, ***WORD*** = said very loudly.
[frustrated]...[/] and [excited]...[/] mark the tone of a sentence. … = a long pause.
Treat emphasized parts as what matters most to me. Don't comment on the markup itself."""


def _safe_start(text: str) -> str:
    return " " + text if text.startswith(("/", "!", "#")) else text


def render_plain(words: list[Word]) -> str:
    return _safe_start(" ".join(word.text for word in words))


def render_marked(
    words: list[Word], spans: list[Span], tags: dict[int, str], pauses: list[bool], summary: bool
) -> str:
    items: list[str] = []
    active_tag = False
    active_level = 0
    levels = [0] * len(words)
    for span in spans:
        levels[span.start_word:span.end_word+1] = [span.level] * (span.end_word - span.start_word + 1)
    for idx, word in enumerate(words):
        new_sentence = idx == 0 or words[idx-1].sentence_idx != word.sentence_idx
        pause = pauses[idx]
        level = 0 if is_code_token(word.text) else levels[idx]
        text = re.sub(r"(\\*)\*", lambda match: match[1] * 2 + r"\*", word.text)
        if active_level and (level != active_level or new_sentence or pause):
            items[-1] += "*" * active_level
            active_level = 0
        if new_sentence and active_tag:
            items.append("[/]")
            active_tag = False
        if pause:
            items.append("…")
        if new_sentence and word.sentence_idx in tags:
            items.append(f"[{tags[word.sentence_idx]}]")
            active_tag = True
        if level == 3:
            text = text.upper()
        if level and not active_level:
            text = "*" * level + text
        items.append(text)
        active_level = level
    if active_level:
        items[-1] += "*" * active_level
    if active_tag:
        items.append("[/]")
    if summary and spans:
        peak = max(spans, key=lambda span: span.level)
        tag = tags.get(words[peak.start_word].sentence_idx)
        description = f"tone: {tag}, " if tag else ""
        return f"({description}peak intensity {peak.level}/3)\n" + _safe_start(" ".join(items))
    return _safe_start(" ".join(items))
