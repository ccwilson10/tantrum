import argparse
from collections.abc import Sequence
from dataclasses import replace
from importlib.resources import as_file, files
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

from .asr import load_transcriber
from .asr.moonshine import MoonshineTranscriber
from .capture import SAMPLE_RATE, decode
from .config import Config
from .latency import measure_release
from .pipeline import run
from .prosody.normalize import read_baseline, save_baseline, utterance_baseline
from .render import PREAMBLE
from .sentiment.vader import load_vader


def install_preamble(path: Path) -> bool:
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    if PREAMBLE in existing:
        return False
    separator = ("\n" if existing.endswith("\n") else "\n\n") if existing else ""
    with path.open("a", encoding="utf-8") as file:
        file.write(separator + PREAMBLE + "\n")
    return True


def _bench(config: Config, runs: int) -> None:
    if runs < 1:
        raise ValueError("--runs must be at least 1")
    with as_file(files("tantrum").joinpath("sample.wav")) as sample:
        start = perf_counter()
        audio = decode(sample)
        decoded = (perf_counter() - start) * 1000
    start = perf_counter()
    transcriber = load_transcriber(config.asr, config.model)
    polarity = load_vader()
    setup = (perf_counter() - start) * 1000
    timings: dict[str, list[float]] = {}
    for _ in range(runs):
        sample_timings: dict[str, float] = {}
        result = run(audio, config, transcriber=transcriber, polarity=polarity, timings=sample_timings)
        if not result.words:
            raise RuntimeError("Benchmark ASR did not recognize any words.")
        for stage, value in sample_timings.items():
            timings.setdefault(stage, []).append(value)
    print(f"{config.asr} • {audio.size / SAMPLE_RATE:.2f} s audio • median of {runs} batch runs")
    print(f"{'decode':>10} {decoded:8.2f} ms (once)")
    print(f"{'model load':>10} {setup:8.2f} ms (once; may include first model download)")
    for stage, values in timings.items():
        if stage != "setup":
            print(f"{stage:>10} {median(values):8.2f} ms")
    if not isinstance(transcriber, MoonshineTranscriber):
        print("\nRelease-to-text unavailable: Whisper is a batch backend.")
        return
    release_timings: dict[str, list[float]] = {}
    for _ in range(runs):
        with transcriber.stream(SAMPLE_RATE) as stream:
            sample_timings = measure_release(audio, stream, config, polarity)
        for stage, value in sample_timings.items():
            release_timings.setdefault(stage, []).append(value)
    print(f"\nSimulated 20 ms stream • median of {runs} runs • paste not measured")
    for stage, values in release_timings.items():
        print(f"{stage:>16} {median(values):8.2f} ms")
    print("10 ms target includes actual hotkey and paste; this is processing only.")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tantrum")
    commands = parser.add_subparsers(dest="command", required=True)
    file = commands.add_parser("file", help="Transcribe and mark an audio file")
    file.add_argument("path", type=Path)
    file.add_argument("--mode", choices=("marked", "plain", "debug"))
    file.add_argument("--stdout", action="store_true", help="Print instead of pasting (file always prints)")
    file.add_argument("--no-baseline", action="store_true", help="Do not read or update speaker history")
    init = commands.add_parser("init", help="Add the markup preamble to this project")
    init.add_argument("target", nargs="?", choices=("AGENTS.md", "CLAUDE.md", ".cursorrules"), default="AGENTS.md")
    init.add_argument("--stdout", action="store_true", help="Print without editing a file")
    bench = commands.add_parser("bench", help="Time each stage on a bundled audio clip")
    bench.add_argument("--runs", type=int, default=3)
    commands.add_parser("listen", help="Live dictation (not available in the file reference build)")
    for command in (file, bench):
        command.add_argument("--asr", choices=("moonshine", "whisper"))
        command.add_argument("--tags", action=argparse.BooleanOptionalAction, help="Enable VADER tone tags")
    try:
        args = parser.parse_args(argv)
        if args.command == "init":
            if args.stdout:
                print(PREAMBLE)
            else:
                changed = install_preamble(Path(args.target))
                print(f"{'Updated' if changed else 'Already set up:'} {args.target}")
            return 0
        if args.command == "listen":
            raise ValueError("Live dictation is not available yet. Use tantrum file or the browser demo.")
        config = Config.load()
        if args.asr:
            config = replace(config, asr=args.asr)
        if args.tags is not None:
            config = replace(config, tags=args.tags)
        if args.command == "bench":
            _bench(config, args.runs)
        elif args.command == "file":
            if args.mode:
                config = replace(config, mode=args.mode)
            audio = decode(args.path)
            baseline = [] if args.no_baseline else read_baseline()
            result = run(audio, config, baseline=baseline)
            if result.prosody and not args.no_baseline:
                save_baseline(baseline, utterance_baseline(result.prosody))
            if result.text:
                print(result.text)
        return 0
    except (OSError, RuntimeError, ValueError, TypeError) as error:
        print(f"tantrum: {error}", file=sys.stderr)
        return 1
