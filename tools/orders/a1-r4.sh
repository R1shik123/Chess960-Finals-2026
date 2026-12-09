#!/usr/bin/env bash
# A1 orders, round 4 (Wed 9 Dec 2026): paired accuracy-oracle reads for Texel W1 and for the evaluation pack on W1,
# 4 chunks in parallel on the Mac (~15-20 min per comparison at 1,520 positions). Pre-tested by A1.
#   bash tools/orders/a1-r4.sh         (run when the Mac is NOT doing timing runs)   log: runs/orders/a1-r4.log
# Env: N (positions per comparison, default 1520, multiple of 4), NODES (default 12600)
set -euo pipefail
mkdir -p runs/orders; LOG=runs/orders/a1-r4.log; exec > >(tee -a "$LOG") 2>&1
N=${N:-1520}; NODES=${NODES:-12600}; Q=$((N / 4))
git fetch -q origin
git show origin/main:my_bot/bot.py > /tmp/a1_main.py
git show origin/p1/texel-w1:my_bot/bot.py > /tmp/a1_w1.py
git show origin/p1/a1-w1pack:my_bot/bot.py > /tmp/a1_w1pack.py
compare() {   # $1 = label, then the oracle_pair.py arguments
  local label=$1; shift; local pids=()
  for k in 0 1 2 3; do
    python3 tools/a1_train/oracle_pair.py "$@" --nodes "$NODES" --lo $((k * Q)) --hi $(((k + 1) * Q)) > "runs/orders/oracle_${label}_$k.jsonl" & pids+=($!)
  done
  wait "${pids[@]}"
  echo "$label: $(python3 tools/a1_train/oracle_pair.py --summary runs/orders/oracle_${label}_*.jsonl)"
}
compare main_vs_w1 --a /tmp/a1_main.py --b /tmp/a1_w1.py
compare w1_vs_w1pack --a /tmp/a1_w1pack.py --b /tmp/a1_w1pack.py --b-opt USE_SAFE_CHECKS=1 --b-opt USE_LOWMOB=1
echo "Read: negative = B better. The farm SPRT stays the judge; the oracle only flags a clear regression early."
echo "A1 orders round 4: DONE"
