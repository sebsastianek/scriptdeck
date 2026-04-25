"""Tests for NoOpAction."""

from __future__ import annotations

from streamdeck_app.actions.noop import NoOpAction
from streamdeck_app.core.action import action_from_dict


def test_execute_does_nothing() -> None:
    action = NoOpAction()
    result = action.execute()
    assert result is None


def test_params_round_trip() -> None:
    action = NoOpAction()
    params = action._params()
    assert params == {}
    restored = NoOpAction.from_params(params)
    assert isinstance(restored, NoOpAction)


def test_registry_round_trip() -> None:
    action = NoOpAction()
    data = action.to_dict()
    restored = action_from_dict(data)
    assert isinstance(restored, NoOpAction)
