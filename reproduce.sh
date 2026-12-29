#!/usr/bin/env bash
# One-click reproduction (Linux/macOS). Default level: paper. Others: analysis | verify
set -euo pipefail
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/python -c "import pm4py, pandas, scipy" 2>/dev/null || .venv/bin/python -m pip install -r requirements.txt
exec .venv/bin/python -u reproduce.py "$@"
