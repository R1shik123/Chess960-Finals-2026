"""T2-speed S8e: crash / timing smoke games, new vs base, from tuning starts only. Never read as Elo.

    python tools/t2_smoke.py ../t2-base ../t2-new [--games 6] [--time 0.25] [--first 101] [--max-plies 120]

Fresh bot modules for every game (as the arena starts each game anew), colours swapped every game, starts
--first, --first+1, ... of tools/books/chess960_tune.epd (each played twice). Reports crashes, illegal moves,
moves over the limit and over limit + 10 ms, and the slowest move, per side. Local tooling (daf6), never submitted.
"""
import argparse
import sys
import time
from pathlib import Path

import chess

ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
ap.add_argument("base")
ap.add_argument("new")
ap.add_argument("--games", type=int, default=6)
ap.add_argument("--time", type=float, default=0.25)
ap.add_argument("--first", type=int, default=101)
ap.add_argument("--max-plies", type=int, default=120)
args = ap.parse_args()
paths = {"base": Path(args.base).resolve() / "my_bot/bot.py", "new": Path(args.new).resolve() / "my_bot/bot.py"}
sys.path.insert(0, str(Path(args.base).resolve() / "tools"))
from _common import load_bot  # noqa: E402

starts = [line.split(" c0")[0].strip() for line in open(Path(args.base) / "tools/books/chess960_tune.epd") if line.strip()]
stats = {k: {"moves": 0, "crash": 0, "illegal": 0, "over": 0, "over10": 0, "slowest": 0.0, "points": 0.0} for k in paths}
for g in range(args.games):
    fen = starts[args.first - 1 + g // 2]
    white = "new" if g % 2 == 0 else "base"
    side = {chess.WHITE: white, chess.BLACK: "base" if white == "new" else "new"}
    bots = {k: load_bot(p) for k, p in paths.items()}
    b = chess.Board(fen + " 0 1", chess960=True)
    result = None
    while not b.is_game_over(claim_draw=True) and b.ply() < args.max_plies:
        who = side[b.turn]
        t0 = time.perf_counter()
        try:
            mv = bots[who].get_move(b.copy(), args.time)
        except Exception as e:  # noqa: BLE001
            stats[who]["crash"] += 1
            print(f"game {g + 1}: {who} crashed: {e!r}")
            result = who
            break
        dt = time.perf_counter() - t0
        st = stats[who]
        st["moves"] += 1
        st["over"] += dt > args.time
        st["over10"] += dt > args.time + 0.010
        st["slowest"] = max(st["slowest"], dt)
        if mv not in b.legal_moves:
            st["illegal"] += 1
            print(f"game {g + 1}: {who} illegal move {mv}")
            result = who
            break
        b.push(mv)
    if result:
        stats["base" if result == "new" else "new"]["points"] += 1
    else:
        out = b.outcome(claim_draw=True)
        if out is None or out.winner is None:
            for k in stats:
                stats[k]["points"] += 0.5
        else:
            stats[side[out.winner]]["points"] += 1
    print(f"game {g + 1} ({white} white, start {args.first + g // 2}): {b.result(claim_draw=True)} after {b.ply()} plies",
          flush=True)
for k, st in stats.items():
    print(f"{k}: {st['moves']} moves, {st['crash']} crashes, {st['illegal']} illegal, {st['over']} over {args.time} s, "
          f"{st['over10']} over {args.time + 0.010:.3f} s, slowest {st['slowest']:.3f} s, points {st['points']} (not Elo)")
