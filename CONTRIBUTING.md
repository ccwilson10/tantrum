# Contributing to Meltdown

Keep pull requests focused. See [architecture](docs/architecture.md) for the pipeline.

## Layout

| Lane | Where to look |
| --- | --- |
| Reference pipeline and command line | `meltdown/`, `tests/` |
| Native menu-bar app | `macos/` |
| Web demo | `web/` |
| Evaluation | `tests/fixtures/` for reference clips and scoring; `evals/` for agent evaluation |
| Docs | `README.md`, `CONTRIBUTING.md`, `docs/` |

For the app, demo, or evaluation tooling, use the component's own instructions where they differ from the reference CLI below.

## Reference CLI setup

Clone the repository, install FFmpeg and make sure `ffmpeg` is on PATH, then run from the root with Python 3.11+:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[moonshine,test]'
python -m pytest
meltdown file meltdown/sample.wav --mode meltdown --no-baseline
```

Moonshine is the default backend and may download its model on first use. To use Whisper instead, install `'.[whisper,test]'` and pass `--asr whisper` to `file` or `bench`. Use `meltdown init --stdout` to print the agent preamble without editing a project file. The `listen` command is not implemented in the file reference build.

Use a local, consented recording or a checked-in fixture. Run `meltdown bench` for batch pipeline timing and `python tests/fixtures/evaluate.py` for fixture stress precision and recall. Record the machine, backend, and command when comparing results; the batch benchmark does not measure release-to-paste latency.

## Native app setup

Use macOS 13 or later and the Xcode command-line tools. Run `cd macos`, `swift test`, then `bash bundle.sh` and `open dist/Meltdown.app`. Follow [the native build guide](macos/README.md) for speech availability and permissions.

## Pull requests

- Include the reason for the change and the exact local checks you ran. There are no GitHub Actions; don't add workflows.
- For pipeline or rendering changes, add or update a fixture or unit test. Check both marked and plain output, with particular attention to identifiers and file paths.
- For microphone, hotkey, or clipboard changes, include a Mac smoke test and say which OS and hardware you used. Test clipboard fallback without Accessibility as well as auto-paste with Accessibility.
- Don't commit recordings without consent or personal config.
