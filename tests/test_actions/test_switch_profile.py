"""Tests for SwitchProfileAction."""

from __future__ import annotations

import pytest

from scriptdeck.actions.switch_profile import SwitchProfileAction
from scriptdeck.core.action import ActionContext, ActionExecutionError, action_from_dict


def test_round_trip() -> None:
    a = SwitchProfileAction(profile_name="Work")
    data = a.to_dict()
    assert data == {"type": "switch_profile", "profile_name": "Work"}
    restored = action_from_dict(data)
    assert isinstance(restored, SwitchProfileAction)
    assert restored.profile_name == "Work"


def test_execute_calls_ctx_switch_profile() -> None:
    calls: list[str] = []
    ctx = ActionContext(switch_profile=calls.append)
    SwitchProfileAction("Gaming").execute(ctx)
    assert calls == ["Gaming"]


def test_execute_without_ctx_raises() -> None:
    with pytest.raises(ActionExecutionError, match="without a runtime context"):
        SwitchProfileAction("X").execute(None)


def test_execute_with_ctx_missing_callable_raises() -> None:
    ctx = ActionContext(switch_profile=None)
    with pytest.raises(ActionExecutionError, match="without a runtime context"):
        SwitchProfileAction("X").execute(ctx)
