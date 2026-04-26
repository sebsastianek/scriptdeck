"""CLI entry point: discover device, load profile, launch Qt GUI."""

from __future__ import annotations

import argparse
import logging
import sys
import warnings
from pathlib import Path

from PyQt6.QtWidgets import QApplication

import scriptdeck.actions  # noqa: F401  (registers built-in actions on import)
from scriptdeck.core import DeviceAdapter
from scriptdeck.core.store import ProfileStore
from scriptdeck.devices import discover_devices
from scriptdeck.devtools.virtual_device import VirtualStreamDeck
from scriptdeck.gui.controller import DeviceController
from scriptdeck.gui.main_window import MainWindow


def _pick_device(virtual: bool) -> DeviceAdapter:
    if not virtual:
        found = discover_devices()
        if found:
            device = found[0]
            device.connect()
            return device
        warnings.warn(
            "No physical device found; falling back to virtual device.",
            stacklevel=2,
        )
    device = VirtualStreamDeck()
    device.connect()
    return device


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ScriptDeck")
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
    app.setApplicationName("ScriptDeck")

    store = ProfileStore(path=Path(args.profile_path) if args.profile_path else None)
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

    if args.virtual and hasattr(device, "show"):
        device.show()  # type: ignore[union-attr]

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
