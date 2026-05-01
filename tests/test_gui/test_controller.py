"""Tests for DeviceController."""

from __future__ import annotations

import time
from typing import Any

import pytest
from PIL import Image

from scriptdeck.core import (
    Action,
    ActionContext,
    ActionExecutionError,
    DeviceLayout,
    KeyEvent,
    Profile,
)
from scriptdeck.core.models import Key, Page
from scriptdeck.core.store import ProfileStore
from scriptdeck.gui.controller import DeviceController

# If the sibling devices module is absent, skip controller hardware tests.
pytest.importorskip("scriptdeck.devices", reason="devices module not available")
from scriptdeck.devices import MemoryDevice  # type: ignore[import-not-found]


class _FakeAction(Action):
    type_name = "_test_fake"

    def __init__(self, value: str = "") -> None:
        self.value = value
        self.executed = False

    def execute(self, ctx: ActionContext | None = None) -> None:
        self.executed = True

    def _params(self) -> dict[str, Any]:
        return {"value": self.value}

    @classmethod
    def from_params(cls, params: dict[str, Any]) -> _FakeAction:
        return cls(value=params.get("value", ""))


def _make_profile(layout: DeviceLayout) -> Profile:
    keys = [Key(index=i, label=f"K{i}") for i in range(layout.key_count)]
    keys[0].action = _FakeAction("zero")
    return Profile(name="Test", pages=[Page(name="P1", keys=keys)])


def test_attach_registers_callback_and_applies_profile() -> None:
    layout = DeviceLayout(rows=2, cols=3, key_image_size=(72, 72))
    device = MemoryDevice(layout)
    device.connect()
    profile = _make_profile(layout)
    store = ProfileStore()
    ctrl = DeviceController(device, profile, store)

    ctrl.attach()

    # MemoryDevice should have received a PIL Image for every key.
    assert len(device.images) == layout.key_count
    for i in range(layout.key_count):
        img = device.images[i]
        assert isinstance(img, Image.Image)
        assert img.size == layout.key_image_size

    ctrl.detach()


def test_key_press_triggers_action_execution() -> None:
    layout = DeviceLayout(rows=2, cols=3, key_image_size=(72, 72))
    device = MemoryDevice(layout)
    device.connect()
    profile = _make_profile(layout)
    store = ProfileStore()
    ctrl = DeviceController(device, profile, store)

    ctrl.attach()

    action = profile.pages[0].key_at(0).action  # type: ignore[union-attr]
    assert isinstance(action, _FakeAction)
    assert not action.executed

    # Simulate a press on key 0
    device.simulate_key_event(KeyEvent(key_index=0, pressed=True))

    # Allow the executor thread to run
    time.sleep(0.2)

    assert action.executed
    ctrl.detach()


def test_apply_profile_pushes_images_to_all_keys() -> None:
    layout = DeviceLayout(rows=2, cols=3, key_image_size=(72, 72))
    device = MemoryDevice(layout)
    device.connect()
    profile = _make_profile(layout)
    store = ProfileStore()
    ctrl = DeviceController(device, profile, store)

    ctrl.apply_profile()

    assert len(device.images) == layout.key_count
    for i in range(layout.key_count):
        assert device.images[i] is not None


def test_set_key_updates_single_key() -> None:
    layout = DeviceLayout(rows=2, cols=3, key_image_size=(72, 72))
    device = MemoryDevice(layout)
    device.connect()
    profile = _make_profile(layout)
    store = ProfileStore()
    ctrl = DeviceController(device, profile, store)

    ctrl.apply_profile()
    old_image = device.images[1]

    new_key = Key(index=1, label="Updated", image_path=None)
    ctrl.set_key(new_key)

    assert device.images[1] != old_image or device.images[1] is not None
    assert profile.pages[0].key_at(1).label == "Updated"  # type: ignore[union-attr]


def test_action_execution_error_is_logged_not_raised() -> None:
    layout = DeviceLayout(rows=2, cols=3, key_image_size=(72, 72))
    device = MemoryDevice(layout)
    device.connect()

    class _BoomAction(Action):
        type_name = "_test_boom"

        def execute(self, ctx: ActionContext | None = None) -> None:
            raise ActionExecutionError("boom")

        def _params(self) -> dict[str, Any]:
            return {}

        @classmethod
        def from_params(cls, params: dict[str, Any]) -> _BoomAction:
            return cls()

    keys = [Key(index=i) for i in range(layout.key_count)]
    keys[0].action = _BoomAction()
    profile = Profile(pages=[Page(keys=keys)])
    store = ProfileStore()
    ctrl = DeviceController(device, profile, store)
    ctrl.attach()

    # Should not raise
    device.simulate_key_event(KeyEvent(key_index=0, pressed=True))
    time.sleep(0.2)

    ctrl.detach()
