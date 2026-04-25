"""Tests for AppleScriptAction."""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import pytest

from streamdeck_app.actions.applescript import AppleScriptAction
from streamdeck_app.core.action import ActionExecutionError, action_from_dict


def test_execute_happy_path(mocker: Any) -> None:
    mock_run = mocker.patch("streamdeck_app.actions.applescript.subprocess.run")
    mock_run.return_value = MagicMock(returncode=0, stderr="")

    action = AppleScriptAction('display dialog "Hello"')
    action.execute()

    mock_run.assert_called_once_with(
        ["osascript", "-e", 'display dialog "Hello"'],
        capture_output=True,
        text=True,
        check=False,
    )


def test_execute_non_zero_exit_raises(mocker: Any) -> None:
    mock_run = mocker.patch("streamdeck_app.actions.applescript.subprocess.run")
    mock_run.return_value = MagicMock(returncode=1, stderr="syntax error")

    action = AppleScriptAction("bad script")
    with pytest.raises(ActionExecutionError) as exc_info:
        action.execute()
    assert "exited with code 1" in str(exc_info.value)
    assert "syntax error" in str(exc_info.value)


def test_params_round_trip() -> None:
    action = AppleScriptAction('beep')
    params = action._params()
    assert params == {"script": "beep"}
    restored = AppleScriptAction.from_params(params)
    assert restored.script == "beep"


def test_registry_round_trip() -> None:
    action = AppleScriptAction('tell application "Finder" to activate')
    data = action.to_dict()
    restored = action_from_dict(data)
    assert isinstance(restored, AppleScriptAction)
    assert restored.script == 'tell application "Finder" to activate'
