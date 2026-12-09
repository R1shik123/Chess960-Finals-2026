"""T2-speed S3b: nodes searched per timed move, base vs new, on positions from base self-play (tuning starts only).

    python tools/t2_game_nodes.py ../t2-base ../t2-new [--starts 25] [--time 0.25] [--rounds 3]

Positions: base plays itself from the first --starts starts of tools/books/chess960_tune.epd at NODE_LIMIT 1000;
the positions after plies 10 / 20 / 30 / 40 are kept with their move history. Then each position is given to
get_move at --time seconds, once per bot per round (one imported bot per side, order alternating per position).
Local tooling (improver chat daf6), never submitted.
"""
import argparse
import statistics
import sys
from pathlib import Path

import chess

ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
ap.add_argument("base")
ap.add_argument("new")
ap.add_argument("--starts", type=int, default=25)
ap.add_argument("--time", type=float, default=0.25)
ap.add_argument("--rounds", type=int, default=3)
args = ap.parse_args()
BASE, NEW = Path(args.base).resolve(), Path(args.new).resolve()
sys.path.insert(0, str(BASE / "tools"))
from _common import load_bot  # noqa: E402

starts = [line.split(" c0")[0].strip() for line in open(BASE / "tools/books/chess960_tune.epd") if line.strip()]
gen = load_bot(BASE / "my_bot/bot.py")
gen.NODE_LIMIT = 1000
positions = []
for fen in starts[:args.starts]:
    b = chess.Board(fen + " 0 1", chess960=True)
    for ply in range(1, 41):
        if b.is_game_over():
            break
        b.push(gen.get_move(b, 30.0))
        if ply % 10 == 0:
            positions.append(b.copy())
print(f"{len(positions)} positions from {args.starts} tuning starts", flush=True)
bots = {"base": load_bot(BASE / "my_bot/bot.py"), "new": load_bot(NEW / "my_bot/bot.py")}
all_ratios = []
for r in range(args.rounds):
    tot = {"base": 0, "new": 0}
    for i, b in enumerate(positions):
        n = {}
        for name in (("base", "new") if (r + i) % 2 == 0 else ("new", "base")):
            bots[name].get_move(b.copy(), args.time)
            n[name] = bots[name].LAST_INFO.get("nodes", 0)
            tot[name] += n[name]
        if n["base"]:
            all_ratios.append(n["new"] / n["base"])
    print(f"round {r + 1}: base {tot['base']} nodes, new {tot['new']} nodes, total ratio "
          f"{100 * (tot['new'] / tot['base'] - 1):+.2f}%", flush=True)
print(f"median per-position ratio over {len(all_ratios)} pairs: {100 * (statistics.median(all_ratios) - 1):+.2f}%")
