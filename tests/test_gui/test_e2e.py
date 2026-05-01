"""End-to-end GUI tests on top of a MemoryDevice.

These drive ``MainWindow`` with ``pytest-qt``, simulating the full user flow:
clicking keys, typing into the editor, applying changes, dropping image files,
and pressing keys to trigger actions.

The thread-pool that runs actions is the controller's, so we wait briefly for
its work to land before asserting (mirroring ``test_controller.py``).
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import pytest
from PIL import Image
from PyQt6.QtCore import QMimeData, QPoint, QPointF, Qt, QUrl
from PyQt6.QtGui import QDragEnterEvent, QDropEvent

import scriptdeck.actions  # noqa: F401  (registers built-in actions)
from scriptdeck.core import KeyEvent, Profile, ProfileStore
from scriptdeck.core.device import DeviceLayout
from scriptdeck.core.models import Key, Page
from scriptdeck.devices import MemoryDevice
from scriptdeck.gui.controller import DeviceController
from scriptdeck.gui.main_window import MainWindow

pytest.importorskip("pytestqt")


_LAYOUT = DeviceLayout(rows=2, cols=3, key_image_size=(72, 72))


def _make_image(path: Path, color: tuple[int, int, int] = (255, 0, 0)) -> Path:
    img = Image.new("RGB", (40, 40), color=color)
    img.save(path, format="PNG")
    return path


def _empty_profile(name: str = "Default") -> Profile:
    keys = [Key(index=i) for i in range(_LAYOUT.key_count)]
    return Profile(name=name, pages=[Page(name="Page 1", keys=keys)])


@pytest.fixture
def harness(qtbot: Any, tmp_path: Path) -> dict[str, Any]:
    """Wire up MemoryDevice + DeviceController + MainWindow."""
    device = MemoryDevice(layout=_LAYOUT)
    device.connect()
    store = ProfileStore(path=tmp_path / "profiles.json")
    profile = _empty_profile()
    controller = DeviceController(device=device, profile=profile, store=store)
    controller.attach()
    window = MainWindow(
        controller=controller,
        store=store,
        profiles=[profile],
        active_profile_idx=0,
    )
    qtbot.addWidget(window)
    window.show()

    yield {
        "device": device,
        "store": store,
        "controller": controller,
        "window": window,
        "tmp_path": tmp_path,
    }

    controller.detach()


def _wait_action(seconds: float = 0.25) -> None:
    """Wait for the controller's executor thread to finish a submitted action."""
    time.sleep(seconds)


# ---------------------------------------------------------------------------
# Initial render
# ---------------------------------------------------------------------------

def test_grid_has_one_button_per_key(harness: dict[str, Any]) -> None:
    win: MainWindow = harness["window"]
    assert len(win._grid_buttons) == _LAYOUT.key_count


def test_attach_pushes_an_image_to_every_key(harness: dict[str, Any]) -> None:
    device: MemoryDevice = harness["device"]
    assert len(device.images) == _LAYOUT.key_count
    for i in range(_LAYOUT.key_count):
        img = device.images[i]
        assert isinstance(img, Image.Image)
        assert img.size == _LAYOUT.key_image_size


# ---------------------------------------------------------------------------
# Click → edit → apply
# ---------------------------------------------------------------------------

def test_click_key_loads_editor(harness: dict[str, Any], qtbot: Any) -> None:
    win: MainWindow = harness["window"]
    qtbot.mouseClick(win._grid_buttons[2], Qt.MouseButton.LeftButton)
    assert win._selected_key_idx == 2  # noqa: PLR2004
    # Other buttons unchecked
    assert sum(b.isChecked() for b in win._grid_buttons) == 1
    assert win._grid_buttons[2].isChecked()


