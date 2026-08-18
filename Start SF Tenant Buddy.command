#!/bin/bash
# macOS: double-click this file in Finder to start SF Tenant Buddy.
cd "$(dirname "$0")" || exit 1
# Clear Gatekeeper quarantine on first run is up to the user; chmod +x is required once.
if [[ ! -x "$0" ]]; then
  chmod +x "$0" 2>/dev/null || true
fi
export PYTHONUNBUFFERED=1
if [[ -x ".venv/bin/python" ]]; then
  exec ".venv/bin/python" -m app.launch
fi
# Fallback if venv python path differs
exec python3 -m app.launch
