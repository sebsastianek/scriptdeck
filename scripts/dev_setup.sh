#!/usr/bin/env bash
# dev_setup.sh — one-shot development environment bootstrap
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
VENV_DIR="${PROJECT_ROOT}/.venv"

echo "==> streamdeck-app dev setup"

if [[ ! -d "${VENV_DIR}" ]]; then
    echo "--> Creating virtual environment in ${VENV_DIR} ..."
    python3 -m venv "${VENV_DIR}"
else
    echo "--> Virtual environment already exists."
fi

echo "--> Activating venv and installing dev dependencies ..."
# shellcheck source=/dev/null
source "${VENV_DIR}/bin/activate"
pip install --upgrade pip setuptools wheel
pip install -e "${PROJECT_ROOT}[dev]"

echo ""
echo "==> Setup complete. Next steps:"
echo "    source ${VENV_DIR}/bin/activate"
echo "    make run          # run with auto-discovered device"
echo "    make run-virtual  # run with on-screen virtual device"
echo "    make test         # run pytest"
echo "    make lint         # run ruff"
echo "    make typecheck    # run mypy"
echo "    make dist         # build standalone macOS .app"
