"""Run a script from the shared scripts directory."""

from __future__ import annotations

import subprocess
from typing import Any, ClassVar

from scriptdeck.actions._paths import scripts_dir
from scriptdeck.core.action import (
    Action,
    ActionContext,
    ActionExecutionError,
    register_action,
)

_DEFAULT_TIMEOUT = 60.0


@register_action
class RunScriptAction(Action):
    """Execute `<scripts_dir>/<script_name>`.

    The script's shebang line decides the interpreter (bash, python, osascript, ...).
    The action ensures the file is executable before running.
    """

    type_name: ClassVar[str] = "run_script"

    def __init__(self, script_name: str, timeout: float | None = _DEFAULT_TIMEOUT) -> None:
        self.script_name = script_name
        self.timeout = timeout

    def execute(self, ctx: ActionContext | None = None) -> None:
        path = scripts_dir() / self.script_name
        if not path.exists():
            raise ActionExecutionError(f"script not found: {path}")
        try:
            path.chmod(path.stat().st_mode | 0o111)
        except OSError as exc:
            raise ActionExecutionError(f"cannot make {path} executable: {exc}") from exc
        try:
            result = subprocess.run(
                [str(path)],
                capture_output=True,
                text=True,
                timeout=self.timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise ActionExecutionError(
                f"script {self.script_name!r} timed out after {self.timeout}s"
            ) from exc
        except OSError as exc:
            raise ActionExecutionError(f"failed to run {path}: {exc}") from exc
        if result.returncode != 0:
            stderr_tail = (result.stderr or "")[-500:].rstrip()
            raise ActionExecutionError(
                f"script {self.script_name!r} exited {result.returncode}: {stderr_tail}"
            )

    def _params(self) -> dict[str, Any]:
        return {"script_name": self.script_name, "timeout": self.timeout}

    @classmethod
    def from_params(cls, params: dict[str, Any]) -> RunScriptAction:
        timeout_raw = params.get("timeout", _DEFAULT_TIMEOUT)
        timeout: float | None = None if timeout_raw is None else float(timeout_raw)
        return cls(script_name=str(params["script_name"]), timeout=timeout)
