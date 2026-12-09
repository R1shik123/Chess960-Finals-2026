#!/usr/bin/env bash
# A1 finalist builder (Fri morning): build ONE candidate from tools/orders/freeze_candidates.txt with FINAL=1 (README
# gate, every release gate, mate test), plus any extra switches for items that reached H1 overnight.
#   bash tools/orders/a1-finalist.sh NAME [NAME=VALUE ...]   e.g. bash tools/orders/a1-finalist.sh m3-spd-cb W:TEMPO=14
#   (module switches as NAME=VALUE; weight-table entries as W:KEY=VALUE, e.g. W:TEMPO=14)
# Prints the stack report (hashes, ZIP path). Pre-tested by A1.
set -uo pipefail
ROOT=$(git rev-parse --show-toplevel); NAME=$1; shift; EXTRA=("$@")
line=$(grep -v "^#" "$ROOT/tools/orders/freeze_candidates.txt" | awk -F'|' -v n="$NAME" '{c=$1; gsub(/ /,"",c); if (c==n) print}')
[ -n "$line" ] || { echo "no candidate '$NAME' in freeze_candidates.txt"; exit 1; }
base=$(echo "$line" | cut -d'|' -f2 | xargs); branches=$(echo "$line" | cut -d'|' -f3 | xargs)
switches=$(echo "$line" | cut -d'|' -f4 | xargs); envs=$(echo "$line" | cut -d'|' -f5 | xargs)
all="$switches ${EXTRA[*]:-}"; all=$(echo "$all" | xargs)
tag="fin-$NAME"; [ ${#EXTRA[@]} -gt 0 ] && tag="$tag-x"
echo "finalist $NAME: base $base | branches ${branches:-none} | switches ${all:-none} ${envs:+| env $envs}"
if [ -n "$all" ]; then env FINAL=1 $envs bash "$ROOT/tools/orders/a1-stack.sh" "$tag" "$base" $branches -- $all
else env FINAL=1 $envs bash "$ROOT/tools/orders/a1-stack.sh" "$tag" "$base" $branches; fi
