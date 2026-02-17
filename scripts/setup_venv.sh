#!/usr/bin/env bash
set -euo pipefail

PY_BIN="${PYTHON_BIN:-python3.12}"

if ! command -v "$PY_BIN" >/dev/null 2>&1; then
  echo "ERROR: '$PY_BIN' not found. Set PYTHON_BIN to your Python 3.12 binary." >&2
  exit 1
fi

"$PY_BIN" -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip setuptools wheel
python -m pip install pyslang
python -m pip install -e ".[viz,test]"

echo "Virtual environment ready at .venv with pyslang, editable install, pytest, networkx, and matplotlib."
