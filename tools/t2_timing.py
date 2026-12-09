"""T2-speed S8f: paired move-time tails, base vs new, on the t2_game_nodes positions (tuning starts only).

    python tools/t2_timing.py ../t2-base ../t2-new [--starts 25] [--time 0.25] [--rounds 3]

Wall time of each get_move call (the board is copied before the clock starts), one imported bot per side, order
alternating per position. Local tooling (improver chat daf6), never submitted.
"""
import argparse
import statistics
import sys
import time
from pathlib import Path

import chess

ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
ap.add_argument("base")
ap.add_argument("new")
ap.add_argument("--starts", type=int, default=25)
ap.add_argument("--time", type=float, default=0.25)
ap.add_argument("--rounds", type=int, default=3)
ap.add_argument("--offset", type=int, default=0, help="skip this many tuning starts first")
args = ap.parse_args()
BASE, NEW = Path(args.base).resolve(), Path(args.new).resolve()
sys.path.insert(0, str(BASE / "tools"))
from _common import load_bot  # noqa: E402

starts = [line.split(" c0")[0].strip() for line in open(BASE / "tools/books/chess960_tune.epd") if line.strip()]
gen = load_bot(BASE / "my_bot/bot.py")
gen.NODE_LIMIT = 1000
positions = []
for fen in starts[args.offset:args.offset + args.starts]:
    b = chess.Board(fen + " 0 1", chess960=True)
    for ply in range(1, 41):
        if b.is_game_over():
            break
        b.push(gen.get_move(b, 30.0))
        if ply % 10 == 0:
            positions.append(b.copy())
bots = {"base": load_bot(BASE / "my_bot/bot.py"), "new": load_bot(NEW / "my_bot/bot.py")}
times = {"base": [], "new": []}
diffs = []
for r in range(args.rounds):
    for i, b in enumerate(positions):
        t = {}
        for name in (("base", "new") if (r + i) % 2 == 0 else ("new", "base")):
            board = b.copy()
            t0 = time.perf_counter()
            bots[name].get_move(board, args.time)
            t[name] = time.perf_counter() - t0
            times[name].append(t[name])
        diffs.append(t["new"] - t["base"])
for name, ts in times.items():
    q = statistics.quantiles(ts, n=100)
    print(f"{name}: {len(ts)} moves, p50 {q[49]:.4f} s, p90 {q[89]:.4f}, p99 {q[98]:.4f}, max {max(ts):.4f}, "
          f"over {args.time + 0.015:.3f} s: {sum(x > args.time + 0.015 for x in ts)}")
print(f"paired new - base: median {1000 * statistics.median(diffs):+.2f} ms, mean {1000 * statistics.mean(diffs):+.2f} ms")
