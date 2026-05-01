"""Tests for `scriptdeck.devices.load_adapter` and `parse_device_config`."""

from __future__ import annotations

from pathlib import Path

import pytest

from scriptdeck.core.device import DeviceAdapter, DeviceLayout, KeyEventCallback
from scriptdeck.devices import MemoryDevice, load_adapter, parse_device_config

_ADAPTER_FILE = """\
from scriptdeck.core.device import DeviceAdapter, DeviceLayout

class FileAdapter(DeviceAdapter):
    @property
    def name(self): return "FileAdapter"
    @property
    def serial(self): return "abc"
    @property
    def layout(self): return DeviceLayout(rows=1, cols=1, key_image_size=(10, 10))
    @property
    def is_connected(self): return self._on
    def __init__(self): self._on = False
    def connect(self): self._on = True
    def disconnect(self): self._on = False
    def set_key_image(self, key_index, png_bytes): pass
    def set_brightness(self, percent): pass
    def on_key_event(self, callback): pass
"""


def test_load_module_class() -> None:
    a = load_adapter("scriptdeck.devices.memory:MemoryDevice")
    assert isinstance(a, MemoryDevice)


def test_load_file_path(tmp_path: Path) -> None:
    f = tmp_path / "my_adapter.py"
    f.write_text(_ADAPTER_FILE)
    a = load_adapter(f"{f}:FileAdapter")
    assert isinstance(a, DeviceAdapter)
    assert a.name == "FileAdapter"


def test_malformed_spec_raises() -> None:
    with pytest.raises(ValueError, match="module:ClassName"):
        load_adapter("no-colon-here")


def test_unknown_module_raises() -> None:
    with pytest.raises(ImportError):
        load_adapter("definitely_not_a_real_module:Cls")


def test_unknown_class_raises() -> None:
    with pytest.raises(AttributeError):
        load_adapter("scriptdeck.devices.memory:NotARealClass")


def test_non_adapter_raises() -> None:
    with pytest.raises(TypeError, match="not a DeviceAdapter"):
        load_adapter("scriptdeck.core.device:DeviceLayout")


# ---------------------------------------------------------------------------
# parse_device_config
# ---------------------------------------------------------------------------

def test_parse_device_config_empty() -> None:
    assert parse_device_config(None) == {}
    assert parse_device_config([]) == {}


def test_parse_device_config_pairs() -> None:
    out = parse_device_config(["serial=ABC123", "interface=2"])
    assert out == {"serial": "ABC123", "interface": "2"}


def test_parse_device_config_keeps_value_with_equals() -> None:
    # Only the first '=' splits; the rest is part of the value.
    out = parse_device_config(["url=https://example.com/path?x=1"])
    assert out == {"url": "https://example.com/path?x=1"}


def test_parse_device_config_rejects_missing_equals() -> None:
    with pytest.raises(ValueError, match="key=value"):
        parse_device_config(["badpair"])


def test_parse_device_config_rejects_empty_key() -> None:
    with pytest.raises(ValueError, match="empty key"):
        parse_device_config(["=oops"])


# ---------------------------------------------------------------------------
# load_adapter kwargs forwarding
# ---------------------------------------------------------------------------

_KW_ADAPTER_FILE = """\
from scriptdeck.core.device import DeviceAdapter, DeviceLayout

class KwAdapter(DeviceAdapter):
    def __init__(self, *, serial="", channel="0"):
        self._serial = serial
        self._channel = channel
        self._on = False
    @property
    def name(self): return "KwAdapter"
    @property
    def serial(self): return self._serial
    @property
    def layout(self): return DeviceLayout(rows=1, cols=1, key_image_size=(8, 8))
    @property
    def is_connected(self): return self._on
    def connect(self): self._on = True
    def disconnect(self): self._on = False
    def set_key_image(self, key_index, image): pass
    def on_key_event(self, callback): pass
"""


def test_load_adapter_passes_kwargs(tmp_path: Path) -> None:
    f = tmp_path / "kw_adapter.py"
    f.write_text(_KW_ADAPTER_FILE)
    a = load_adapter(f"{f}:KwAdapter", serial="ABC", channel="9")
    assert a.serial == "ABC"
    assert a._channel == "9"  # type: ignore[attr-defined]


def test_load_adapter_zero_arg_with_empty_config() -> None:
    # No config still works for adapters that don't accept kwargs.
    a = load_adapter("scriptdeck.devices.memory:MemoryDevice")
    assert isinstance(a, MemoryDevice)


def test_load_adapter_unsupported_kwarg_raises() -> None:
    with pytest.raises(TypeError):
        load_adapter("scriptdeck.devices.memory:MemoryDevice", bogus="x")
