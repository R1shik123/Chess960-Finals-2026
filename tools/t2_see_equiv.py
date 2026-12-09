"""T2-speed S1 check (a): base vs new _c_see on every call reached in the searches (the tree follows the base).

    python tools/t2_see_equiv.py ../t2-base ../t2-new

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
    old_see, new_see = base._c_see, new._c_see

    def checked(c, m):
        a, b = old_see(c, m), new_see(c, m)
        stats["calls"] += 1
        if a != b:
            stats["mismatch"] += 1
            if stats["mismatch"] <= 5:
                print("MISMATCH", m, a, b)
        return a

    base._c_see = checked
    return base.bench_search(chess960_board(fen), depth)[2]


for depth in (5, 6):
    n0 = stats["calls"]
    nodes = sum(run(fen, depth) for _, fen in bench.BENCH)
    print(f"bench depth {depth}: {nodes} nodes, {stats['calls'] - n0} SEE calls compared")
starts = [line.split(" c0")[0].strip() for line in open(NEW / "tools/books/chess960_tune.epd") if line.strip()][:40]
n0 = stats["calls"]
nodes = sum(run(fen + " 0 1", 4) for fen in starts)
print(f"40 tuning starts depth 4: {nodes} nodes, {stats['calls'] - n0} SEE calls compared")
print(stats)
