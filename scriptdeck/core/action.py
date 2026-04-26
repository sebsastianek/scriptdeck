"""Action ABC + registry.

Every concrete action subclasses `Action`, sets a unique `type_name`, and is registered
via `@register_action`. `to_dict`/`action_from_dict` give round-trip JSON serialization.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, ClassVar


class ActionExecutionError(RuntimeError):
    """Raised by an Action when it fails at runtime."""


@dataclass
class ActionContext:
    """Runtime affordances passed into `Action.execute()`.

    Lets actions reach back into the host (e.g. switch profiles) without a
    direct dependency on the GUI/controller layer.
    """

    switch_profile: Callable[[str], None] | None = None


class Action(ABC):
    """Base class for everything a key can do.

    Subclasses must:
      - set `type_name: ClassVar[str]` to a unique stable identifier
      - implement `execute(ctx)` (called when the bound key is pressed)
      - implement `_params()` (return a JSON-serializable dict of constructor args)
      - implement `from_params(params)` (reconstruct from that dict)

    Action instances must be cheap to construct and free of GUI/device references —
    they are serialized into profile JSON and rehydrated on load.
    """

    type_name: ClassVar[str] = ""

    @abstractmethod
    def execute(self, ctx: ActionContext | None = None) -> None:
        """Perform the action. May raise `ActionExecutionError`."""

    @abstractmethod
    def _params(self) -> dict[str, Any]:
        """Return constructor params, JSON-serializable."""

    @classmethod
    @abstractmethod
    def from_params(cls, params: dict[str, Any]) -> Action:
        """Construct an instance from `_params()` output."""

    def to_dict(self) -> dict[str, Any]:
        if not self.type_name:
            raise TypeError(f"{type(self).__name__} is missing `type_name`")
        return {"type": self.type_name, **self._params()}


_registry: dict[str, type[Action]] = {}


def register_action(cls: type[Action]) -> type[Action]:
    """Class decorator. Registers `cls` under its `type_name`."""
    if not cls.type_name:
        raise TypeError(f"{cls.__name__} is missing `type_name`")
    if cls.type_name in _registry and _registry[cls.type_name] is not cls:
        raise ValueError(f"action type_name collision: {cls.type_name!r}")
    _registry[cls.type_name] = cls
    return cls


def action_from_dict(data: dict[str, Any]) -> Action:
    type_name = data.get("type")
    if not isinstance(type_name, str):
        raise ValueError(f"action dict missing 'type' key: {data!r}")
    try:
        cls = _registry[type_name]
    except KeyError as exc:
        raise ValueError(f"unknown action type: {type_name!r}") from exc
    params = {k: v for k, v in data.items() if k != "type"}
    return cls.from_params(params)


def list_action_types() -> list[str]:
    """All registered action type names, sorted."""
    return sorted(_registry)
