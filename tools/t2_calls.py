"""T2-speed: exact call counts of named bot functions during the depth-5 bench (counted after import, so the
time-limited import warm-up search is excluded; counts are deterministic).

    python tools/t2_calls.py evaluate _mobility Core.make Core.unmake Core.gen _c_see _c_order

Local tooling (improver chat daf6), never submitted.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import chess960_board, load_bot, resolve_bot  # noqa: E402
import bench  # noqa: E402

names = sys.argv[1:]
total = {n: 0 for n in names}
nodes = 0
for _, fen in bench.BENCH:
    bot = load_bot(resolve_bot("my_bot"))
    for n in names:
        owner = bot.Core if n.startswith("Core.") else bot
        attr = n.split(".")[-1]
        f = getattr(owner, attr)

        def counted(*a, _f=f, _n=n, **k):
            total[_n] += 1
            return _f(*a, **k)

        setattr(owner, attr, counted)
    nodes += bot.bench_search(chess960_board(fen), 5)[2]
print(f"bench depth 5: {nodes} nodes | " + " | ".join(f"{n} {total[n]}" for n in names))
