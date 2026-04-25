"""Standalone CLI to open a VirtualStreamDeck window for manual inspection."""

from __future__ import annotations

import sys

from PyQt6.QtWidgets import QApplication

from streamdeck_app.devtools.virtual_device import VirtualStreamDeck
from streamdeck_app.core.device import KeyEvent


def main() -> int:
    """Open a VirtualStreamDeck window and log key events to stdout.

    Returns an exit code suitable for ``sys.exit``.
    """
    app = QApplication(sys.argv)
    deck = VirtualStreamDeck()

    def _log_event(event: KeyEvent) -> None:
        state = "pressed" if event.pressed else "released"
        print(f"Key {event.key_index} {state}")

    deck.on_key_event(_log_event)
    deck.connect()

    # Keep the process alive until the window is closed.
    return app.exec()
