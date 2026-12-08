#!/bin/bash
# Run our Lichess bot locally (A2). Usage: LICHESS_BOT_TOKEN=... bash tools/lichess/run_local.sh [0.25|0.5]
# The token is read from the environment only; it is never written to a file or committed.
set -e
SECS=${1:-0.25}
[[ "$SECS" =~ ^(0\.25|0\.5|1\.0)$ ]] || { echo "seconds must be 0.25, 0.5 or 1.0"; exit 1; }
[ -n "$LICHESS_BOT_TOKEN" ] || { echo "set LICHESS_BOT_TOKEN in the environment first"; exit 1; }
KIT=$(cd "$(dirname "$0")/../.." && pwd)
PY=${PYTHON:-$KIT/../YSL-TWIZZY-IITB-CHESSBOT-EDITION/venv/bin/python}
LB=${LICHESS_BOT_DIR:-$HOME/.cache/ysl-lichess-bot}
if [ ! -d "$LB/.git" ]; then
  git clone -q https://github.com/lichess-bot-devs/lichess-bot.git "$LB"
  git -C "$LB" checkout -q a31b965a8eda79f3a8ec76b49ef9349fbf6c63bd      # same pinned commit as the workflow
  "$PY" -m pip install -q -r "$LB/requirements.txt"
fi
chmod +x "$KIT/tools/lichess/engine_local.sh"
"$PY" "$KIT/tools/lichess/make_config.py" "$LB" --engine "$KIT/tools/lichess/engine_local.sh" --rating-diff 500
cd "$LB" && UCI_FIXED_TIME=$SECS PYTHON=$PY exec "$PY" lichess-bot.py
