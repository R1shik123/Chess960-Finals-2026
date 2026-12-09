"""T2-speed S5 check (a): base vs new Core.pins / Core._castles / _c_check_geo on every call reached in the searches (the tree follows the base).

    python tools/t2_scan_equiv.py ../t2-base ../t2-new

Searches: bench positions at depth 5 and 6, then the first 40 starts of tools/books/chess960_tune.epd at depth 4
(tuning starts only, never holdout). Local tooling (improver chat daf6), never submitted.
"""
import sys
from pathlib import Path

BASE, NEW = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
sys.path.insert(0, str(NEW / "tools"))
from _common import chess960_board, load_bot  # noqa: E402
import bench  # noqa: E402

stats = {"calls": 0, "mismatch": 0}


def run(fen, depth):
    base, new = load_bot(BASE / "my_bot/bot.py"), load_bot(NEW / "my_bot/bot.py")
    old_pins, new_pins = base.Core.pins, new.Core.pins
    old_cas, new_cas = base.Core._castles, new.Core._castles
    old_geo, new_geo = base._c_check_geo, new._c_check_geo

    def same(a, b, what):
        stats["calls"] += 1
        stats[what] = stats.get(what, 0) + 1
        if a != b:
            stats["mismatch"] += 1
            if stats["mismatch"] <= 5:
                print("MISMATCH", what, a, b)

    def pins(self, side, k):
        a = old_pins(self, side, k)
        same(a, new_pins(self, side, k), "pins")
        return a

    def castles(self, ap, c, occ):
        a, b = [], []
        old_cas(self, a.append, c, occ)
        new_cas(self, b.append, c, occ)
        same(a, b, "castles")
        for m in a:
            ap(m)

    def geo(c):
        a = old_geo(c)
        same(a, new_geo(c), "geo")
        return a

    base.Core.pins, base.Core._castles, base._c_check_geo = pins, castles, geo
    return base.bench_search(chess960_board(fen), depth)[2]


for depth in (5, 6):
    n0 = stats["calls"]
    nodes = sum(run(fen, depth) for _, fen in bench.BENCH)
    print(f"bench depth {depth}: {nodes} nodes, {stats['calls'] - n0} pins/castles/geo calls compared")
starts = [line.split(" c0")[0].strip() for line in open(NEW / "tools/books/chess960_tune.epd") if line.strip()][:40]
n0 = stats["calls"]
nodes = sum(run(fen + " 0 1", 4) for fen in starts)
print(f"40 tuning starts depth 4: {nodes} nodes, {stats['calls'] - n0} pins/castles/geo calls compared")
print(stats)
