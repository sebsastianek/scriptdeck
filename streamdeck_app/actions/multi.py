"""Multi-action that runs child actions in sequence."""

from __future__ import annotations

from typing import Any

from streamdeck_app.core.action import Action, ActionExecutionError, action_from_dict, register_action


@register_action
class MultiAction(Action):
    """Execute a list of child actions in order, halting on the first error."""

    type_name = "multi"

    def __init__(self, actions: list[Action]) -> None:
        self.actions = list(actions)

    def execute(self) -> None:
        for action in self.actions:
            try:
                action.execute()
            except ActionExecutionError:
                raise
            except Exception as exc:
                raise ActionExecutionError(
                    f"Child action {action.type_name!r} failed: {exc}"
                ) from exc

    def _params(self) -> dict[str, Any]:
        return {"actions": [a.to_dict() for a in self.actions]}

    @classmethod
    def from_params(cls, params: dict[str, Any]) -> MultiAction:
        raw_actions = params.get("actions", [])
        if not isinstance(raw_actions, list):
            raise ValueError("'actions' must be a list")
        actions = [action_from_dict(d) for d in raw_actions]
        return cls(actions=actions)
