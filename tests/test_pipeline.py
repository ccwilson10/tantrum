from dataclasses import astuple, replace
import json
from pathlib import Path
import wave

import numpy as np
import pytest

from meltdown.asr.base import Word
from meltdown.cli import install_preamble, main
from meltdown.config import Config
from meltdown.fuse import Span, find_spans
from meltdown.latency import measure_release
from meltdown.pipeline import run
from meltdown.prosody.features import FeatureStream, WordProsody, align, extract
from meltdown.prosody.normalize import normalize, read_baseline, save_baseline
from meltdown.render import PREAMBLE, render_meltdown, render_plain
from meltdown.sentiment.vader import Vader

SR = 16000


class FixedTranscriber:
    def __init__(self, words: list[Word]) -> None:
        self.words = words

    def transcribe(self, audio: np.ndarray, sr: int) -> list[Word]:
        assert sr == SR
        return self.words


def tones(*, frequency: float = 220, gain: float = 1) -> tuple[np.ndarray, FixedTranscriber]:
    times = np.arange(SR * 2) / SR
    stressed = (times >= 0.5) & (times < 0.75)
    phase = np.cumsum(np.where(stressed, frequency, 220)) * (2 * np.pi / SR)
    audio = (0.1 * np.where(stressed, gain, 1) * np.sin(phase)).astype(np.float32)
    words = [
        Word(text, idx * 0.25, (idx + 1) * 0.25, 1, 0)
        for idx, text in enumerate("one two three four five six ten twelve".split())
    ]
    return audio, FixedTranscriber(words)


def test_twelve_db_tone_produces_exactly_one_span() -> None:
    audio, transcriber = tones(gain=10 ** (12 / 20))
    result = run(audio, Config(), transcriber=transcriber)
    assert [(span.start_word, span.end_word) for span in result.spans] == [(2, 2)]
    assert result.prosody[2].peak_loudness_db - result.prosody[0].peak_loudness_db == pytest.approx(12)


def test_pitch_shift_only_raises_the_shifted_words() -> None:
    audio, transcriber = tones(frequency=330)
    result = run(audio, Config(), transcriber=transcriber)
    pitch = [word.pitch_level for word in result.normalized]
    assert pitch[2] == pytest.approx(7.02, abs=0.1)
    assert pitch[:2] + pitch[3:] == pytest.approx([0] * 7, abs=0.1)


def test_pitch_movement_does_not_cross_word_boundaries() -> None:
    audio, transcriber = tones(frequency=330)
    features = align(extract(audio, SR), transcriber.words)
    assert [feature.f0_range for feature in features[1:4]] == pytest.approx([0, 0, 0], abs=0.1)


