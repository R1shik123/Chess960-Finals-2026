#!/bin/bash
# Run one bot container pinned to a free CPU of its own (--cpuset-cpus) instead of a CFS quota (--cpus=1).
# A1 margin diagnosis, 8 Dec: with --cpus=1 our single-threaded bot, alone in its container, uses all of its quota
# and the kernel throttles it (cpu.stat), at times for a whole 100 ms period. Pinned, it has exactly one CPU and no
# quota. A lock per CPU (flock, held for the container's lifetime) keeps two containers off the same CPU.
# YSL_NOISY=1 (A1 noisy-host check, the arena is a laptop): a busy loop shares that CPU, outside the container's
# cgroup, at nice 0, and exits by itself when this wrapper ends.
# usage: docker_pin.sh <docker run options...> IMAGE CMD...   (fastchess: cmd=bash args=tools/docker_pin.sh ...)
n=$(nproc)
for try in $(seq 1 2000); do
  for i in $(seq 0 $((n - 1))); do
    exec 9>"/tmp/ysl-cpu-$i.lock"
    if flock -n 9; then
      if [ -n "$YSL_NOISY" ]; then
        taskset -c "$i" sh -c 'p=$1; while kill -0 "$p" 2>/dev/null; do :; done' _ $$ &
        docker run --cpuset-cpus="$i" "$@"
        exit $?
      fi
      exec docker run --cpuset-cpus="$i" "$@"
    fi
    exec 9>&-
  done
  sleep 0.02
done
echo "docker_pin: no free CPU" >&2
exit 1
