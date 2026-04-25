"""Open URL action."""

from __future__ import annotations

import webbrowser
from typing import Any

from streamdeck_app.core.action import Action, register_action


@register_action
class OpenURLAction(Action):
    """Open a URL in the default browser."""

    type_name = "open_url"

    def __init__(self, url: str) -> None:
        if not url:
            raise ValueError("url must be non-empty")
        self.url = url

    def execute(self) -> None:
        webbrowser.open(self.url)

    def _params(self) -> dict[str, Any]:
        return {"url": self.url}

    @classmethod
    def from_params(cls, params: dict[str, Any]) -> OpenURLAction:
        return cls(url=params["url"])
