"""Tests for DelayAction."""

from __future__ import annotations

from typing import Any

from streamdeck_app.actions.delay import DelayAction
from streamdeck_app.core.action import action_from_dict


def test_execute_happy_path(mocker: Any) -> None:
    mock_sleep = mocker.patch("streamdeck_app.actions.delay.time.sleep")
    action = DelayAction(1.5)
    action.execute()
    mock_sleep.assert_called_once_with(1.5)


def test_params_round_trip() -> None:
    action = DelayAction(0.5)
    params = action._params()
    assert params == {"seconds": 0.5}
    restored = DelayAction.from_params(params)
    assert restored.seconds == 0.5


def test_registry_round_trip() -> None:
    action = DelayAction(2.0)
    data = action.to_dict()
    restored = action_from_dict(data)
    assert isinstance(restored, DelayAction)
    assert restored.seconds == 2.0
