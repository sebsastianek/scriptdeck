# Architecture

This document describes the core contract and extension points of `streamdeck-app`.

## Core Contract

Everything outside `streamdeck_app/core/` programs against the ABCs and types defined in `streamdeck_app.core`. The GUI never imports a concrete device or action class — it discovers them through registries.

### Key classes and their locations

| Class | File | Role |
|---|---|---|
| `DeviceAdapter` | `core/device.py` | Abstract base for any HID surface that can light up keys and report key presses. |
| `DeviceLayout` | `core/device.py` | Physical key arrangement (`rows`, `cols`, `key_image_size`). |
| `KeyEvent` | `core/device.py` | A single press (`pressed=True`) or release (`pressed=False`) of a key. |
| `Action` | `core/action.py` | Abstract base for everything a key can do when pressed. |
| `ActionExecutionError` | `core/action.py` | Runtime error raised by an `Action`. |
| `Key` | `core/models.py` | One programmable key: index, label, optional image, optional action. |
| `Page` | `core/models.py` | A screenful of keys. |
| `Profile` | `core/models.py` | A named collection of pages with one active page. |
| `ProfileStore` | `core/store.py` | JSON-backed load/save for profiles. |

The public API is re-exported from `streamdeck_app.core` for convenience.

### `DeviceAdapter`

Implementers must provide:

- `name` — human-readable device name.
- `serial` — stable per-device identifier.
- `layout` — a `DeviceLayout` instance.
- `is_connected` — boolean state.
- `connect()` / `disconnect()` — lifecycle hooks.
- `set_key_image(key_index, png_bytes)` — render an image onto a key.
- `set_brightness(percent)` — adjust device brightness (0–100).
- `on_key_event(callback)` — register a `KeyEventCallback`. Implementations may call this from a background thread; GUI consumers must marshal to the UI thread themselves.

### `Action`

Concrete actions subclass `Action` and:

1. Set `type_name: ClassVar[str]` to a unique identifier (e.g. `"shell"`, `"url"`).
2. Implement `execute()` — called when the bound key is pressed.
3. Implement `_params()` — return a JSON-serializable dict of constructor arguments.
4. Implement `from_params(params)` — reconstruct from that dict.

Register the class with the `@register_action` decorator. The registry is used by `action_from_dict()` and `list_action_types()`.

## Adding a New Device

1. Create a module under `streamdeck_app/devices/` (e.g. `my_device.py`).
2. Implement `DeviceAdapter`.
3. Provide a factory / discovery function that returns an instance (or `None` if no hardware is present).
4. The GUI layer calls discovery functions and lets the user pick the active device.

## Adding a New Action

1. Create a module under `streamdeck_app/actions/` (e.g. `my_action.py`).
2. Subclass `Action`, set `type_name`, implement `execute()`, `_params()`, and `from_params()`.
3. Decorate the class with `@register_action`.
4. On startup, import the module so the decorator runs and the action is added to the registry. The GUI can then list it via `list_action_types()` and instantiate it via `action_from_dict()`.

## How the GUI Wires Devices and Actions

The GUI layer (planned/implemented in `streamdeck_app/gui/`):

1. **Discovers devices** by calling device-discovery functions. It only sees `DeviceAdapter` instances, never concrete classes.
2. **Connects to the chosen device** and registers a key-event callback. Callbacks that mutate GUI state are queued back to the Qt main thread.
3. **Renders key images** by calling `set_key_image()` on the active device adapter.
4. **Loads profiles** via `ProfileStore.load()`. A `Profile` contains `Page`s which contain `Key`s. Each `Key` may hold an `Action`.
5. **Executes actions** by calling `key.action.execute()` when a key press is received.
6. **Saves profiles** via `ProfileStore.save()` whenever the user edits layout, labels, or actions.

Because the GUI only uses the core ABCs, new devices and actions can be added without touching the GUI code.
