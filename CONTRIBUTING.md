# Contributing to Vectile

Thanks for helping make Vectile better. Bug reports, ideas, docs fixes and code
are all welcome.

## Ground rules

- **Local first.** Vectile never uploads user files anywhere. Changes must not
  add network calls, telemetry or accounts.
- **Easy to install.** A new runtime dependency needs a good reason; it has to
  install cleanly with `uv` on Windows, macOS and Linux.
- **One change per pull request**, with a clear description of what and why.
- Be kind. This project follows the [Code of Conduct](CODE_OF_CONDUCT.md).

## Development setup

You need [uv](https://docs.astral.sh/uv/). It installs the right Python for you.

```bash
git clone https://github.com/whyzgeek/VecTile.git
cd VecTile
uv sync --group dev          # app + test and lint tools
uv run pre-commit install    # optional: lint on every commit
uv run vectile               # http://127.0.0.1:8000
```

## Checks

CI runs these on every pull request, on Linux, macOS and Windows:

```bash
uv run pytest                      # tests
uv run pytest -m "not slow"        # skip the tests that run real traces
uv run pytest --cov                # with coverage
uv run ruff check .                # lint
python3 scripts/check_requirements.py   # requirements.txt matches pyproject.toml
node --check app/static/app.js     # JS syntax
```

## Project layout

| Path | What it does |
|------|--------------|
| `app/main.py` | FastAPI routes and the built-in presets |
| `app/engines/` | Tracing engines. Each exposes a `param_schema` that the UI renders as controls |
| `app/trace_worker.py` | Runs a trace in a child process with a timeout and memory cap |
| `app/preprocess.py` | Resizing, color analysis, pre-trace color layers, SVG parsing |
| `app/printing/` | Tile-grid geometry (`tiler.py`), PDF rendering and assembly guides |
| `app/static/` | The browser UI: plain HTML, CSS and JavaScript, no build step |
| `tests/` | pytest suite |

### Adding an engine

1. Create `app/engines/<name>_engine.py` with a class that has `name`,
   `description`, `param_schema` (built with the helpers in `engines/base.py`)
   and `vectorize(image_path, params) -> str`.
2. Register it in `app/engines/__init__.py`.
3. The UI picks up the controls automatically. Add a preset in `app/main.py`
   if useful; `tests/test_api.py` checks every preset against its schema.

## Dependencies

`pyproject.toml` is the source of truth. If you change dependencies, run
`uv lock` and update `requirements.txt` to match (CI checks both).

## Releasing (maintainers)

1. Bump `__version__` in `app/__init__.py`.
2. Move the `Unreleased` notes in `CHANGELOG.md` under the new version with
   today's date.
3. Commit, then tag and push: `git tag v0.3.0 && git push origin v0.3.0`.

The release workflow checks that the tag matches `__version__`, builds the
package, and publishes a GitHub Release with the wheel, sdist and changelog
notes. Users install from GitHub (`uv tool install git+https://github.com/whyzgeek/VecTile`).
