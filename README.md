# scriptdeck

A macOS desktop app that maps each key on a programmable input surface to a script or a profile switch.

![ScriptDeck main window](docs/screenshot.png)

- **Bring-your-own device adapter.** `scriptdeck` ships **no** hardware drivers — only the abstract `DeviceAdapter` plus an on-screen virtual device for development. To drive real hardware you write a small adapter class and load it at startup via `--device <module>:<ClassName>` or `--device /path/to/file.py:<ClassName>`. Third-party device libraries are *your* dependency — `scriptdeck` itself stays minimal. See [docs/writing-adapters.md](docs/writing-adapters.md) for the full guide.
- **Two action types.** Each key either runs a script from `~/Library/Application Support/scriptdeck/scripts/` (the shebang line decides the interpreter) or switches to another profile. Add new types by subclassing `Action` and registering with `@register_action`.
- **JSON profiles.** Persistent profiles (pages of keys + per-key image/label/action) loaded/saved by `ProfileStore`.

## Architecture

```
scriptdeck/
  core/         interfaces, types, registry, profile store  ← stable contract
  devices/      MemoryDevice (mock) + load_adapter() for user adapters
  actions/      run_script + switch_profile + script directory helpers
  gui/          PyQt6 desktop UI
  devtools/     on-screen virtual device for hardware-free dev
```

Everything outside `core/` programs against the ABCs in `core/`. The GUI never imports a concrete device class — it receives a `DeviceAdapter` instance from the CLI.

## Development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'
pytest
python -m scriptdeck --virtual                          # on-screen virtual device
python -m scriptdeck --device my_pkg:MyAdapter          # importable adapter
python -m scriptdeck --device /path/to/file.py:Adapter  # single-file adapter
```

### Writing an adapter

`scriptdeck` ships nothing device-specific. Your adapter is a class that
subclasses `scriptdeck.core.DeviceAdapter`, has a no-arg constructor, and
implements 8 methods. The contract, threading rules, a copy-paste skeleton,
and how to load the adapter at runtime are all in
[docs/writing-adapters.md](docs/writing-adapters.md).

## Packaging

This project uses a `Makefile` for day-to-day development and `py2app` to produce a standalone macOS `.app` bundle.

### Quick start

```bash
make install        # pip install -e '.[dev]'
make run            # python -m scriptdeck
make run-virtual    # python -m scriptdeck --virtual
make test           # pytest
make lint           # ruff check scriptdeck tests
make typecheck      # mypy scriptdeck
```

### Building the macOS app

```bash
make dist           # full standalone .app under dist/ScriptDeck.app
make app            # alias build (fast iteration, not standalone)
```

The first time you run the built app, macOS may prompt for:

- **Automation** — required if any script you run uses AppleScript / `osascript` to control other apps.

Grant these permissions in **System Settings → Privacy & Security** when prompted.

### Cleaning build artefacts

```bash
make clean          # remove build/, dist/, *.egg-info, .pytest_cache, __pycache__
```