def test_quiet_short_word_does_not_inherit_loud_neighbors() -> None:
    times = np.arange(SR // 2) / SR
    start, end = 0.2005, 0.2195
    quiet = (times >= start) & (times < end)
    audio = (np.where(quiet, 0.02, 0.5) * np.sin(2 * np.pi * 220 * times)).astype(np.float32)
    words = [
        Word("loud", 0, start, 1, 0),
        Word("a", start, end, 1, 0),
        Word("neighbor", end, 0.5, 1, 0),
    ]
    left, short, right = [word.rms_loudness_db for word in align(extract(audio, SR), words)]
    assert short < min(left, right) - 10


@pytest.mark.parametrize(("start", "end", "center"), [(0.101, 0.106, 0.10), (0.104, 0.109, 0.11)])
def test_voiced_word_between_frame_centers_uses_nearest_frame(start: float, end: float, center: float) -> None:
    times = np.arange(SR // 4) / SR
    audio = (np.where(times < 0.105, 0.1, 0.5) * np.sin(2 * np.pi * 220 * times)).astype(np.float32)
    track = extract(audio, SR)
    features, = align(track, [Word("a", start, end, 1, 0)])
    assert features.rms_loudness_db == pytest.approx(track.db[track.times.searchsorted(center)])


@pytest.mark.parametrize("target", ["yellow", "important", "printer"])
def test_boosted_speech_marks_the_stressed_word_with_reference_timings(target: str) -> None:
    directory = Path(__file__).parent / "fixtures/boosted"

    def analyze(variant: str):
        path = directory / f"{target}-{variant}"
        labels = json.loads(path.with_suffix(".json").read_text())
        words = [Word(text, start, end, 1, 0) for text, start, end in labels["words"]]
        with wave.open(str(path.with_suffix(".wav")), "rb") as source:
            assert source.getframerate() == SR
            audio = np.frombuffer(source.readframes(source.getnframes()), dtype="<i2").astype(np.float32) / 32768
        return run(audio, Config(), transcriber=FixedTranscriber(words)), labels

    flat, _ = analyze("flat")
    stressed, labels = analyze("stressed")
    idx = [word.text for word in stressed.words].index(target)
    assert stressed.intensity.index(max(stressed.intensity)) == idx
    assert [span for span in stressed.spans if span.start_word <= idx <= span.end_word] == [Span(idx, idx, 3)]
    assert not any(span.level >= 2 for span in flat.spans)
    assert stressed.prosody[idx].rms_loudness_db - flat.prosody[idx].rms_loudness_db == pytest.approx(
        labels["boost_db"], abs=1.5
    )
    assert stressed.prosody[idx].f0_semitones - flat.prosody[idx].f0_semitones == pytest.approx(
        labels["boost_semitones"], abs=1.5
    )


def test_feature_stream_matches_batch_and_flushes_the_tail() -> None:
    audio, transcriber = tones(gain=10 ** (12 / 20), frequency=330)
    audio = audio[:-17]
    stream = FeatureStream(SR)
    for offset in range(0, len(audio), SR // 50):
        stream.add(audio[offset:offset + SR // 50])
    batch, streamed = extract(audio, SR), stream.finish()
    np.testing.assert_array_equal(batch.times, streamed.times)
    np.testing.assert_allclose(batch.db, streamed.db)
    np.testing.assert_allclose(batch.pitch, streamed.pitch, equal_nan=True)
    for expected, actual in zip(align(batch, transcriber.words), align(streamed, transcriber.words), strict=True):
        assert astuple(actual) == pytest.approx(astuple(expected), abs=1e-12)


def test_release_benchmark_feeds_the_final_frame_before_flush() -> None:
    audio, transcriber = tones()
    frames: list[int] = []

    class Stream:
        def add(self, frame: np.ndarray) -> None:
            frames.append(len(frame))

        def finish(self) -> list[Word]:
            assert sum(frames) == len(audio)
            assert set(frames) == {320}
            return transcriber.words

    timings = measure_release(audio, Stream(), Config(), Vader())
    assert timings.keys() == {"ASR backlog", "ASR flush", "prosody backlog", "prosody tail",
                              "align + finalize", "release-to-text"}
    assert timings["release-to-text"] >= timings["ASR flush"]


def words_for(text: str) -> list[Word]:
    return [Word(token, idx, idx + 0.2, 1, 0) for idx, token in enumerate(text.split())]


def test_meltdown_preserves_code_and_escapes_symbols() -> None:
    words = words_for(r"/help auth_service.py getUser() use Foo::bar or camelCase +*now*+^\!")
    spans = [Span(0, 7, 3)]
    assert render_meltdown(words, spans, [0], [False] * len(words), polarity_threshold=0.4, summary=False) == (
        r" /help auth_service.py getUser() +++use+++ Foo::bar +++or+++ camelCase +++\+*now*\+\^\\\!+++"
    )
    assert render_plain(words).endswith(r"camelCase +*now*+^\!")
    assert render_plain(words_for("!command now")) == " !command now"
    assert render_meltdown(
        words_for("#command now"), [], [0], [False, False], polarity_threshold=0.4, summary=False
    ) == " #command now"


@pytest.mark.parametrize(("score", "marker"), [(-0.4, "^"), (0.39, "+"), (0.4, "!")])
def test_meltdown_wraps_words_and_phrases_at_each_level(score: float, marker: str) -> None:
    words = words_for("keep this Casey here")
    assert render_meltdown(
        words, [Span(0, 0, 1), Span(1, 1, 2), Span(2, 3, 3)], [score], [False] * len(words),
        polarity_threshold=0.4, summary=False,
    ) == f"{marker}keep{marker} {marker * 2}this{marker * 2} {marker * 3}Casey here{marker * 3}"


def test_meltdown_full_example() -> None:
    words = words_for("okay why is the login test still failing I asked you to fix that an hour ago just revert the whole thing")
    words = [replace(word, sentence_idx=int(idx >= 17)) for idx, word in enumerate(words)]
    assert render_meltdown(
        words, [Span(6, 7, 3), Span(14, 16, 2), Span(20, 20, 1)], [-0.5, 0],
        [idx in (1, 17) for idx in range(len(words))], polarity_threshold=0.4, summary=False,
    ) == "okay ... why is the login test ^^^still failing^^^ I asked you to fix that ^^an hour ago^^ ... just revert the +whole+ thing"


def test_budget_prefers_strong_words_and_bridges_only_with_room() -> None:
    words = words_for("a b c d e f g h")
    scores = [0, 3, 0, 2, 1.1, 0, 0, 0]
    assert find_spans(words, scores, [False] * 8, Config()) == [Span(1, 1, 3), Span(3, 3, 2)]
    assert find_spans(words, scores, [False] * 8, replace(Config(), max_marked_fraction=0.5)) == [
        Span(1, 4, 3)
    ]
    assert find_spans(words, [2] * 8, [False] * 8, Config()) == []
    assert find_spans(words[:3], [3, 0, 0], [False] * 3, Config()) == []


@pytest.mark.parametrize(("sentence", "sign"), [
    ("I love how wonderful this is!", 1),
    ("This is awful and I hate it.", -1),
    ("The file is in the folder.", 0),
])
def test_vader_sign(sentence: str, sign: int) -> None:
    assert np.sign(Vader().score([sentence])[0]) == sign


def test_meltdown_uses_sentence_polarity_by_default(tmp_path: Path) -> None:
    audio, transcriber = tones(gain=10 ** (12 / 20))
    transcriber.words[2] = replace(transcriber.words[2], text="hate")
    default = run(audio, Config(), transcriber=transcriber)
    assert default.sentence_polarity[0] < -0.4
    assert default.text == default.meltdown
    assert default.text.split()[2] == "^^hate^^"
    path = tmp_path / "config.toml"
    path.write_text('mode = "meltdown"\npolarity_threshold = 1.0\n', encoding="utf-8")
    neutral = run(audio, Config.load(path), transcriber=transcriber)
    assert neutral.text.split()[2] == "++hate++"


def test_speaker_baseline_blends_at_twenty_and_keeps_last_two_hundred(tmp_path: Path) -> None:
    word = WordProsody(-18, None, None, 4, 0)
    quiet = [-30, None, None, 4]
    assert normalize([word], [quiet] * 19)[0].loudness == 0
    assert normalize([word], [quiet] * 20)[0].loudness == 2
    path = tmp_path / "baseline.json"
    assert read_baseline(path) == []
    save_baseline([quiet] * 200, [-18, None, None, 4], path)
    assert read_baseline(path) == [quiet] * 199 + [[-18, None, None, 4]]
    path.write_text(json.dumps([quiet] * 20), encoding="utf-8")
    assert read_baseline(path) == []


def test_debug_includes_alignment_and_pause_and_short_audio_is_discarded() -> None:
    words = [Word("hello", 0, 0.4, 1, 0), Word("again", 1.2, 1.5, 1, 0)]
    config = Config(mode="debug")
    result = run(np.zeros(2 * SR), config, transcriber=FixedTranscriber(words))
    debug = json.loads(result.text)
    assert debug["words"][1]["start"] == 1.2
    assert debug["prosody"][1]["pause_before_ms"] == pytest.approx(800)
    assert debug["meltdown"] == "hello ... again"
    assert json.loads(run(np.zeros(SR // 4), config).text)["words"] == []


def test_init_preserves_content_and_is_idempotent(tmp_path: Path) -> None:
    path = tmp_path / "AGENTS.md"
    path.write_text("# Existing\n", encoding="utf-8")
    assert install_preamble(path)
    assert not install_preamble(path)
    assert path.read_text(encoding="utf-8") == f"# Existing\n\n{PREAMBLE}\n"


def test_init_stdout_explains_meltdown(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["init", "--stdout"]) == 0
    preamble = capsys.readouterr().out
    for phrase in ("Meltdown", "plain-text", "any text box", "on both sides", "+ = firm", "! = excited",
                   "^ = annoyed", "increasing intensity", "... = a long pause"):
        assert phrase in preamble
