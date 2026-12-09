#!/usr/bin/env bash
# A1 orders, round 1 (Wed 9 Dec 2026). ONE command for B1:  bash tools/orders/a1-r1.sh
# Pre-tested by A1 (Ubuntu, Python 3.12 + 3.11 release gates). Logs to runs/orders/a1-r1.log; stops at the first failure.
# Env: STOCKFISH (default: stockfish on PATH), SF12_GLOB (default runs/night/data/sf12-*.csv), EPOCHS (default 3000),
#      SKIP_MATE=1 to skip the 13-game mate test (~3 min).
set -euo pipefail
mkdir -p runs/orders; LOG=runs/orders/a1-r1.log; exec > >(tee -a "$LOG") 2>&1
SF=${STOCKFISH:-$(command -v stockfish || echo /usr/games/stockfish)}
GLOB=${SF12_GLOB:-runs/night/data/sf12-*.csv}; EPOCHS=${EPOCHS:-3000}
step() { echo; echo "=== $1 ($(date '+%H:%M:%S'))"; }
git fetch -q origin

step "1 A1 candidate branches: bench with switches OFF must be 89641"
for b in a1-mopup a1-evalpack a1-earlyq a1-c3b; do
  git show "origin/p1/$b:my_bot/bot.py" > "/tmp/a1_$b.py"
  out=$(python3 tools/bench.py --bot "/tmp/a1_$b.py" | tail -1); echo "$b: $out"
  case "$out" in *"89641 nodes"*) ;; *) echo "FAIL: $b bench changed with its switch off"; exit 1;; esac
done

step "2 A1 property tests (must print PASS)"
python3 tools/a1_train/qcheck_extra_test.py /tmp/a1_a1-c3b.py | tail -1
if [ "${SKIP_MATE:-0}" != 1 ]; then python3 tools/a1_train/mate_technique.py /tmp/a1_a1-mopup.py 12600 "$SF" --on | tail -1; fi

step "3 Texel parity: the tool's linear trace reproduces today's bot exactly"
python3 tools/tune.py --check my_bot/bot.py | tail -1

step "4 Texel round W1 on Stockfish labels (overnight Lane 2): all 813 W, warm start, 30% results"
CSVS=$(ls $GLOB 2>/dev/null || true)
[ -n "$CSVS" ] || { echo "no CSVs match $GLOB: label positions first (tools/sf_label.py extract + label --depth 12)"; exit 1; }
python3 tools/tune.py $CSVS --lam 0.3 --init my_bot/bot.py --epochs "$EPOCHS" --max-change 30 | tail -5
echo
echo "GATE for W1: 'holdout MSE a -> b' AND 'Holdout vs result MSE a -> b' must BOTH fall."
echo "Then build the W1 candidate from the printed runs/tune-*.py as in rounds 2B-5B, and run: oracle paired check"
echo "(tools/oracle.py score --vs-opt), fixed-node screen [0,10] at 12.6k nodes, timed [0,10] at 0.25 s + [-10,0] at 0.5 s,"
echo "SF2300 paired check. If it ships: README + docs/ENGINE.md disclose Stockfish-scored tuning (D1-055)."
echo
echo "A1 orders round 1: DONE"
