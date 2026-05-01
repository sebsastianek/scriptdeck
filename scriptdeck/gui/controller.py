"""DeviceController wires a DeviceAdapter to a Profile."""

from __future__ import annotations

import logging
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from scriptdeck.core import (
    ActionContext,
    ActionExecutionError,
    DeviceAdapter,
    KeyEvent,
    Profile,
)
from scriptdeck.core.models import Key
from scriptdeck.core.store import ProfileStore
from scriptdeck.gui.image_render import render_key_image

logger = logging.getLogger(__name__)


class DeviceController:
    """Owns a device, a profile, and a store.

    * ``attach()`` registers the key-event callback and renders the current
      profile onto the device.
    * ``apply_profile()`` re-renders every key image for the current page.
    * ``set_key(key)`` updates a single key in the current page and re-renders
      it on the device.
    * ``switch_profile(profile)`` swaps the active profile and applies it.
    * ``detach()`` shuts down the action executor and disconnects the device.
    """

    def __init__(
        self,
        device: DeviceAdapter,
        profile: Profile,
        store: ProfileStore,
    ) -> None:
        self.device = device
        self.profile = profile
        self.store = store
        self._executor = ThreadPoolExecutor(
            max_workers=4,
            thread_name_prefix="action_exec",
        )
        self._event_callback: Callable[[KeyEvent], None] | None = None
        self.switch_profile_callback: Callable[[str], None] | None = None

    def attach(self) -> None:
        """Connect device, register callback, and render the active page."""
        if not self.device.is_connected:
            self.device.connect()

        def _on_event(event: KeyEvent) -> None:
            if not event.pressed:
                return
            page = self.profile.current_page()
            key = page.key_at(event.key_index)
            if key is None or key.action is None:
                return
            self._executor.submit(self._run_action, key.action)

        self._event_callback = _on_event
        self.device.on_key_event(_on_event)
        self.apply_profile()

    def _run_action(self, action: object) -> None:
        ctx = ActionContext(switch_profile=self.switch_profile_callback)
        try:
            action.execute(ctx)  # type: ignore[union-attr]
        except ActionExecutionError:
            logger.exception("Action execution failed")
        except Exception:  # noqa: BLE001
            logger.exception("Unexpected error during action execution")

    def apply_profile(self) -> None:
        """Push every key image for the current page to the device."""
        page = self.profile.current_page()
        layout = self.device.layout
        for i in range(layout.key_count):
            key = page.key_at(i)
            label = key.label if key else ""
            image_path = key.image_path if key else None
            img = render_key_image(layout, label, image_path)
            self.device.set_key_image(i, img)

    def set_key(self, key: Key) -> None:
        """Persist *key* into the current page and re-render it."""
        self.profile.current_page().upsert_key(key)
        layout = self.device.layout
        img = render_key_image(layout, key.label, key.image_path)
        self.device.set_key_image(key.index, img)

    def switch_profile(self, profile: Profile) -> None:
        """Swap to *profile* and render it."""
        self.profile = profile
        self.apply_profile()

    def detach(self) -> None:
        """Shut down the executor and disconnect the device."""
        self._executor.shutdown(wait=False, cancel_futures=True)
        if self.device.is_connected:
            self.device.disconnect()
