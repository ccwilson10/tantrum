import ctypes as c
from ctypes.util import find_library
import json
from pathlib import Path
import subprocess
import sys
import wave

import numpy as np

FIXTURE_DIR = Path(__file__).resolve().parent
ROOT = FIXTURE_DIR.parents[1]
SAMPLE_RATE = 16000
LINES = (
    ("Please run the", "login", "test again before you change any files"),
    ("I really need the", "backup", "before we try to fix the server"),
    ("Can you check the", "report", "and tell me what went wrong today"),
)
BENCH_TEXT = "Okay why is the login test still failing I asked you to fix that an hour ago just revert the whole thing"
BOOSTED_LINES = (
    ("please check every single yellow folder before making any other changes today", "yellow", 6, 4),
    ("we should test the most important feature again before shipping this update", "important", 9, 5),
    ("can you look at the broken printer and tell me what happened", "printer", 12, 6),
)


def say(text: str) -> np.ndarray:
    output = subprocess.run([
        "ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"flite=text='{text}':voice=slt",
        "-ar", str(SAMPLE_RATE), "-ac", "1", "-f", "s16le", "pipe:1",
    ], capture_output=True, check=True).stdout
    return np.frombuffer(output, dtype="<i2").astype(np.float64)


def trim(audio: np.ndarray) -> np.ndarray:
    active = np.flatnonzero(np.abs(audio) > 100)
    margin = SAMPLE_RATE // 40
    return audio[max(0, active[0] - margin):active[-1] + margin + 1]


def save(path: Path, audio: np.ndarray) -> None:
    with wave.open(str(path), "wb") as file:
        file.setparams((1, 2, SAMPLE_RATE, 0, "NONE", "not compressed"))
        file.writeframes(np.clip(audio, -32768, 32767).astype("<i2").tobytes())


class Wave(c.Structure):
    _fields_ = [
        ("message_type", c.c_char_p), ("sample_rate", c.c_int),
        ("num_samples", c.c_int), ("num_channels", c.c_int), ("samples", c.POINTER(c.c_short)),
    ]


def flite_with_boundaries(prompt: str) -> tuple[np.ndarray, list[tuple[str, int, int]]]:
    flite_path = find_library("flite")
    voice_path = find_library("flite_cmu_us_slt")
    if not flite_path or not voice_path:
        raise RuntimeError("Install libflite with the SLT voice to generate the boosted fixtures.")
    lib = c.CDLL(flite_path)
    voice_lib = c.CDLL(voice_path)

    def bind(library: c.CDLL, name: str, returns, *args):
        fn = getattr(library, name)
        fn.restype, fn.argtypes = returns, args
        return fn

    pointer, string = c.c_void_p, c.c_char_p
    lib.flite_init()
    voice = bind(voice_lib, "register_cmu_us_slt", pointer, string)(None)
    utterance = bind(lib, "flite_synth_text", pointer, string, pointer)(prompt.encode(), voice)
    try:
        wave_data = bind(lib, "utt_wave", c.POINTER(Wave), pointer)(utterance).contents
        assert wave_data.sample_rate == SAMPLE_RATE and wave_data.num_channels == 1
        audio = np.ctypeslib.as_array(wave_data.samples, shape=(wave_data.num_samples,)).astype(np.float64)
        relation = bind(lib, "utt_relation", pointer, pointer, string)(utterance, b"Word")
        item = bind(lib, "relation_head", pointer, pointer)(relation)
        next_word = bind(lib, "item_next", pointer, pointer)
        name = bind(lib, "item_feat_string", string, pointer, string)
        feature = bind(lib, "ffeature_float", c.c_float, pointer, string)
        boundaries = []
        while item:
            start = feature(item, b"R:SylStructure.daughter.daughter.R:Segment.p.end")
            end = feature(item, b"R:SylStructure.daughtern.daughtern.end")
            boundaries.append((name(item, b"name").decode(), round(start * SAMPLE_RATE), round(end * SAMPLE_RATE)))
            item = next_word(item)
        assert [word for word, _, _ in boundaries] == prompt.split()
        assert all(start < end for _, start, end in boundaries)
        return audio, boundaries
    finally:
        bind(lib, "delete_utterance", None, pointer)(utterance)
        bind(voice_lib, "unregister_cmu_us_slt", None, pointer)(voice)


def pitch_shift(audio: np.ndarray, semitones: int) -> np.ndarray:
    padding = SAMPLE_RATE // 10
    padded = np.pad(audio / 32768, padding).astype("<f4")
    output = subprocess.run([
        "ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SAMPLE_RATE), "-ac", "1", "-i", "pipe:0",
        "-af", f"rubberband=pitch={2 ** (semitones / 12)}:formant=preserved",
        "-f", "f32le", "pipe:1",
    ], input=padded.tobytes(), capture_output=True, check=True).stdout
    shifted = np.frombuffer(output, dtype="<f4")[padding:padding + len(audio)]
    assert shifted.size == audio.size
    return shifted * np.sqrt(np.sum(audio ** 2) / np.sum(shifted ** 2))


def boosted() -> None:
    directory = FIXTURE_DIR / "boosted"
    directory.mkdir(exist_ok=True)
    for prompt, target, gain, pitch in BOOSTED_LINES:
        audio, timings = flite_with_boundaries(prompt)
        audio *= 7000 / np.max(np.abs(audio))
        for stressed in (False, True):
            stem = f"{target}-{'stressed' if stressed else 'flat'}"
            clip = audio.copy()
            if stressed:
                _, start, end = next(entry for entry in timings if entry[0] == target)
                boosted_word = pitch_shift(audio[start:end], pitch) * 10 ** (gain / 20)
                envelope = np.ones(end - start)
                fade = SAMPLE_RATE // 200
                envelope[:fade] = np.linspace(0, 1, fade)
                envelope[-fade:] = envelope[:fade][::-1]
                clip[start:end] += envelope * (boosted_word - clip[start:end])
            assert np.max(np.abs(clip)) < 32768
            save(directory / f"{stem}.wav", clip)
            (directory / f"{stem}.json").write_text(json.dumps({
                "prompt": prompt,
                "stressed_words": [target] if stressed else [],
                "boost_db": gain if stressed else 0,
                "boost_semitones": pitch if stressed else 0,
                "words": [[word, start / SAMPLE_RATE, end / SAMPLE_RATE] for word, start, end in timings],
            }, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    save(ROOT / "meltdown/sample.wav", say(BENCH_TEXT))
    for lead, target, tail in LINES:
        parts = [trim(say(chunk)) for chunk in (lead, target, tail)]
        for stressed in (False, True):
            levels = (0.22, 0.88 if stressed else 0.22, 0.22)
            stem = f"{target}-{'stressed' if stressed else 'flat'}"
            quiet = np.zeros(SAMPLE_RATE // 10)
            chunks = [part * gain * 25000 / np.max(np.abs(part))
                      for part, gain in zip(parts, levels, strict=True)]
            save(FIXTURE_DIR / f"{stem}.wav", np.concatenate([quiet, *chunks, quiet]))
            (FIXTURE_DIR / f"{stem}.json").write_text(json.dumps({
                "prompt": f"{lead} {target} {tail}",
                "stressed_words": [target] if stressed else [],
            }, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1:] == ["--boosted"]:
        boosted()
    else:
        main()