def test_apply_label_updates_profile_and_device(
    harness: dict[str, Any], qtbot: Any
) -> None:
    win: MainWindow = harness["window"]
    device: MemoryDevice = harness["device"]
    store: ProfileStore = harness["store"]

    qtbot.mouseClick(win._grid_buttons[1], Qt.MouseButton.LeftButton)
    win._edit_label.setText("Hello")
    # No action — leave action_type at default (run_script with empty script_name);
    # we'll explicitly set it to none-equivalent by clearing the form via type 0.
    # But run_script's coercion creates a RunScriptAction with empty script_name,
    # which is JSON-serializable but won't run. That's fine — the profile saves.
    img_before = device.images[1]
    qtbot.mouseClick(win._apply_btn, Qt.MouseButton.LeftButton)

    # Profile updated
    page = win._profiles[0].pages[0]
    key = page.key_at(1)
    assert key is not None
    assert key.label == "Hello"

    # Device received a fresh image
    assert isinstance(device.images[1], Image.Image)
    assert device.images[1] is not img_before

    # Persisted on disk
    loaded, _ = store.load()
    assert loaded[0].pages[0].key_at(1).label == "Hello"  # type: ignore[union-attr]


def test_apply_image_path_renders_into_key(
    harness: dict[str, Any], qtbot: Any
) -> None:
    win: MainWindow = harness["window"]
    device: MemoryDevice = harness["device"]

    img_path = _make_image(harness["tmp_path"] / "icon.png", color=(0, 200, 50))

    qtbot.mouseClick(win._grid_buttons[3], Qt.MouseButton.LeftButton)
    win._edit_label.setText("Build")
    win._edit_image.setText(str(img_path))
    qtbot.mouseClick(win._apply_btn, Qt.MouseButton.LeftButton)

    key = win._profiles[0].pages[0].key_at(3)
    assert key is not None
    assert key.image_path == img_path
    assert key.label == "Build"
    assert isinstance(device.images[3], Image.Image)
    assert device.images[3].size == _LAYOUT.key_image_size


def test_apply_with_no_selection_is_noop(
    harness: dict[str, Any], qtbot: Any
) -> None:
    win: MainWindow = harness["window"]
    win._edit_label.setText("ignored")
    qtbot.mouseClick(win._apply_btn, Qt.MouseButton.LeftButton)  # disabled, no crash
    for k in win._profiles[0].pages[0].keys:
        assert k.label == ""


# ---------------------------------------------------------------------------
# Pressing a key triggers actions
# ---------------------------------------------------------------------------

