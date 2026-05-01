# Architecture

This document describes the core contract and extension points of `scriptdeck`.

## Core Contract

Everything outside `scriptdeck/core/` programs against the ABCs and types defined in `scriptdeck.core`. The GUI never imports a concrete device or action class — it discovers them through registries.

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

The public API is re-exported from `scriptdeck.core` for convenience.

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

1. Set `type_name: ClassVar[str]` to a unique identifier (e.g. `"run_script"`, `"switch_profile"`).
2. Implement `execute(ctx: ActionContext | None = None)` — called when the bound key is pressed. `ctx` exposes runtime affordances such as `ctx.switch_profile(name)`.
3. Implement `_params()` — return a JSON-serializable dict of constructor arguments.
4. Implement `from_params(params)` — reconstruct from that dict.

Register the class with the `@register_action` decorator. The registry is used by `action_from_dict()` and `list_action_types()`.

## Adding a Device

`scriptdeck` ships with no hardware adapter — only the abstract `DeviceAdapter` and an in-process `MemoryDevice` used for tests. To drive your own hardware, implement `DeviceAdapter` and load it at startup via the `--device` CLI flag.

1. Create a module or single `.py` file with a class that subclasses `scriptdeck.core.DeviceAdapter` and implements all of its abstract methods (see the table above). The constructor must take no required arguments.
2. Install whatever third-party libraries your adapter needs into the same environment. They are not part of `scriptdeck`'s own dependencies.
3. Run with `scriptdeck --device <module>:<ClassName>` (importable module on `PYTHONPATH`) or `scriptdeck --device /path/to/file.py:<ClassName>` (single-file adapter).

`scriptdeck.devices.load_adapter(spec)` is the underlying loader and can also be called from custom launchers.

For a step-by-step walk-through, threading rules, a copy-paste skeleton, and common gotchas, see [writing-adapters.md](writing-adapters.md).

## Adding a New Action

1. Create a module under `scriptdeck/actions/` (e.g. `my_action.py`).
2. Subclass `Action`, set `type_name`, implement `execute()`, `_params()`, and `from_params()`.
3. Decorate the class with `@register_action`.
4. On startup, import the module so the decorator runs and the action is added to the registry. The GUI can then list it via `list_action_types()` and instantiate it via `action_from_dict()`.

## How the GUI Wires Devices and Actions

The GUI layer (planned/implemented in `scriptdeck/gui/`):

1. **Discovers devices** by calling device-discovery functions. It only sees `DeviceAdapter` instances, never concrete classes.
2. **Connects to the chosen device** and registers a key-event callback. Callbacks that mutate GUI state are queued back to the Qt main thread.
3. **Renders key images** by calling `set_key_image()` on the active device adapter.
4. **Loads profiles** via `ProfileStore.load()`. A `Profile` contains `Page`s which contain `Key`s. Each `Key` may hold an `Action`.
5. **Executes actions** by calling `key.action.execute()` when a key press is received.
6. **Saves profiles** via `ProfileStore.save()` whenever the user edits layout, labels, or actions.

Because the GUI only uses the core ABCs, new devices and actions can be added without touching the GUI code.
