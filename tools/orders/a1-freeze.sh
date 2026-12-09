#!/usr/bin/env bash
# A1 freeze builder (Thursday freeze): builds every candidate in tools/orders/freeze_candidates.txt with the stack
# builder (all gates incl. the mate test unless SKIP_MATE=1) and writes the candidate table with hashes:
#   bash tools/orders/a1-freeze.sh [candidates file]     -> runs/orders/freeze-table.md   (pre-tested by A1)
# The SPRT columns are left for B1 to fill from the farm (opening pairs, score +/- per clock, time losses, decision).
set -uo pipefail
ROOT=$(git rev-parse --show-toplevel); CFG=${1:-$ROOT/tools/orders/freeze_candidates.txt}; OUT=$ROOT/runs/orders/freeze-table.md
mkdir -p "$ROOT/runs/orders"
{ echo "# Freeze candidates ($(date '+%a %d %b %H:%M %Z'))"; echo
  echo "| Candidate | Contents | Gates | Release bytes | Source sha256 | Release sha256 | ZIP sha256 | 0.25 s (pairs, Elo +/-) | 0.5 s | Time losses | Decision |"
  echo "|---|---|---|---|---|---|---|---|---|---|---|"; } > "$OUT"
while IFS='|' read -r name base branches switches envs; do
  name=$(echo "$name" | xargs); [ -z "$name" ] && continue; case "$name" in \#*) continue;; esac
  base=$(echo "$base" | xargs); branches=$(echo "$branches" | xargs); switches=$(echo "$switches" | xargs); envs=$(echo "${envs:-}" | xargs)
  echo "=== building $name"
  if [ -n "$switches" ]; then env $envs bash "$ROOT/tools/orders/a1-stack.sh" "$name" "$base" $branches -- $switches > /dev/null 2>&1
  else env $envs bash "$ROOT/tools/orders/a1-stack.sh" "$name" "$base" $branches > /dev/null 2>&1; fi
  rep="$ROOT/runs/orders/stack-$name.txt"
  gates=$(grep -q "ALL GATES PASSED" "$rep" && echo "PASSED" || echo "FAILED: $(grep -m1 'FAIL' "$rep" | cut -c1-60)")
  size=$(grep -o "release size [0-9]*" "$rep" | grep -o "[0-9]*$"); h() { awk -v k="$1" '$1 == k && $2 ~ /^[0-9a-f]+$/ && length($2) == 64 {print substr($2,1,12)}' "$rep"; }
  echo "| $name | $(echo "${branches:-base only} ${switches} ${envs}" | sed 's/origin\/p1\///g') | $gates | ${size:-?} | $(h source) | $(h release) | $(h zip) |  |  |  |  |" >> "$OUT"
  echo "    $gates"
done < "$CFG"
echo; cat "$OUT"
