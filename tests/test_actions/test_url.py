"""Tests for OpenURLAction."""

from __future__ import annotations

from typing import Any

from streamdeck_app.actions.url import OpenURLAction
from streamdeck_app.core.action import action_from_dict


def test_execute_happy_path(mocker: Any) -> None:
    mock_open = mocker.patch("streamdeck_app.actions.url.webbrowser.open")
    action = OpenURLAction("https://example.com")
    action.execute()
    mock_open.assert_called_once_with("https://example.com")


def test_params_round_trip() -> None:
    action = OpenURLAction("https://example.com")
    params = action._params()
    assert params == {"url": "https://example.com"}
    restored = OpenURLAction.from_params(params)
    assert restored.url == "https://example.com"


def test_registry_round_trip() -> None:
    action = OpenURLAction("https://kimi.moonshot.cn")
    data = action.to_dict()
    restored = action_from_dict(data)
    assert isinstance(restored, OpenURLAction)
    assert restored.url == "https://kimi.moonshot.cn"
