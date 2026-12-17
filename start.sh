#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -x .venv/bin/python ]]; then python3 -m venv .venv; fi
.venv/bin/python -m pip install -r backend/requirements.txt
if [[ ! -f backend/.env ]]; then .venv/bin/python tools/configure.py; fi
exec .venv/bin/python backend/app.py
