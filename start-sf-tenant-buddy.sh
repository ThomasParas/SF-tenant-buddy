#!/usr/bin/env bash
# Linux / macOS terminal: ./start-sf-tenant-buddy.sh
# Or double-click if your file manager allows executing .sh files.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONUNBUFFERED=1
if [[ -x ".venv/bin/python" ]]; then
  exec ".venv/bin/python" -m app.launch
fi
exec python3 -m app.launch
