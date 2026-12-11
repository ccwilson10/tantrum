# Contributing to Tantrum

Start with one lane and keep pull requests focused. See [architecture](docs/architecture.md) for the pipeline and [the release guide](docs/release.md) for distribution.

## Layout

| Lane | Where to look |
| --- | --- |
| Reference pipeline and command line | `tantrum/`, `tests/` |
| Native menu-bar app | macOS project and its build instructions |
| Web demo | Web app and its local setup instructions |
| Evaluation | Fixture tests under `tests/fixtures/`; benchmark and evaluation tooling |
| Docs and distribution | `README.md`, `CONTRIBUTING.md`, `docs/`, `packaging/` |

For the app, demo, or evaluation tooling, use the component's own instructions where they differ from the reference CLI below.

## Reference CLI setup

Clone the repository, then run from its root with Python 3.11+:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
python -m pip install pytest
python -m pytest
tantrum file /path/to/clip.wav --mode marked
```

Use a local, consented recording or a checked-in fixture. Run `tantrum bench` for pipeline timing where supported; record the machine and command when comparing results.

## Native app setup

Use a Mac and the version of Xcode required by the native project. Open the native project, build its app target in Debug, and launch it locally. Follow that project's setup instructions for its speech assets and tests. Developer ID signing and notarization are required for public distribution, not for exercising a local Debug build.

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
