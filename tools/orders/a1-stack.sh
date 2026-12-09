#!/usr/bin/env bash
# A1 stack builder (Thursday freeze / finalist): one command assembles a candidate stack in a separate worktree,
# runs every gate and packages the ZIP with hashes. Pre-tested by A1. Never touches your checkout.
#   bash tools/orders/a1-stack.sh NAME BASE [BRANCH ...] [-- NAME=VALUE ...]
#   e.g. bash tools/orders/a1-stack.sh s1 origin/main origin/p1/evasion-main origin/p1/a1-mopup -- USE_MOPUP2=True
# Env: SKIP_MATE=1, EQUIV_N (default 120), ALLOW_PAST_LIMIT_MS=N for an approved time push (release gate opt-in),
#      FINAL=1 for the submission build (template README = hard failure)
# Output: /tmp/stack-NAME (worktree, branch stack/NAME), runs/orders/stack-NAME.txt (gates + hashes), the ZIP path.
set -euo pipefail
NAME=$1; BASE=$2; shift 2
BRANCHES=(); SWITCHES=()
while [ $# -gt 0 ]; do [ "$1" = "--" ] && { shift; SWITCHES=("$@"); break; }; BRANCHES+=("$1"); shift; done
ROOT=$(git rev-parse --show-toplevel); WT=/tmp/stack-$NAME; REPORT=$ROOT/runs/orders/stack-$NAME.txt
mkdir -p "$ROOT/runs/orders"; exec > >(tee "$REPORT") 2>&1
PY=$(command -v python3.11 || echo /root/.local/bin/python3.11); [ -x "$PY" ] || PY=python3
SF=${STOCKFISH:-$(command -v stockfish || echo /usr/games/stockfish)}
COAUTHOR='Co-Authored-By: GPT-6.2 Sol <noreply@anthropic.com>'
git fetch -q origin
git worktree remove -f "$WT" 2>/dev/null || true; git branch -D "stack/$NAME" 2>/dev/null || true
git worktree add -q -b "stack/$NAME" "$WT" "$BASE"; cd "$WT"
for b in ${BRANCHES[@]+"${BRANCHES[@]}"}; do
  git -c user.name="stack" -c user.email="stack@local" merge -q --no-ff -m "Merge $b into stack/$NAME" -m "$COAUTHOR" "$b" || { echo "FAIL: merge conflict with $b"; exit 1; }
  echo "merged $b"
done
for s in ${SWITCHES[@]+"${SWITCHES[@]}"}; do
  k=${s%%=*}; v=${s#*=}
  if [ "${k#W:}" != "$k" ]; then          # W:KEY=VALUE edits an entry of the weight table W (e.g. W:TEMPO=14)
    python3 - "${k#W:}" "$v" << 'PYEOF' || { echo "FAIL: no weight ${k#W:}"; exit 1; }
import re, sys
key, val = sys.argv[1], sys.argv[2]
p = "my_bot/bot.py"; s = open(p).read()
s2, n = re.subn(rf"('{re.escape(key)}': )-?\d+(,)", rf"\g<1>{val}\g<2>", s, count=1)
if n != 1: sys.exit(1)
open(p, "w").write(s2)
PYEOF
    echo "weight $(grep -m1 "'${k#W:}': " my_bot/bot.py | xargs | cut -c1-40)"; continue
  fi
  grep -q "^$k = " my_bot/bot.py || { echo "FAIL: no switch $k"; exit 1; }
  python3 - "$k" "$v" << 'PYEOF'
import re, sys
k, v = sys.argv[1], sys.argv[2]
p = "my_bot/bot.py"; s = open(p).read()
s2 = re.sub(rf"^{k} = [^#\n]*?(\s*#|$)", lambda m: f"{k} = {v}" + (" " + m.group(1).lstrip() if m.group(1).strip() else ""), s, count=1, flags=re.M)
open(p, "w").write(s2)
PYEOF
  echo "switch $(grep -m1 "^$k = " my_bot/bot.py | cut -c1-60)"
done
if ! git diff --quiet; then
  git -c user.name="stack" -c user.email="stack@local" commit -qam "stack $NAME: ${BRANCHES[*]:-base only} | ${SWITCHES[*]:-no switches}" -m "$COAUTHOR"
fi
echo; echo "== gates"
echo "bench: $(python3 tools/bench.py | tail -1)"
st=$(python3 tools/bench.py --selftest | tail -1); echo "$st"; case "$st" in *"12/12"*) ;; *) echo "FAIL: selftest"; exit 1;; esac
if [ "${SKIP_MATE:-0}" != 1 ] && grep -q "^USE_MOPUP2 = True" my_bot/bot.py; then
  "$PY" "$ROOT/tools/a1_train/mate_technique.py" my_bot/bot.py 12600 "$SF" --policy 0.25
  "$PY" "$ROOT/tools/a1_train/mate_technique.py" my_bot/bot.py 29800 "$SF" --policy 0.5
