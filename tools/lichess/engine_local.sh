#!/bin/sh
# Local lichess-bot engine (A2): our bot in the venv on this machine, fixed time per move (UCI_FIXED_TIME).
KIT=$(cd "$(dirname "$0")/../.." && pwd)
exec "${PYTHON:-$KIT/../YSL-TWIZZY-IITB-CHESSBOT-EDITION/venv/bin/python}" "$KIT/tools/uci_bot.py" "$KIT/my_bot"
