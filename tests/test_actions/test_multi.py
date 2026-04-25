"""Tests for MultiAction."""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import pytest

from streamdeck_app.actions.multi import MultiAction
from streamdeck_app.actions.noop import NoOpAction
from streamdeck_app.actions.shell import ShellCommandAction
from streamdeck_app.core.action import ActionExecutionError, action_from_dict


def test_execute_runs_children_in_order(mocker: Any) -> None:
    mock_run = mocker.patch("streamdeck_app.actions.shell.subprocess.run")
    mock_run.return_value = MagicMock(returncode=0, stderr="")

    child1 = ShellCommandAction("echo one")
    child2 = ShellCommandAction("echo two")
    action = MultiAction([child1, child2])
    action.execute()

    assert mock_run.call_count == 2


def test_execute_halts_on_first_error(mocker: Any) -> None:
    mock_run = mocker.patch("streamdeck_app.actions.shell.subprocess.run")
    mock_run.return_value = MagicMock(returncode=1, stderr="err")

    child1 = ShellCommandAction("false")
    child2 = ShellCommandAction("echo two")
    action = MultiAction([child1, child2])
    with pytest.raises(ActionExecutionError):
        action.execute()

    assert mock_run.call_count == 1


def test_params_round_trip(mocker: Any) -> None:
    mock_run = mocker.patch("streamdeck_app.actions.shell.subprocess.run")
    mock_run.return_value = MagicMock(returncode=0, stderr="")

    child = ShellCommandAction("echo hi")
    action = MultiAction([child])
    params = action._params()
    assert params == {
        "actions": [{"type": "shell", "command": "echo hi", "shell": True, "timeout": 30.0}]
    }
    restored = MultiAction.from_params(params)
    assert len(restored.actions) == 1
    assert isinstance(restored.actions[0], ShellCommandAction)
    assert restored.actions[0].command == "echo hi"


def test_registry_round_trip(mocker: Any) -> None:
    mock_run = mocker.patch("streamdeck_app.actions.shell.subprocess.run")
    mock_run.return_value = MagicMock(returncode=0, stderr="")

    child = NoOpAction()
    action = MultiAction([child])
    data = action.to_dict()
    restored = action_from_dict(data)
    assert isinstance(restored, MultiAction)
    assert len(restored.actions) == 1
    assert isinstance(restored.actions[0], NoOpAction)
