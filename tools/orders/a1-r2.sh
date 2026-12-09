#!/usr/bin/env bash
# A1 orders, round 2 (Wed 9 Dec 2026). Run AFTER a1-r1.sh step 4 (the Texel round) has written runs/tune-*.py:
#   bash tools/orders/a1-r2.sh
# Pre-tested by A1. Logs to runs/orders/a1-r2.log; stops at the first failure.
# Env: TUNE (default: newest runs/tune-*.py), ORACLE (paired oracle positions, default 1500), FIT_N (default all).
set -euo pipefail
mkdir -p runs/orders; LOG=runs/orders/a1-r2.log; exec > >(tee -a "$LOG") 2>&1
step() { echo; echo "=== $1 ($(date '+%H:%M:%S'))"; }
TUNE=${TUNE:-$(ls -t runs/tune-*.py 2>/dev/null | head -1 || true)}
[ -n "$TUNE" ] || { echo "no runs/tune-*.py: run tools/orders/a1-r1.sh (step 4) first"; exit 1; }
echo "weights: $TUNE"
git fetch -q origin

step "1 result-labelled positions for the residual re-fit (built once from the data branch)"
if [ ! -s runs/a1_train/positions.csv ]; then
  mkdir -p runs/a1_train/pgn
  for f in $(git ls-tree -r --name-only origin/data | grep '\.pgn'); do git show "origin/data:$f" > "runs/a1_train/pgn/$(echo "$f" | tr / _)"; done
  python3 tools/a1_train/extract.py
fi
wc -l runs/a1_train/positions.csv

step "2 post-W1 pipeline: candidate, parity, selftest, paired oracle, evaluation pack re-fitted on W1"
python3 tools/a1_train/post_w1.py --tune "$TUNE" --oracle "${ORACLE:-1500}" --fit-n "${FIT_N:-33079}" --out runs/w1

echo
echo "NEXT (farm): fixed-node screen [0,10] at 12.6k nodes: runs/w1/cand_w1.py vs main; if it passes, timed [0,10] at"
echo "0.25 s + [-10,0] at 0.5 s and the SF2300 paired check. Then runs/w1/pack_w1_on.py vs cand_w1 the same way."
echo "A1 orders round 2: DONE"
