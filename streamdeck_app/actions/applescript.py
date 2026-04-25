"""AppleScript action."""

from __future__ import annotations

import subprocess
from typing import Any

from streamdeck_app.core.action import Action, ActionExecutionError, register_action


@register_action
class AppleScriptAction(Action):
    """Run an AppleScript via osascript."""

    type_name = "applescript"

    def __init__(self, script: str) -> None:
        if not script:
            raise ValueError("script must be non-empty")
        self.script = script

    def execute(self) -> None:
        try:
            result = subprocess.run(
                ["osascript", "-e", self.script],
                capture_output=True,
                text=True,
                check=False,
            )
        except Exception as exc:
            raise ActionExecutionError(f"AppleScript failed to run: {exc}") from exc

        if result.returncode != 0:
            stderr_tail = result.stderr.strip().splitlines()
            tail = "\n".join(stderr_tail[-5:]) if stderr_tail else ""
            raise ActionExecutionError(
                f"AppleScript exited with code {result.returncode}:\n{tail}"
            )

    def _params(self) -> dict[str, Any]:
        return {"script": self.script}

    @classmethod
    def from_params(cls, params: dict[str, Any]) -> AppleScriptAction:
        return cls(script=params["script"])
