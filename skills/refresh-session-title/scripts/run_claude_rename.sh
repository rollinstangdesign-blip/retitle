#!/bin/sh
set -eu

SKILL_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
VENV_PYTHON="$SKILL_DIR/.venv/bin/python"

if [ -x "$VENV_PYTHON" ]; then
  exec "$VENV_PYTHON" "$SKILL_DIR/scripts/rename_claude_session.py" "$@"
fi

exec python3 "$SKILL_DIR/scripts/rename_claude_session.py" "$@"
