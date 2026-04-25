"""Tests for ShellCommandAction."""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import pytest

from streamdeck_app.actions.shell import ShellCommandAction
from streamdeck_app.core.action import ActionExecutionError, action_from_dict


def test_execute_happy_path(mocker: Any) -> None:
    mock_run = mocker.patch("streamdeck_app.actions.shell.subprocess.run")
    mock_run.return_value = MagicMock(returncode=0, stderr="")

    action = ShellCommandAction("echo hello")
    action.execute()

    mock_run.assert_called_once_with(
        "echo hello",
        shell=True,
        capture_output=True,
        text=True,
        timeout=30.0,
        check=False,
    )


def test_execute_non_zero_exit_raises(mocker: Any) -> None:
    mock_run = mocker.patch("streamdeck_app.actions.shell.subprocess.run")
    mock_run.return_value = MagicMock(returncode=1, stderr="some error\nline two")

    action = ShellCommandAction("false")
    with pytest.raises(ActionExecutionError) as exc_info:
        action.execute()
    assert "exited with code 1" in str(exc_info.value)
    assert "some error" in str(exc_info.value)


def test_params_round_trip() -> None:
    action = ShellCommandAction("ls -la", shell=True, timeout=10.0)
    params = action._params()
    assert params == {"command": "ls -la", "shell": True, "timeout": 10.0}
    restored = ShellCommandAction.from_params(params)
    assert restored.command == "ls -la"
    assert restored.shell is True
    assert restored.timeout == 10.0


def test_registry_round_trip() -> None:
    action = ShellCommandAction("pwd", shell=False, timeout=None)
    data = action.to_dict()
    restored = action_from_dict(data)
    assert isinstance(restored, ShellCommandAction)
    assert restored.command == "pwd"
    assert restored.shell is False
    assert restored.timeout is None
