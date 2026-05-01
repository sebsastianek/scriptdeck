"""Device adapters.

The package only ships the abstract `DeviceAdapter` (in `scriptdeck.core.device`)
plus an in-process `MemoryDevice` mock used by tests. To drive real hardware,
write your own subclass in any module on PYTHONPATH (or a standalone .py file)
and load it via `load_adapter("my_module:MyAdapter")` or the `--device` CLI flag.
"""

from __future__ import annotations

import importlib
import importlib.util
from pathlib import Path
from typing import Any

from scriptdeck.core.device import DeviceAdapter
from scriptdeck.devices.memory import MemoryDevice

__all__ = ["DeviceAdapter", "MemoryDevice", "load_adapter", "parse_device_config"]


def parse_device_config(items: list[str] | None) -> dict[str, Any]:
    """Parse ``--device-config key=val`` repeated args into a kwargs dict.

    Values are kept as strings — adapters coerce them however they like
    (most commonly via :func:`int`, :func:`float`, or by treating them as
    arbitrary identifiers like serial numbers).

    Empty / None input → ``{}``.
    """
    config: dict[str, Any] = {}
    for item in items or []:
        if "=" not in item:
            raise ValueError(
                f"--device-config expects key=value, got: {item!r}"
            )
        key, _, value = item.partition("=")
        key = key.strip()
        if not key:
            raise ValueError(f"--device-config has empty key: {item!r}")
        config[key] = value
    return config


def load_adapter(spec: str, **config: Any) -> DeviceAdapter:
    """Import and instantiate a `DeviceAdapter` from `spec`.

    `spec` is `"<module>:<ClassName>"`, where `<module>` is either:
      - a dotted importable module path (e.g. `"acme_decks.adapter:AcmeAdapter"`), or
      - a path to a `.py` file (e.g. `"/Users/me/decks/acme.py:AcmeAdapter"`).

    Any ``**config`` kwargs are passed straight to the adapter constructor.
    Adapters that take no configuration must accept ``**kwargs`` (or simply
    declare no parameters and refuse a non-empty config). The CLI builds
    ``**config`` from ``--device-config key=value`` arguments via
    :func:`parse_device_config`.

    The class must be a `DeviceAdapter` subclass. Raises `ValueError` on a
    malformed spec, `ImportError` if the module cannot be loaded,
    `AttributeError` if the class isn't found, and `TypeError` if the
    resolved class is not a `DeviceAdapter`.
    """
    if ":" not in spec:
        raise ValueError(f"adapter spec must be 'module:ClassName', got: {spec!r}")
    module_part, class_name = spec.rsplit(":", 1)

    module_path = Path(module_part)
    if module_path.suffix == ".py" or module_path.exists():
        module_spec = importlib.util.spec_from_file_location(
            f"_user_adapter_{module_path.stem}", module_path
        )
        if module_spec is None or module_spec.loader is None:
            raise ImportError(f"cannot load adapter file: {module_path}")
        module = importlib.util.module_from_spec(module_spec)
        module_spec.loader.exec_module(module)
    else:
        module = importlib.import_module(module_part)

    cls = getattr(module, class_name)
    if not (isinstance(cls, type) and issubclass(cls, DeviceAdapter)):
        raise TypeError(
            f"{spec!r} resolved to {cls!r}, which is not a DeviceAdapter subclass"
        )
    return cls(**config)
