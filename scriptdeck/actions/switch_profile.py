"""Switch to another profile by name."""

from __future__ import annotations

from typing import Any, ClassVar

from scriptdeck.core.action import (
    Action,
    ActionContext,
    ActionExecutionError,
    register_action,
)


@register_action
class SwitchProfileAction(Action):
    """Switch the active profile to `profile_name` via the runtime context."""

    type_name: ClassVar[str] = "switch_profile"

    def __init__(self, profile_name: str) -> None:
        self.profile_name = profile_name

    def execute(self, ctx: ActionContext | None = None) -> None:
        if ctx is None or ctx.switch_profile is None:
            raise ActionExecutionError(
                "switch_profile action invoked without a runtime context"
            )
        ctx.switch_profile(self.profile_name)

    def _params(self) -> dict[str, Any]:
        return {"profile_name": self.profile_name}

    @classmethod
    def from_params(cls, params: dict[str, Any]) -> SwitchProfileAction:
        return cls(profile_name=str(params["profile_name"]))