fi
if grep -q "^USE_QCHECK_EXTRA = True" my_bot/bot.py; then python3 tools/a1_train/qcheck_extra_test.py my_bot/bot.py | tail -1; fi
rb=$("$PY" tools/release_build.py ${ALLOW_PAST_LIMIT_MS:+--allow-past-limit-ms $ALLOW_PAST_LIMIT_MS} 2>&1 | tail -1)
if [ "${rb#release build OK}" = "$rb" ]; then   # one retry: check_bot timing can WARN on a busy machine
  echo "release build retry after: $rb"; rb=$("$PY" tools/release_build.py ${ALLOW_PAST_LIMIT_MS:+--allow-past-limit-ms $ALLOW_PAST_LIMIT_MS} 2>&1 | tail -1)
fi
echo "$rb"; case "$rb" in "release build OK"*) ;; *) echo "FAIL: release build"; exit 1;; esac
size=$(wc -c < dist/bot.py); echo "release size $size bytes (budget 97000)"; [ "$size" -le 97000 ] || { echo "FAIL: size"; exit 1; }
"$PY" "$ROOT/tools/a1_train/release_equiv.py" my_bot/bot.py --release dist/bot.py --n "${EQUIV_N:-120}" --nodes 3000
# README gate: the kit keeps README.md for the judges; never ship the template (FINAL=1 makes it a hard failure)
if grep -q "<your team name>\|<name (roll number)>\|<roll number>\|<teammate name>" my_bot/README.md; then
  if [ "${FINAL:-0}" = 1 ]; then echo "FAIL: README.md still has template placeholders (FINAL build)"; exit 1; fi
  echo "WARN: README.md still has template placeholders (fine for test builds; FINAL=1 fails)"
else
  echo "README: no placeholders"
fi
mkdir -p /tmp/stack-$NAME-sub && cp dist/bot.py my_bot/README.md /tmp/stack-$NAME-sub/
rm -f submission.zip; "$PY" make_submission.py /tmp/stack-$NAME-sub > /tmp/stack-$NAME-sub.log 2>&1 || true
grep -q "PASSED" /tmp/stack-$NAME-sub.log && echo "make_submission: PASSED" || { tail -5 /tmp/stack-$NAME-sub.log; echo "FAIL: make_submission"; exit 1; }
mv submission.zip "$ROOT/runs/orders/stack-$NAME.zip"
echo; echo "== hashes"
echo "commit  $(git rev-parse HEAD)  (branch stack/$NAME in $WT)"
echo "source  $(sha256sum my_bot/bot.py | cut -c1-64)"
echo "release $(sha256sum dist/bot.py | cut -c1-64)"
echo "zip     $(sha256sum "$ROOT/runs/orders/stack-$NAME.zip" | cut -c1-64)  ($ROOT/runs/orders/stack-$NAME.zip)"
echo "STACK $NAME: ALL GATES PASSED"
