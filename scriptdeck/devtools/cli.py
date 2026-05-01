"""Standalone CLI to open the on-screen virtual device for manual inspection."""

from __future__ import annotations

import sys

from PyQt6.QtWidgets import QApplication

from scriptdeck.core.device import KeyEvent
from scriptdeck.devtools.virtual_device import VirtualDevice


def main() -> int:
    """Open a VirtualDevice window and log key events to stdout.

    Returns an exit code suitable for ``sys.exit``.
    """
    app = QApplication(sys.argv)
    deck = VirtualDevice()

    def _log_event(event: KeyEvent) -> None:
        state = "pressed" if event.pressed else "released"
        print(f"Key {event.key_index} {state}")

    deck.on_key_event(_log_event)
    deck.connect()

    return app.exec()
