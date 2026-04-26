"""Smoke tests on the core contract. Other test_* files live in feature subdirs."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from scriptdeck.core import (
    Action,
    ActionContext,
    DeviceLayout,
    Key,
    Page,
    Profile,
    ProfileStore,
    action_from_dict,
    list_action_types,
    register_action,
)


@register_action
class _EchoAction(Action):
    type_name = "_test_echo"

    def __init__(self, msg: str) -> None:
        self.msg = msg

    def execute(self, ctx: ActionContext | None = None) -> None:
        return None

    def _params(self) -> dict[str, Any]:
        return {"msg": self.msg}

    @classmethod
    def from_params(cls, params: dict[str, Any]) -> "_EchoAction":
        return cls(msg=params["msg"])


def test_action_round_trip() -> None:
    a = _EchoAction("hello")
    data = a.to_dict()
    assert data == {"type": "_test_echo", "msg": "hello"}
    restored = action_from_dict(data)
    assert isinstance(restored, _EchoAction)
    assert restored.msg == "hello"


def test_unknown_action_type_raises() -> None:
    with pytest.raises(ValueError):
        action_from_dict({"type": "does-not-exist"})


def test_list_action_types_includes_test_action() -> None:
    assert "_test_echo" in list_action_types()


def test_profile_round_trip(tmp_path: Path) -> None:
    layout = DeviceLayout(rows=3, cols=5, key_image_size=(72, 72))
    profile = ProfileStore.default_profile_for(layout, name="Work")
    profile.pages[0].upsert_key(
        Key(index=0, label="hi", action=_EchoAction("yo"))
    )

    store = ProfileStore(path=tmp_path / "profiles.json")
    store.save([profile], active=0)
    loaded, active = store.load()

    assert active == 0
    assert len(loaded) == 1
    assert loaded[0].name == "Work"
    assert len(loaded[0].pages[0].keys) == layout.key_count
    k0 = loaded[0].pages[0].key_at(0)
    assert k0 is not None and k0.label == "hi"
    assert isinstance(k0.action, _EchoAction)
    assert k0.action.msg == "yo"


def test_profile_load_missing_file(tmp_path: Path) -> None:
    store = ProfileStore(path=tmp_path / "nope.json")
    profiles, active = store.load()
    assert profiles == []
    assert active == 0


def test_page_upsert_replaces_by_index() -> None:
    page = Page(keys=[Key(index=0, label="a"), Key(index=1, label="b")])
    page.upsert_key(Key(index=0, label="A"))
    assert page.key_at(0) is not None
    assert page.key_at(0).label == "A"  # type: ignore[union-attr]
    assert len(page.keys) == 2
