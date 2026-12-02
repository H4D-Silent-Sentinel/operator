#!/bin/zsh
set -eu
cd -- "${0:A:h}"
TRACKER="${DRONE_BACKEND:-${VISUAL_TRACKER:-${0:A:h}/../drone-backend}}"
if [[ ! -x "$TRACKER/.venv/bin/python" ]]; then
  echo "Set up the on-drone checkout first, in $TRACKER"
  echo "  python3.12 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt"
  exit 1
fi
export DRONE_BACKEND="$TRACKER"
export VISUAL_TRACKER="$TRACKER"
export PYTHONPATH="$TRACKER${PYTHONPATH:+:$PYTHONPATH}"
ELECTRON="${0:A:h}/desktop/node_modules/.bin/electron"
if [[ -x "$ELECTRON" ]]; then
  exec "$ELECTRON" "${0:A:h}/desktop"
fi
exec "$TRACKER/.venv/bin/python" "$TRACKER/scripts/launch/start_desktop.py"
