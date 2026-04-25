"""Shell command action."""

from __future__ import annotations

import subprocess
from typing import Any

from streamdeck_app.core.action import Action, ActionExecutionError, register_action


@register_action
class ShellCommandAction(Action):
    """Run a shell or system command via subprocess."""

    type_name = "shell"

    def __init__(self, command: str, shell: bool = True, timeout: float | None = 30.0) -> None:
        if not command:
            raise ValueError("command must be non-empty")
        self.command = command
        self.shell = shell
        self.timeout = timeout

    def execute(self) -> None:
        try:
            result = subprocess.run(
                self.command,
                shell=self.shell,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise ActionExecutionError(
                f"Shell command timed out after {self.timeout}s: {self.command}"
            ) from exc
        except Exception as exc:
            raise ActionExecutionError(f"Shell command failed to run: {exc}") from exc

        if result.returncode != 0:
            stderr_tail = result.stderr.strip().splitlines()
            tail = "\n".join(stderr_tail[-5:]) if stderr_tail else ""
            raise ActionExecutionError(
                f"Shell command exited with code {result.returncode}: {self.command}\n{tail}"
            )

    def _params(self) -> dict[str, Any]:
        return {
            "command": self.command,
            "shell": self.shell,
            "timeout": self.timeout,
        }

    @classmethod
    def from_params(cls, params: dict[str, Any]) -> ShellCommandAction:
        return cls(
            command=params["command"],
            shell=params.get("shell", True),
            timeout=params.get("timeout", 30.0),
        )
