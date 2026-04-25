"""Delay action."""

from __future__ import annotations

import time
from typing import Any

from streamdeck_app.core.action import Action, register_action


@register_action
class DelayAction(Action):
    """Sleep for a given number of seconds."""

    type_name = "delay"

    def __init__(self, seconds: float) -> None:
        if seconds < 0:
            raise ValueError("seconds must be non-negative")
        self.seconds = seconds

    def execute(self) -> None:
        time.sleep(self.seconds)

    def _params(self) -> dict[str, Any]:
        return {"seconds": self.seconds}

    @classmethod
    def from_params(cls, params: dict[str, Any]) -> DelayAction:
        return cls(seconds=params["seconds"])
