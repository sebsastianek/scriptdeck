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
