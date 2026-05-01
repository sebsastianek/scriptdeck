# Writing a Device Adapter

`scriptdeck` ships **no** hardware drivers. To use it with real hardware you
write a `DeviceAdapter` — a small Python class that translates between the
device's protocol and the `scriptdeck.core.device` ABC.

This page walks through the contract, a complete copy-paste skeleton, the
threading rules you must respect, and how to load your adapter at runtime.

> **Contract version:** the constant `scriptdeck.core.DEVICE_API_VERSION`
> reflects the current adapter contract version. It starts at **1**. Bumps are
> minor (additive) by default; breaking bumps are called out in release notes.
> Plugins may pin against it: `assert DEVICE_API_VERSION >= 1`.

---

## TL;DR

1. Write a class that subclasses `scriptdeck.core.DeviceAdapter` and implements
   every abstract member.
2. The constructor takes **no required positional arguments**. Optional
   keyword arguments are populated from `--device-config key=value` on the CLI.
3. Save it as a `.py` file (anywhere) or as a module on `PYTHONPATH`.
4. Run `python -m scriptdeck --device /path/to/file.py:MyAdapter`.

That's it. There is no plugin manifest, no registration step, no entry-points
plumbing.

---

## The contract

`DeviceAdapter` (in `scriptdeck/core/device.py`) requires the following:

| Member                                      | Required? | What it must do |
|---------------------------------------------|-----------|-----------------|
| `name: str` (property)                      | required  | Human-readable device name. |
| `serial: str` (property)                    | required  | Stable per-device id; return `""` if unavailable. |
| `layout: DeviceLayout` (property)           | required  | `rows`, `cols`, `key_image_size=(w_px, h_px)`. |
| `is_connected: bool` (property)             | required  | `True` between a successful `connect()` and `disconnect()`. |
| `connect()`                                 | required  | Open the device. Idempotent if already connected. May raise. |
| `disconnect()`                              | required  | Close the device and stop any threads. |
| `set_key_image(idx, image)`                 | required  | Render a `PIL.Image.Image` (or `None` to clear) onto key `idx`. |
| `on_key_event(callback)`                    | required  | Store the callback. **You** invoke it with `KeyEvent(idx, pressed)` whenever the device reports a press or release. |
| `set_brightness(percent)`                   | optional  | Default no-op. Override for devices with brightness control. |
| `supports_brightness: bool` (class attr)    | optional  | Default `True`. Set to `False` if your hardware has no brightness control — the GUI hides its slider. |
| `on_connection_change(callback)`            | optional  | Default no-op. Override to emit `True/False` when the device appears/disappears at runtime (e.g. USB unplug). |

`scriptdeck` always renders a fresh `PIL.Image.Image` sized to
`layout.key_image_size` in mode `"RGB"`. The adapter is responsible for any
encoding the device wire protocol needs.

### One-liner conversions

```python
# JPEG (Ajazz, many BMP-style LCD devices)
buf = io.BytesIO(); image.save(buf, "JPEG", quality=90)
wire_bytes = buf.getvalue()

# PNG
buf = io.BytesIO(); image.save(buf, "PNG")
wire_bytes = buf.getvalue()

# Raw RGB (24-bit)
wire_bytes = image.tobytes()  # already RGB

# RGB565 (5-6-5 packed)
import numpy as np
arr = np.array(image)
rgb565 = (
    ((arr[..., 0] >> 3) << 11)
    | ((arr[..., 1] >> 2) << 5)
    | (arr[..., 2] >> 3)
).astype("<u2").tobytes()
```

### Threading rules

These are the rules that matter — getting them wrong is the most common
adapter bug.

1. **`set_key_image`, `set_brightness`, `connect`, `disconnect` are called
   from the GUI thread.** Don't block them. If your transport is slow, drop
   the work onto your own thread or queue.
2. **`on_key_event` callbacks may be invoked from a background thread.**
   `scriptdeck`'s `DeviceController` knows this — it submits the action to a
   thread pool. You do **not** need to marshal back to the GUI thread.
3. **`on_connection_change` callbacks may also fire from any thread.** The
   GUI marshals to the UI thread internally.
4. **Don't call `connect()` from a worker thread on macOS** if your transport
   is HID — most HID libraries want to be opened on the same thread that polls
   them. Opening in `connect()` (which runs on the main thread at startup) is
   the right pattern.
5. Make `disconnect()` actually stop your polling thread. Leaks here turn
   into hung processes.

### What a `KeyEvent` looks like

```python
from scriptdeck.core import KeyEvent

self._callback(KeyEvent(key_index=3, pressed=True))   # press
self._callback(KeyEvent(key_index=3, pressed=False))  # release
```

`scriptdeck` only fires actions on `pressed=True`. You should still emit
release events.

---

## Copy-paste skeleton

Save this as `my_adapter.py` and adjust the four `# TODO` blocks.