def test_pressing_a_key_runs_run_script_action(
    harness: dict[str, Any], qtbot: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Configure key 0 with a run_script action via the editor, then press it."""
    win: MainWindow = harness["window"]
    device: MemoryDevice = harness["device"]

    # Pretend the scripts dir lives under tmp_path; create a marker script.
    scripts_dir = tmp_path / "scripts"
    scripts_dir.mkdir()
    marker = tmp_path / "marker.txt"
    script = scripts_dir / "echo.sh"
    script.write_text(f"#!/bin/sh\necho ran > {marker}\n")
    script.chmod(0o755)

    monkeypatch.setattr("scriptdeck.actions.run_script.scripts_dir", lambda: scripts_dir)
    monkeypatch.setattr("scriptdeck.gui.main_window._scripts_dir", lambda: scripts_dir)
    monkeypatch.setattr(
        "scriptdeck.gui.main_window._list_scripts", lambda: ["echo.sh"]
    )

    # Click key 0 then choose run_script (already index 0 by sort)
    qtbot.mouseClick(win._grid_buttons[0], Qt.MouseButton.LeftButton)
    win._edit_action_type.setCurrentIndex(win._edit_action_type.findData("run_script"))
    # Re-resolve options → script_name now offered as a combobox with "echo.sh"
    win._rebuild_action_form(initial_values={"script_name": "echo.sh", "timeout": 5.0})

    qtbot.mouseClick(win._apply_btn, Qt.MouseButton.LeftButton)

    # Sanity: action wired into the profile
    key = win._profiles[0].pages[0].key_at(0)
    assert key is not None and key.action is not None
    assert key.action.type_name == "run_script"

    # Physical press → controller's executor runs the script
    device.simulate_key_event(KeyEvent(key_index=0, pressed=True))
    _wait_action(0.6)

    assert marker.exists()
    assert marker.read_text().strip() == "ran"


def test_pressing_a_switch_profile_key_changes_active_profile(
    harness: dict[str, Any], qtbot: Any
) -> None:
    win: MainWindow = harness["window"]
    device: MemoryDevice = harness["device"]
    store: ProfileStore = harness["store"]

    # Add a second profile
    win._profiles.append(_empty_profile(name="Other"))
    store.save(win._profiles, 0)
    win._refresh_profile_list()

    # Configure key 4 of profile 0 to switch to "Other"
    qtbot.mouseClick(win._grid_buttons[4], Qt.MouseButton.LeftButton)
    win._edit_action_type.setCurrentIndex(
        win._edit_action_type.findData("switch_profile")
    )
    win._rebuild_action_form(initial_values={"profile_name": "Other"})
    qtbot.mouseClick(win._apply_btn, Qt.MouseButton.LeftButton)

    assert win._active_profile_idx == 0
    device.simulate_key_event(KeyEvent(key_index=4, pressed=True))

    # The action runs on a worker thread, then schedules a profile switch on the
    # GUI thread via QTimer.singleShot. Pump the event loop until it lands.
    deadline = time.time() + 1.0
    while time.time() < deadline and win._active_profile_idx != 1:
        qtbot.wait(50)
    assert win._active_profile_idx == 1


# ---------------------------------------------------------------------------
# Drag-drop image upload
# ---------------------------------------------------------------------------

def test_drop_image_on_key_uploads_and_applies(
    harness: dict[str, Any], qtbot: Any
) -> None:
    win: MainWindow = harness["window"]
    device: MemoryDevice = harness["device"]
    img_path = _make_image(harness["tmp_path"] / "drop.png", color=(0, 0, 255))

    btn = win._grid_buttons[5]
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(img_path))])

    enter = QDragEnterEvent(
        QPoint(20, 20),
        Qt.DropAction.CopyAction,
        mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    btn.dragEnterEvent(enter)
    assert enter.isAccepted()

    drop = QDropEvent(
        QPointF(20, 20),
        Qt.DropAction.CopyAction,
        mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    btn.dropEvent(drop)

    # The drop selects the key, populates the image field, and auto-applies.
    assert win._selected_key_idx == 5  # noqa: PLR2004
    key = win._profiles[0].pages[0].key_at(5)
    assert key is not None and key.image_path == img_path
    assert device.images[5] is not None


def test_drop_non_image_is_ignored(
    harness: dict[str, Any], qtbot: Any
) -> None:
    win: MainWindow = harness["window"]
    text_path = harness["tmp_path"] / "notes.txt"
    text_path.write_text("nope")

    btn = win._grid_buttons[0]
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(text_path))])

    enter = QDragEnterEvent(
        QPoint(10, 10),
        Qt.DropAction.CopyAction,
        mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    btn.dragEnterEvent(enter)
    assert not enter.isAccepted()


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

def test_add_page_creates_blank_page(harness: dict[str, Any]) -> None:
    win: MainWindow = harness["window"]
    win._on_add_page()
    prof = win._profiles[0]
    assert len(prof.pages) == 2  # noqa: PLR2004
    assert prof.active_page == 1
    # New page has key_count blank keys
    assert all(k.label == "" for k in prof.pages[1].keys)


def test_switching_pages_swaps_grid_state(
    harness: dict[str, Any], qtbot: Any
) -> None:
    win: MainWindow = harness["window"]

    # Label key 0 on page 1
    qtbot.mouseClick(win._grid_buttons[0], Qt.MouseButton.LeftButton)
    win._edit_label.setText("P1K0")
    qtbot.mouseClick(win._apply_btn, Qt.MouseButton.LeftButton)

    # Add page 2 and label its key 0 differently
    win._on_add_page()
    qtbot.mouseClick(win._grid_buttons[0], Qt.MouseButton.LeftButton)
    win._edit_label.setText("P2K0")
    qtbot.mouseClick(win._apply_btn, Qt.MouseButton.LeftButton)

    prof = win._profiles[0]
    assert prof.pages[0].key_at(0).label == "P1K0"  # type: ignore[union-attr]
    assert prof.pages[1].key_at(0).label == "P2K0"  # type: ignore[union-attr]

    # Switch back to page 1 — editor should clear and grid shows P1 state
    win._page_tab_bar.setCurrentIndex(0)
    assert win._selected_key_idx is None


# ---------------------------------------------------------------------------
# Profiles
# ---------------------------------------------------------------------------

def test_switch_to_profile_updates_state(harness: dict[str, Any]) -> None:
    win: MainWindow = harness["window"]
    win._profiles.append(_empty_profile(name="Other"))
    win._refresh_profile_list()
    win._switch_to_profile(1)
    assert win._active_profile_idx == 1
    assert win._controller.profile is win._profiles[1]


# ---------------------------------------------------------------------------
# Right-click → clear key
# ---------------------------------------------------------------------------

def test_clear_key_resets_label_image_and_action(
    harness: dict[str, Any], qtbot: Any
) -> None:
    win: MainWindow = harness["window"]
    device: MemoryDevice = harness["device"]

    qtbot.mouseClick(win._grid_buttons[2], Qt.MouseButton.LeftButton)
    win._edit_label.setText("Will be cleared")
    qtbot.mouseClick(win._apply_btn, Qt.MouseButton.LeftButton)
    assert win._profiles[0].pages[0].key_at(2).label == "Will be cleared"  # type: ignore[union-attr]

    win._clear_key(2)

    cleared = win._profiles[0].pages[0].key_at(2)
    assert cleared is not None
    assert cleared.label == ""
    assert cleared.image_path is None
    assert cleared.action is None
    assert device.images[2] is not None  # blank tile still rendered


# ---------------------------------------------------------------------------
# Brightness slider
# ---------------------------------------------------------------------------

def test_brightness_slider_calls_device(harness: dict[str, Any]) -> None:
    win: MainWindow = harness["window"]
    device: MemoryDevice = harness["device"]
    win._brightness_slider.setValue(40)
    assert device._brightness == 40  # noqa: PLR2004


# ---------------------------------------------------------------------------
# Optional capabilities + connection-change events
# ---------------------------------------------------------------------------

def test_brightness_slider_hidden_when_unsupported(qtbot: Any, tmp_path: Path) -> None:
    """A device that reports supports_brightness=False gets no slider."""

    class _NoBrightnessDevice(MemoryDevice):
        supports_brightness = False

    dev = _NoBrightnessDevice(layout=_LAYOUT)
    dev.connect()
    store = ProfileStore(path=tmp_path / "p.json")
    profile = _empty_profile()
    ctrl = DeviceController(device=dev, profile=profile, store=store)
    ctrl.attach()
    win = MainWindow(controller=ctrl, store=store, profiles=[profile], active_profile_idx=0)
    qtbot.addWidget(win)

    assert win._brightness_slider is None
    ctrl.detach()


def test_device_disconnect_event_updates_status_label(
    harness: dict[str, Any], qtbot: Any
) -> None:
    win: MainWindow = harness["window"]
    device: MemoryDevice = harness["device"]

    device.simulate_connection_change(False)
    # Queued signal — pump the event loop until the label text changes.
    deadline = time.time() + 1.0
    while time.time() < deadline and "disconnected" not in win._device_label.text():
        qtbot.wait(20)
    assert "disconnected" in win._device_label.text()

    device.simulate_connection_change(True)
    deadline = time.time() + 1.0
    while time.time() < deadline and "disconnected" in win._device_label.text():
        qtbot.wait(20)
    assert "disconnected" not in win._device_label.text()
