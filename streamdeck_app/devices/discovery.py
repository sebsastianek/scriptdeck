"""Device discovery using the ``streamdeck`` library."""

from __future__ import annotations

from streamdeck_app.core.device import DeviceAdapter
from streamdeck_app.devices.elgato import ElgatoStreamDeckAdapter

try:
    import StreamDeck.DeviceManager as _dm_module

    _STREAMDECK_AVAILABLE = True
except Exception:
    _STREAMDECK_AVAILABLE = False


def discover_devices() -> list[DeviceAdapter]:
    """Enumerate attached Elgato Stream Deck devices.

    Returns an empty list if the ``streamdeck`` library or ``hidapi`` is
    missing, or if no devices are found.  Never raises.
    """
    if not _STREAMDECK_AVAILABLE:
        return []
    try:
        manager = _dm_module.DeviceManager()
        decks = manager.enumerate()
        return [ElgatoStreamDeckAdapter(deck) for deck in decks]
    except Exception:
        return []
