#!/usr/bin/env python3
"""T3 P1b: refit an endgame scale on labels from TODAY's engine (playouts), not on the archive's old game results.

    python tools/t3/relabel_fit.py play --lo 0 --hi 30          # resumable chunks -> runs/t3/relabel-ocb.jsonl
    python tools/t3/relabel_fit.py fit

Positions: deduped tuning-start archive games (tools/t3/archive.py), class positions at ply >= 20 with ply = 0 mod
--every (10), not in check, |eval| >= --min (50) with the flag off, at most --cap (3) per game.
Label: playout with today's engine on both sides (flag off), NODE_LIMIT --nodes (8,000), to the game's own 200-ply cap.
Fit: grid 8..64 step 4, game-weighted Brier, K --k (0.00480), argmin on even starts; odd starts only reported."""
import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import chess

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import load_bot, resolve_bot  # noqa: E402
from features import ocb_only, pawnless_small, _nopawn_scale  # noqa: E402
from t3.archive import unique_tuning_games  # noqa: E402
from t3.playout import play  # noqa: E402

CLASSES = {"ocb": ocb_only, "pawnless": pawnless_small}


def positions(bot, member, every, minimum, cap):
    out = []
    for key, start, game, result in unique_tuning_games():
        board, k = game.board(), 0
        for ply, move in enumerate(game.mainline_moves(), 1):
            board.push(move)
            if ply < 20 or ply % every or board.is_check() or board.is_game_over() or not member(board):
                continue
            if abs(bot.evaluate(board)) < minimum:
                continue
            out.append((key, start, ply, board.copy(stack=True)))
            k += 1
            if k >= cap:
                break
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=("play", "fit"))
    ap.add_argument("--bot", default="my_bot")
    ap.add_argument("--cls", default="ocb", choices=sorted(CLASSES) + ["nopawn"])
    ap.add_argument("--flag", default="USE_OCB_SCALE")
    ap.add_argument("--param", default="OCB_SCALE")
    ap.add_argument("--every", type=int, default=10)
    ap.add_argument("--min", type=int, default=50)
    ap.add_argument("--cap", type=int, default=3)
    ap.add_argument("--nodes", type=int, default=8000)
    ap.add_argument("--k", type=float, default=0.00480)
    ap.add_argument("--grid", default="8,12,16,20,24,28,32,36,40,44,48,52,56,60,64")
    ap.add_argument("--out", default="runs/t3/relabel-ocb.jsonl")
    ap.add_argument("--lo", type=int, default=0)
    ap.add_argument("--hi", type=int, default=10 ** 6)
    args = ap.parse_args()
    path = resolve_bot(args.bot)
    bot = load_bot(path)
    setattr(bot, args.flag, False)
    if args.cls == "nopawn":        # membership needs the sign of the (flag-off) score: white's view
        member = lambda b: _nopawn_scale(b, ("A8",), (None, None, {"nopawn": 1}),
                                         (lambda e: e if b.turn else -e)(bot.evaluate(b))) is not None
    else:
        member = CLASSES[args.cls]
    todo = positions(bot, member, args.every, args.min, args.cap)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(line) for line in out.read_text().splitlines()] if out.exists() else []
    if args.mode == "play":
        done = {(r["key"], r["ply"]) for r in rows}
        for i, (key, start, ply, board) in enumerate(todo):
            if not args.lo <= i < args.hi or (repr(key), ply) in done:
                continue
            score, end = play(path, board.copy(stack=True), ply, args.nodes)
            with out.open("a") as fh:
                fh.write(json.dumps(dict(key=repr(key), start=start, ply=ply, end=end, fen=board.fen(), playout=score)) + "\n")
            print(f"{i:3d} {key} start {start} ply {ply}->{end} playout {score}", flush=True)
        print(f"{len(todo)} positions in the set; {len(rows)} labelled before this run")
        return
    if len(rows) < len(todo):
        print(f"only {len(rows)} of {len(todo)} positions labelled: finish 'play' first")
    halves = {0: [], 1: []}
    for r in rows:
        halves[r["start"] % 2].append(r)
    sig = lambda x: 1 / (1 + math.exp(-args.k * x))

    def brier(rs):
        per = defaultdict(list)
        for r in rs:
            b = chess.Board(r["fen"], chess960=True)
            e = bot.evaluate(b)
            e = e if b.turn else -e
            per[r["key"]].append((sig(e) - r["playout"]) ** 2)
        return sum(sum(v) / len(v) for v in per.values()) / max(1, len(per))

    grid = [int(v) for v in args.grid.split(",")]
    table = {}
    setattr(bot, args.flag, True)
    for value in grid:
        setattr(bot, args.param, value)
        table[value] = (brier(halves[0]), brier(halves[1]))
    best = min(grid, key=lambda v: table[v][0])
    print(f"labelled {len(rows)} positions ({len({r['key'] for r in halves[0]})} fit games, "
          f"{len({r['key'] for r in halves[1]})} validation games); playout draws {sum(r['playout'] == 0.5 for r in rows) / max(1, len(rows)):.2f}")
    print(f"{args.param:>10s}  {'fit (even starts)':>18s}  {'validation (odd starts)':>24s}")
    for value in grid:
        mark = " <- chosen on the fit half" if value == best else (" (= flag off)" if value == 64 else "")
        print(f"{value:10d}  {table[value][0]:18.5f}  {table[value][1]:24.5f}{mark}")
    print(f"validation: {table[best][1]:.5f} at {best} vs {table[64][1]:.5f} at 64 (off): "
          f"{'better' if table[best][1] < table[64][1] else 'NOT better'} by {table[64][1] - table[best][1]:+.5f}")


if __name__ == "__main__":
    main()
