#!/usr/bin/env python3
"""Minimal py2app setup for scriptdeck.

Usage:
    python setup_py2app.py py2app -A   # alias build (fast iteration)
    python setup_py2app.py py2app      # full standalone .app
"""

from __future__ import annotations

from setuptools import setup

from scriptdeck import __version__ as VERSION

APP = ["scriptdeck/__main__.py"]

OPTIONS = {
    "argv_emulation": False,
    "packages": ["scriptdeck"],
    "plist": {
        "CFBundleName": "ScriptDeck",
        "CFBundleIdentifier": "com.sebsastianek.scriptdeck",
        "CFBundleVersion": VERSION,
        "CFBundleShortVersionString": VERSION,
        "NSHighResolutionCapable": True,
        "NSAppleEventsUsageDescription": "Used by user scripts that invoke AppleScript / osascript.",
    },
}

setup(
    name="ScriptDeck",
    version=VERSION,
    app=APP,
    options={"py2app": OPTIONS},
    setup_requires=["py2app"],
)
