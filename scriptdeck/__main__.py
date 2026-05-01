"""CLI entry point: pick device, load profile, launch Qt GUI."""

from __future__ import annotations

import argparse
import logging
import sys
import warnings
from pathlib import Path
from typing import Any

from PyQt6.QtWidgets import QApplication

import scriptdeck.actions  # noqa: F401  (registers built-in actions on import)
from scriptdeck.core import DeviceAdapter
from scriptdeck.core.store import ProfileStore
from scriptdeck.devices import load_adapter, parse_device_config
from scriptdeck.devtools.virtual_device import VirtualDevice
from scriptdeck.gui.controller import DeviceController
from scriptdeck.gui.main_window import MainWindow
from scriptdeck.gui.style import THEME_QSS


def _pick_device(
    *,
    virtual: bool,
    device_spec: str | None,
    device_config: dict[str, Any],
) -> DeviceAdapter:
    if device_spec:
        device = load_adapter(device_spec, **device_config)
        device.connect()
        return device
    if device_config:
        warnings.warn(
            "--device-config is ignored without --device; the virtual device "
            "takes no configuration.",
            stacklevel=2,
        )
    if not virtual:
        warnings.warn(
            "No --device specified; falling back to the virtual device. "
            "Pass --device <module:Class> (or --device /path/to/file.py:Class) "
            "to use your own DeviceAdapter implementation.",
            stacklevel=2,
        )
    device: DeviceAdapter = VirtualDevice()
    device.connect()
    return device


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ScriptDeck")
    parser.add_argument(
        "--virtual",
        action="store_true",
        help="Use the software virtual device (default when --device is not given).",
    )
    parser.add_argument(
        "--device",
        dest="device_spec",
        type=str,
        default=None,
        metavar="MODULE:CLASS",
        help=(
            "Load a custom DeviceAdapter. Either '<module>:<ClassName>' "
            "(importable module on PYTHONPATH) or '/path/to/file.py:ClassName'."
        ),
    )
    parser.add_argument(
        "--device-config",
        action="append",
        default=None,
        metavar="KEY=VALUE",
        help=(
            "Pass a key=value pair to the adapter constructor (repeatable). "
            "E.g. --device-config serial=ABC123 --device-config interface=2."
        ),
    )
    parser.add_argument(
        "--profile-path",
        type=str,
        default=None,
        help="Path to profiles.json (default: macOS Application Support).",
    )
    args = parser.parse_args(argv)
    device_config = parse_device_config(args.device_config)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    app = QApplication(sys.argv)
    app.setApplicationName("ScriptDeck")
    app.setStyleSheet(THEME_QSS)

    store = ProfileStore(path=Path(args.profile_path) if args.profile_path else None)
    profiles, active_idx = store.load()

    device = _pick_device(
        virtual=args.virtual,
        device_spec=args.device_spec,
        device_config=device_config,
    )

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

    if isinstance(device, VirtualDevice):
        device.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
