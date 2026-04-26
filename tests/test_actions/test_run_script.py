"""Tests for RunScriptAction."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest

from scriptdeck.actions.run_script import RunScriptAction
from scriptdeck.core.action import ActionExecutionError, action_from_dict


@pytest.fixture
def fake_scripts_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(
        "scriptdeck.actions.run_script.scripts_dir",
        lambda: tmp_path,
    )
    return tmp_path


def _write_script(dirpath: Path, name: str, body: str) -> Path:
    p = dirpath / name
    p.write_text(body)
    return p


def test_round_trip() -> None:
    a = RunScriptAction(script_name="hello.sh", timeout=30.0)
    data = a.to_dict()
    assert data == {"type": "run_script", "script_name": "hello.sh", "timeout": 30.0}
    restored = action_from_dict(data)
    assert isinstance(restored, RunScriptAction)
    assert restored.script_name == "hello.sh"
    assert restored.timeout == 30.0


def test_round_trip_default_timeout() -> None:
    restored = action_from_dict({"type": "run_script", "script_name": "x.sh"})
    assert isinstance(restored, RunScriptAction)
    assert restored.timeout == 60.0


def test_execute_runs_script_and_chmod_x(fake_scripts_dir: Path) -> None:
    script = _write_script(fake_scripts_dir, "ok.sh", "#!/bin/sh\nexit 0\n")
    # Not executable initially
    script.chmod(0o644)
    RunScriptAction("ok.sh").execute()
    assert script.stat().st_mode & 0o111  # was made executable


def test_execute_missing_script_raises(fake_scripts_dir: Path) -> None:
    with pytest.raises(ActionExecutionError, match="script not found"):
        RunScriptAction("nope.sh").execute()


def test_execute_nonzero_exit_raises(fake_scripts_dir: Path) -> None:
    _write_script(
        fake_scripts_dir, "bad.sh", "#!/bin/sh\necho 'oops' 1>&2\nexit 7\n"
    )
    with pytest.raises(ActionExecutionError, match="exited 7"):
        RunScriptAction("bad.sh").execute()


def test_execute_timeout_raises(fake_scripts_dir: Path) -> None:
    _write_script(fake_scripts_dir, "slow.sh", "#!/bin/sh\nsleep 5\n")
    with pytest.raises(ActionExecutionError, match="timed out"):
        RunScriptAction("slow.sh", timeout=0.1).execute()


def test_execute_uses_subprocess_run(fake_scripts_dir: Path) -> None:
    _write_script(fake_scripts_dir, "spy.sh", "#!/bin/sh\nexit 0\n")
    with patch("scriptdeck.actions.run_script.subprocess.run") as mock_run:
        mock_run.return_value.returncode = 0
        mock_run.return_value.stderr = ""
        RunScriptAction("spy.sh", timeout=12.5).execute()
    args, kwargs = mock_run.call_args
    assert args[0] == [str(fake_scripts_dir / "spy.sh")]
    assert kwargs["timeout"] == 12.5


def test_ctx_argument_is_optional(fake_scripts_dir: Path) -> None:
    _write_script(fake_scripts_dir, "x.sh", "#!/bin/sh\nexit 0\n")
    RunScriptAction("x.sh").execute(None)  # should not raise


def test_unused_param_is_ignored() -> None:
    # The action should accept any extra kwargs only via from_params if added
    # later; today extra dict keys are ignored by from_params signature handling.
    action: dict[str, Any] = {
        "type": "run_script",
        "script_name": "x.sh",
        "timeout": None,
    }
    restored = action_from_dict(action)
    assert isinstance(restored, RunScriptAction)
    assert restored.timeout is None
