"""CLI entry point: discover device, load profile, launch Qt GUI."""

from __future__ import annotations

import argparse
import contextlib
import logging
import sys
import warnings
from pathlib import Path

from PyQt6.QtWidgets import QApplication

from streamdeck_app.core import DeviceAdapter
from streamdeck_app.core.store import ProfileStore
from streamdeck_app.gui.controller import DeviceController
from streamdeck_app.gui.main_window import MainWindow

# Sibling features — may not exist in this worktree.
with contextlib.suppress(ImportError):
    import streamdeck_app.actions  # noqa: F401

try:
    from streamdeck_app.devices import discover_devices
except ImportError:
    discover_devices = None  # type: ignore[misc,assignment]

try:
    from streamdeck_app.devtools.virtual_device import VirtualStreamDeck
except ImportError:
    VirtualStreamDeck = None  # type: ignore[misc,assignment]


def _pick_device(virtual: bool) -> DeviceAdapter:
    if virtual:
        if VirtualStreamDeck is None:
            raise RuntimeError(
                "--virtual requested but VirtualStreamDeck is not available"
            )
        device: DeviceAdapter = VirtualStreamDeck()
        device.connect()
        return device

    if discover_devices is not None:
        found = discover_devices()
        if found:
            device = found[0]
            device.connect()
            return device

    warnings.warn(
        "No physical device found; falling back to virtual device.",
        stacklevel=2,
    )
    if VirtualStreamDeck is None:
        raise RuntimeError(
            "No device discovered and VirtualStreamDeck is not available"
        )
    device = VirtualStreamDeck()
    device.connect()
    return device


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Stream Deck desktop app")
    parser.add_argument(
        "--virtual",
        action="store_true",
        help="Use the software virtual device instead of real hardware",
    )
    parser.add_argument(
        "--profile-path",
        type=str,
        default=None,
        help="Path to profiles.json (default: macOS Application Support)",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    app = QApplication(sys.argv)
    app.setApplicationName("Stream Deck App")

    store = ProfileStore(
        path=ProfileStore(path=Path(args.profile_path)).path
        if args.profile_path
        else None
    )
    profiles, active_idx = store.load()

    device = _pick_device(virtual=args.virtual)

    if not profiles:
        profiles = [ProfileStore.default_profile_for(device.layout)]
        active_idx = 0

    controller = DeviceController(
        device=device,
        profile=profiles[active_idx],
        store=store,
    )
    controller.attach()

    window = MainWindow(
        controller=controller,
        store=store,
        profiles=profiles,
        active_profile_idx=active_idx,
    )
    window.show()

    # If we launched a virtual device, show its window too when available.
    if args.virtual and hasattr(device, "show"):
        device.show()  # type: ignore[union-attr]

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
