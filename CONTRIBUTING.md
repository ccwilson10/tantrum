# Contributing to Tantrum

Start with one lane and keep pull requests focused. See [architecture](docs/architecture.md) for the pipeline and [the release guide](docs/release.md) for distribution.

## Layout

| Lane | Where to look |
| --- | --- |
| Reference pipeline and command line | `tantrum/`, `tests/` |
| Native menu-bar app | `macos/` when the native component is present |
| Web demo | `web/` when the demo component is present |
| Evaluation | `tests/fixtures/` for reference clips and scoring; `evals/` when the evaluation component is present |
| Docs and distribution | `README.md`, `CONTRIBUTING.md`, `docs/`, `packaging/` |

For the app, demo, or evaluation tooling, use the component's own instructions where they differ from the reference CLI below.

## Reference CLI setup

Clone the repository, install FFmpeg and make sure `ffmpeg` is on PATH, then run from the root with Python 3.11+:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[moonshine,test]'
python -m pytest
tantrum file tantrum/sample.wav --mode marked --no-baseline
```

Moonshine is the default backend and may download its model on first use. To use Whisper instead, install `'.[whisper,test]'` and pass `--asr whisper` to `file` or `bench`. Use `--tags` to opt into tone tags, and `tantrum init --stdout` to print the agent preamble without editing a project file. The `listen` command is not implemented in the file reference build.

Use a local, consented recording or a checked-in fixture. Run `tantrum bench` for batch pipeline timing and `python tests/fixtures/evaluate.py` for fixture stress precision and recall. Record the machine, backend, and command when comparing results; the batch benchmark does not measure release-to-paste latency.

## Native app setup

When the native component is present, use macOS 13 or later and Xcode command-line tools. Run `cd macos`, `swift test`, then `bash bundle.sh` and `open dist/Tantrum.app`. Follow `macos/README.md` for speech availability and permissions. Developer ID signing and notarization are required for public distribution, not for a local build.

## Pull requests

- Include the reason for the change and the exact local checks you ran. There are no GitHub Actions; don't add workflows.
- For pipeline or rendering changes, add or update a fixture or unit test. Check both marked and plain output, with particular attention to identifiers and file paths.
- For microphone, hotkey, clipboard, updater, or installer changes, include a Mac smoke test and say which OS and hardware you used. Test clipboard fallback without Accessibility as well as auto-paste with Accessibility.
- For packaging changes, run these checks from the repository root:

  ```sh
  shellcheck packaging/*.sh
  for script in packaging/*.sh; do bash -n "$script" || exit; done
  bash packaging/smoke-test.sh
  ```

  These checks don't sign, publish, or require a Mac. Use the [release smoke test](docs/release.md#verify-and-publish) for the macOS paths.

- Don't commit recordings without consent, signing credentials, generated installers, or personal config.
