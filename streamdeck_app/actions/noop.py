"""No-op action."""

from __future__ import annotations

from typing import Any

from streamdeck_app.core.action import Action, register_action


@register_action
class NoOpAction(Action):
    """Does nothing. Useful as a placeholder or for testing."""

    type_name = "noop"

    def __init__(self) -> None:
        pass

    def execute(self) -> None:
        return None

    def _params(self) -> dict[str, Any]:
        return {}

    @classmethod
    def from_params(cls, params: dict[str, Any]) -> NoOpAction:
        return cls()
