#!/usr/bin/env python3
"""Minimal py2app setup for streamdeck-app.

Usage:
    python setup_py2app.py py2app -A   # alias build (fast iteration)
    python setup_py2app.py py2app      # full standalone .app
"""

from __future__ import annotations

from setuptools import setup

try:
    from streamdeck_app import __version__ as VERSION
except Exception:  # pragma: no cover
    VERSION = "0.1.0"

APP = ["streamdeck_app/__main__.py"]

OPTIONS = {
    "argv_emulation": False,
    "packages": ["streamdeck_app"],
    "plist": {
        "CFBundleName": "Stream Deck App",
        "CFBundleIdentifier": "com.sebsastianek.streamdeckapp",
        "CFBundleVersion": VERSION,
        "CFBundleShortVersionString": VERSION,
        "NSHighResolutionCapable": True,
        "NSAppleEventsUsageDescription": "Used to run AppleScript actions you configure.",
        "NSAccessibilityUsageDescription": "Used to send keystroke actions to other apps.",
    },
}

setup(
    name="Stream Deck App",
    version=VERSION,
    app=APP,
    options={"py2app": OPTIONS},
    setup_requires=["py2app"],
)
