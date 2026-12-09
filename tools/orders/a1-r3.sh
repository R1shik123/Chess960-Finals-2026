#!/usr/bin/env bash
# A1 orders, round 3 (Wed 9 Dec 2026): conversion test of the conversion fixes, 4 arms in parallel on the Mac.
#   bash tools/orders/a1-r3.sh          (~40-60 min; run when the Mac is NOT doing timing runs or the Texel fit)
# Needs runs/a1_train/pgn (tools/orders/a1-r2.sh step 1 builds it). Pre-tested by A1. Log: runs/orders/a1-r3.log
# Env: NODES (default 12600 = the Round 1 median), LIMIT (positions, default 40), HI (games per arm, default all)
set -euo pipefail
mkdir -p runs/orders; LOG=runs/orders/a1-r3.log; exec > >(tee -a "$LOG") 2>&1
NODES=${NODES:-12600}; LIMIT=${LIMIT:-40}; HI=${HI:-1000000}
POS=runs/a1_train/cap_positions.json
[ -d runs/a1_train/pgn ] || { echo "run tools/orders/a1-r2.sh step 1 first (archived games)"; exit 1; }
[ -s "$POS" ] || python3 tools/a1_train/conversion_test.py build --out "$POS" --limit "$LIMIT"
git fetch -q origin
git show origin/p1/a1-cap:my_bot/bot.py > /tmp/a1_cap.py        # main + mop-up fix + cap pressure, all switches off
run() { python3 tools/a1_train/conversion_test.py play --positions "$POS" --nodes "$NODES" --hi "$HI" "$@" | tail -1; }
run --bot my_bot/bot.py                                         > runs/orders/conv_1_main.txt & P1=$!
run --bot /tmp/a1_cap.py --opt USE_MOPUP2=1                      > runs/orders/conv_2_mopup.txt & P2=$!
run --bot /tmp/a1_cap.py --opt USE_MOPUP2=1 --opt USE_PASSER_KING=1 > runs/orders/conv_3_mopup_e2.txt & P3=$!
run --bot /tmp/a1_cap.py --opt USE_MOPUP2=1 --opt USE_CAP_PRESSURE=1 > runs/orders/conv_4_mopup_cap.txt & P4=$!
wait "$P1" "$P2" "$P3" "$P4"        # explicit PIDs: a bare `wait` would also wait for the log's tee and hang
cat runs/orders/conv_*.txt
echo "Read: points per arm on the same positions (paired). A fix earns a farm slot only if it beats main by >= 3 points"
echo "out of 40. A1 orders round 3: DONE"
