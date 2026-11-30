#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if command -v python3.12 >/dev/null 2>&1; then
  evox_python=python3.12
elif command -v python3 >/dev/null 2>&1; then
  evox_python=python3
else
  echo 'Install Python 3.12, then run this script again.' >&2
  exit 1
fi
"$evox_python" -c 'import sys; assert (3,12) <= sys.version_info[:2] < (3,14), "Use Python 3.12 or 3.13; this build was tested on 3.12."'
if [[ ! -x .venv/bin/python ]]; then
  "$evox_python" -m venv .venv
fi
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip install -e . --no-deps
exec .venv/bin/python -m streamlit run app/streamlit_app.py --server.address 127.0.0.1 --browser.gatherUsageStats false

