"""Tests for KeystrokeAction."""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import pytest

from streamdeck_app.actions.keystroke import KeystrokeAction
from streamdeck_app.core.action import ActionExecutionError, action_from_dict


def test_execute_happy_path(mocker: Any) -> None:
    mock_controller_cls = mocker.patch("pynput.keyboard.Controller")
    mock_controller = MagicMock()
    mock_controller_cls.return_value = mock_controller

    action = KeystrokeAction("cmd+shift+4")
    action.execute()

    mock_controller.press.assert_any_call(mocker.ANY)
    mock_controller.release.assert_any_call(mocker.ANY)
    assert mock_controller.press.call_count == 3
    assert mock_controller.release.call_count == 3


def test_params_round_trip() -> None:
    action = KeystrokeAction("ctrl+c")
    params = action._params()
    assert params == {"keys": "ctrl+c"}
    restored = KeystrokeAction.from_params(params)
    assert restored.keys == "ctrl+c"


def test_registry_round_trip() -> None:
    action = KeystrokeAction("cmd+v")
    data = action.to_dict()
    restored = action_from_dict(data)
    assert isinstance(restored, KeystrokeAction)
    assert restored.keys == "cmd+v"


def test_unknown_key_raises() -> None:
    action = KeystrokeAction("cmd+unknownkey123")
    with pytest.raises(ActionExecutionError) as exc_info:
        action.execute()
    assert "Unknown key" in str(exc_info.value)
