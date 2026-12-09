"""T2-speed A/B: alternate tools/bench.py runs in two checkouts; nodes/s per run, medians and paired ratios.

    git worktree add ../t2-base <base sha>; git worktree add ../t2-new <branch sha>
    python tools/t2_ab_bench.py ../t2-base ../t2-new --runs 5 [--depth 5]

Each run is a fresh `python tools/bench.py --quiet` process in that checkout, with this script's interpreter.
A pure speed change must print identical node counts. Local tooling (improver chat daf6), never submitted.
"""
import argparse
import re
import statistics
import subprocess
import sys

ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
ap.add_argument("base")
ap.add_argument("new")
ap.add_argument("--runs", type=int, default=5)
ap.add_argument("--depth", type=int, default=5)
ap.add_argument("--opt", action="append", default=[], help="NAME=VALUE passed to tools/bench.py --opt (both sides)")
args = ap.parse_args()


def bench(folder):
    opts = [x for o in args.opt for x in ("--opt", o)]
    out = subprocess.run([sys.executable, "tools/bench.py", "--quiet", "--depth", str(args.depth)] + opts, cwd=folder,
                         capture_output=True, text=True, check=True).stdout
    m = re.search(r"bench: (\d+) nodes, (\d+) nodes/s", out)
    return int(m.group(1)), int(m.group(2))


rows = []
for i in range(args.runs):
    (n0, s0), (n1, s1) = bench(args.base), bench(args.new)
    rows.append((s0, s1))
    print(f"run {i + 1}: base {s0} nodes/s ({n0} nodes) | new {s1} nodes/s ({n1} nodes)"
          + ("  NODE COUNTS DIFFER" if n0 != n1 else ""), flush=True)
b, n = [r[0] for r in rows], [r[1] for r in rows]
mb, mn = statistics.median(b), statistics.median(n)
print(f"base median {mb:.0f} (min {min(b)}, max {max(b)}) | new median {mn:.0f} (min {min(n)}, max {max(n)}) "
      f"| change {100 * (mn / mb - 1):+.2f}%")
print("paired ratios: " + " ".join(f"{100 * (y / x - 1):+.1f}%" for x, y in rows))