```python
"""Adapter skeleton for scriptdeck. Fill in the four TODO blocks."""

from __future__ import annotations

import io
import threading

from PIL.Image import Image as PILImage

from scriptdeck.core import DEVICE_API_VERSION  # noqa: F401  (optional version check)
from scriptdeck.core.device import (
    ConnectionChangeCallback,
    DeviceAdapter,
    DeviceLayout,
    KeyEvent,
    KeyEventCallback,
)


class MyAdapter(DeviceAdapter):
    # Set to False if your device has no brightness control; the GUI then
    # hides the brightness slider in the status bar.
    supports_brightness = True

    def __init__(self, *, serial: str = "") -> None:
        # Constructor must not take required positional args. Optional kwargs
        # are populated from `--device-config serial=ABC123` on the CLI.
        self._target_serial = serial
        self._handle = None
        self._key_callback: KeyEventCallback | None = None
        self._conn_callback: ConnectionChangeCallback | None = None
        self._poll_thread: threading.Thread | None = None
        self._stop = threading.Event()

    # ---- identity ----

    @property
    def name(self) -> str:
        return "My Device"

    @property
    def serial(self) -> str:
        return self._target_serial

    @property
    def layout(self) -> DeviceLayout:
        # TODO 1: report your physical key grid + the pixel size your device
        # expects. scriptdeck will render a PIL.Image at this exact size.
        return DeviceLayout(rows=3, cols=5, key_image_size=(72, 72))

    @property
    def is_connected(self) -> bool:
        return self._handle is not None

    # ---- lifecycle ----

    def connect(self) -> None:
        if self.is_connected:
            return
        # TODO 2: open the device. e.g. hid.device(); handle.open(VID, PID)
        self._handle = object()  # placeholder

        self._stop.clear()
        self._poll_thread = threading.Thread(target=self._poll, daemon=True)
        self._poll_thread.start()

    def disconnect(self) -> None:
        self._stop.set()
        if self._poll_thread is not None:
            self._poll_thread.join(timeout=1.0)
            self._poll_thread = None
        if self._handle is not None:
            # TODO: close the device
            self._handle = None

    # ---- output ----

    def set_key_image(self, key_index: int, image: PILImage | None) -> None:
        if not self.is_connected:
            return
        if image is None:
            # TODO: send a "clear key" command to the device
            return
        # TODO 3: encode `image` to whatever wire format the device expects.
        buf = io.BytesIO()
        image.save(buf, format="JPEG", quality=90)
        wire = buf.getvalue()
        _ = wire  # send to device

    def set_brightness(self, percent: int) -> None:
        clamped = max(0, min(100, percent))
        # TODO: send brightness command. If unsupported, set
        # supports_brightness = False (above) and leave this as a no-op.
        _ = clamped

    # ---- input ----

    def on_key_event(self, callback: KeyEventCallback) -> None:
        self._key_callback = callback

    def on_connection_change(self, callback: ConnectionChangeCallback) -> None:
        self._conn_callback = callback

    # ---- internals ----

    def _poll(self) -> None:
        """Read input reports until disconnect; emit KeyEvents."""
        while not self._stop.is_set():
            # report = self._handle.read(timeout_ms=50)
            # if report:
            #     for idx, pressed in self._decode(report):
            #         cb = self._key_callback
            #         if cb is not None:
            #             cb(KeyEvent(key_index=idx, pressed=pressed))
            pass
            # On a hardware disconnect:
            #   cb = self._conn_callback
            #   if cb is not None:
            #       cb(False)
```

---

## Loading your adapter

Two equivalent forms — pick whichever fits how you organized the code:

```bash
# Single-file adapter on disk
python -m scriptdeck --device /path/to/my_adapter.py:MyAdapter

# Importable module (anywhere on PYTHONPATH)
python -m scriptdeck --device my_pkg.my_adapter:MyAdapter

# With configuration (repeatable)
python -m scriptdeck \
  --device my_pkg.my_adapter:MyAdapter \
  --device-config serial=ABC123 \
  --device-config interface=2
```

Internally this is `scriptdeck.devices.load_adapter(spec, **config)`, which
you can also call from a custom launcher script. Configuration values are
always strings; coerce them in the adapter's constructor if you need ints.

---

## Testing your adapter

The `MemoryDevice` mock in `scriptdeck/devices/memory.py` is a reference
implementation that exercises every part of the contract synchronously, with
no I/O. Read it as a worked example and crib the test patterns from
`tests/test_devices/test_memory.py` and `tests/test_gui/test_controller.py`.

A minimal sanity test for your own adapter:

```python
from PIL import Image

def test_my_adapter_round_trip() -> None:
    adapter = MyAdapter(serial="ABC123")
    adapter.connect()
    try:
        assert adapter.is_connected
        adapter.set_key_image(0, Image.new("RGB", adapter.layout.key_image_size))
        adapter.set_brightness(50)

        events = []
        adapter.on_key_event(events.append)
        # ... trigger a hardware press, or call your decode path manually ...
    finally:
        adapter.disconnect()
    assert not adapter.is_connected
```

---

## Common gotchas

- **No required positional args.** If your adapter needs configuration, take
  it as keyword-only arguments with sensible defaults. The CLI builds
  `cls(**config)` from `--device-config` pairs.
- **Layout mismatch.** If `layout.key_count` differs between runs, profiles
  saved against the old layout will silently lose data. Pick a layout once
  and keep it stable.
- **Callback not stored.** `on_key_event` is called once at startup. If you
  re-init your adapter mid-run, store the callback again.
- **Blocking the GUI thread.** `set_key_image` is called from the GUI thread
  for every key on every page switch. If your transport takes more than ~1ms
  per call, batch via a queue.
- **Setting `supports_brightness = False` without overriding `set_brightness`
  is fine.** The default `set_brightness` is a no-op; you only need to set
  the flag so the GUI hides its slider.

---

## Phase 2 — known gaps

These are intentionally **not** in the v1 contract; they need profile-format
and GUI work first. Don't design around them yet.

- **Multi-control layouts.** Encoders, dials, touchstrips, and secondary
  screens (Ajazz N1, AKP05E, etc.) don't fit `DeviceLayout(rows, cols)`. For
  v1, expose them as additional virtual keys appended after the grid (encoder
  click = key `key_count`, twist-CW = `key_count + 1`, …) **or** ignore them.
- **Hot-plug discovery.** No way today to enumerate units of a kind. If you
  want auto-pick, do it inside `connect()`.
- **Cross-language plugins.** All plugins are in-process Python. Rust/Go
  authors should ship a thin Python wrapper (e.g. via PyO3).
