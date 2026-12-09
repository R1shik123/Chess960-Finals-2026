#!/usr/bin/env bash
# A1 orders, round 5 (Wed 9 Dec 2026): Texel W2 = a second fitting step from W1. Run ONLY after W1 passes its timed
# SPRTs (519 / 813 weights sat on the 40 cp cap, so the fit wanted to go further).
#   bash tools/orders/a1-r5.sh     (Mac; same data and settings as W1; log runs/orders/a1-r5.log). Pre-tested by A1.
# Env: SF12_GLOB (default runs/night/data/sf12-*.csv), EPOCHS (default 3000), W1_REF (default origin/p1/texel-w1)
set -euo pipefail
mkdir -p runs/orders runs/w2; LOG=runs/orders/a1-r5.log; exec > >(tee -a "$LOG") 2>&1
GLOB=${SF12_GLOB:-runs/night/data/sf12-*.csv}; EPOCHS=${EPOCHS:-3000}; W1_REF=${W1_REF:-origin/p1/texel-w1}
step() { echo; echo "=== $1 ($(date '+%H:%M:%S'))"; }
git fetch -q origin
git show "$W1_REF:my_bot/bot.py" > runs/w2/w1_bot.py

step "1 parity of the W1 bot with the Texel trace"
python3 tools/tune.py --check runs/w2/w1_bot.py | tail -1

step "2 W2: warm start from W1, same lam / cap / holdout as W1"
CSVS=$(ls $GLOB 2>/dev/null || true)
[ -n "$CSVS" ] || { echo "no CSVs match $GLOB"; exit 1; }
python3 tools/tune.py $CSVS --lam 0.3 --init runs/w2/w1_bot.py --epochs "$EPOCHS" --max-change 40 | tail -5

step "3 W2 candidate + parity + selftest + evaluation pack re-fitted on W2 (tools/a1_train/post_w1.py)"
TUNE=$(ls -t runs/tune-*.py | head -1)
python3 tools/a1_train/post_w1.py --tune "$TUNE" --base runs/w2/w1_bot.py --oracle "${ORACLE:-0}" --out runs/w2

echo
echo "GATE for W2: both held-out MSE lines must fall AGAIN (vs W1's 0.032830 / 0.132076). Then test runs/w2/cand_w1.py"
echo "(= W2) vs W1: fixed-node [0,10] at 12.6k nodes, then timed [0,10] at 0.25 s + [-10,0] at 0.5 s + SF2300 paired."
echo "A1 orders round 5: DONE"
