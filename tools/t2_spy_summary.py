"""T2-speed: self and inclusive share per function from py-spy samples taken inside bench_search.

    pip install py-spy
    py-spy record -r 2000 -f raw -o spy.txt -- python tools/bench.py --quiet
    python tools/t2_spy_summary.py spy.txt [top]

cProfile is not usable for this: on Py 3.11 it attributed 0.67 s of 2.80 s and undercounted calls ~8x.
Local tooling (improver chat daf6), never submitted.
"""
import collections
import re
import sys

tot, self_fn, incl = 0, collections.Counter(), collections.Counter()
for line in open(sys.argv[1]):
    stack, n = line.rstrip().rsplit(" ", 1)
    if "bench_search" not in stack:
        continue
    frames = [re.sub(r" \(.*\)$", "", f) for f in stack.split(";")]
    tot += int(n)
    self_fn[frames[-1]] += int(n)
    for f in set(frames):
        incl[f] += int(n)
top = int(sys.argv[2]) if len(sys.argv) > 2 else 20
print(f"{tot} samples inside bench_search")
print("self: " + " | ".join(f"{f} {100 * k / tot:.1f}%" for f, k in self_fn.most_common(top)))
print("inclusive: " + " | ".join(f"{f} {100 * k / tot:.1f}%" for f, k in incl.most_common(top)))
