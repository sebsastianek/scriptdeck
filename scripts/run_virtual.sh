#!/usr/bin/env bash
# run_virtual.sh — convenience launcher for the virtual device mode
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

# Prefer activated venv; fall back to local one
if [[ -n "${VIRTUAL_ENV:-}" ]]; then
    PYTHON="python"
else
    PYTHON="${PROJECT_ROOT}/.venv/bin/python"
fi

echo "==> Starting streamdeck-app in virtual device mode"
exec "${PYTHON}" -m streamdeck_app --virtual
