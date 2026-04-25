# streamdeck-app

A macOS desktop app for controlling Stream Deck-like devices.

- **Pluggable device layer.** Any HID surface that implements `DeviceAdapter` works (real Elgato Stream Deck, software/virtual stand-in for hardware-free dev, future devices).
- **Programmable per-key actions.** Each key carries an `Action` (shell command, open URL, keystroke, AppleScript, action sequence, ...). New action types register themselves into the registry.
- **JSON profiles.** Persistent profiles (pages of keys + per-key image/label/action) loaded/saved by `ProfileStore`.

## Architecture

```
streamdeck_app/
  core/         interfaces, types, registry, profile store  ← stable contract
  devices/      concrete DeviceAdapter implementations
  actions/      concrete Action implementations
  gui/          PyQt6 desktop UI
  devtools/     software Stream Deck (virtual device for dev/test)
```

Everything outside `core/` programs against the ABCs in `core/`. The GUI never imports a concrete device or action class — it discovers them through the registries.

## Development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'
pytest
python -m streamdeck_app                # run with auto-discovered device
python -m streamdeck_app --virtual      # run with the on-screen virtual device
```

## Packaging

This project uses a `Makefile` for day-to-day development and `py2app` to produce a standalone macOS `.app` bundle.

### Quick start

```bash
make install        # pip install -e '.[dev]'
make run            # python -m streamdeck_app
make run-virtual    # python -m streamdeck_app --virtual
make test           # pytest
make lint           # ruff check streamdeck_app tests
make typecheck      # mypy streamdeck_app
```

### Building the macOS app

```bash
make dist           # full standalone .app under dist/Stream Deck App.app
make app            # alias build (fast iteration, not standalone)
```

The first time you run the built app, macOS may prompt for:

- **Accessibility** — required so the app can send keystrokes to other applications.
- **Automation** — required so AppleScript actions can control other apps.

Grant these permissions in **System Settings → Privacy & Security** when prompted.

### Cleaning build artefacts

```bash
make clean          # remove build/, dist/, *.egg-info, .pytest_cache, __pycache__
```
