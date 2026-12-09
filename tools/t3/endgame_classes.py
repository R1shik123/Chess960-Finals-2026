#!/usr/bin/env python3
"""T3 MEASURE (PROTOCOL step 1): is the eval calibrated in drawish endgame classes? Our own self-play, tuning starts.

    python tools/t3/endgame_classes.py                         # my_bot
    python tools/t3/endgame_classes.py --opt USE_OCB_SCALE=1 --opt OCB_SCALE=24

One position per game and class: the first one (ply >= 20, not in check) with |eval| >= --min (150). For each class:
games, the favoured side's actual score, the score sigmoid(K x |eval|) predicts (K = 0.00533, Texel round 1), draws.
An overconfident class scores well below its sigmoid."""
import argparse
import math
import sys
from collections import defaultdict
from pathlib import Path

import chess

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import load_bot, resolve_bot  # noqa: E402
from bench import apply_opts  # noqa: E402
from t3.archive import tuning_games  # noqa: E402

V = {2: 300, 3: 300, 4: 500, 5: 900}


def classes(board):
    c = {pt: (len(board.pieces(pt, True)), len(board.pieces(pt, False))) for pt in (1, 2, 3, 4, 5)}
    np_ = (sum(c[pt][0] for pt in V), sum(c[pt][1] for pt in V))
    out = []
    if c[3] == (1, 1) and (board.bishops & chess.BB_LIGHT_SQUARES).bit_count() == 1:
        if sum(c[2] + c[4] + c[5]) == 0:
            out.append("OCB only")
        elif c[2] == (0, 0) and c[4][0] == c[4][1] and c[5][0] == c[5][1]:
            out.append("OCB + equal R/Q")
    if c[1] == (0, 0) and any(np_):
        if not all(np_):
            out.append("pawnless, lone king")
        else:
            diff = abs(sum(V[pt] * c[pt][0] for pt in V) - sum(V[pt] * c[pt][1] for pt in V))
            out.append("pawnless, diff <= 300" if diff <= 300 else "pawnless, diff > 300")
    if c[4] == (1, 1) and not sum(c[2] + c[3] + c[5]):
        out.append("rook ending")
    if not any(np_) and sum(c[1]):
        out.append("pawn ending")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bot", default="my_bot")
    ap.add_argument("--opt", action="append", default=[], metavar="NAME=VALUE")
    ap.add_argument("--min", type=int, default=150)
    ap.add_argument("--k", type=float, default=0.00533)
    args = ap.parse_args()
    bot = load_bot(resolve_bot(args.bot))
    apply_opts(bot, args.opt)
    first = {}
    n_games = 0
    for key, game, result in tuning_games():
        n_games += 1
        board = game.board()
        for ply, move in enumerate(game.mainline_moves(), 1):
            board.push(move)
            if ply < 20 or board.is_check() or board.is_game_over():
                continue
            todo = [c for c in classes(board) if (c, key) not in first]
            if not todo:
                continue
            e = bot.evaluate(board)
            e = e if board.turn else -e
            if abs(e) >= args.min:
                for c in todo:
                    first[(c, key)] = (abs(e), result if e > 0 else 1 - result)
    agg = defaultdict(list)
    for (c, _), v in first.items():
        agg[c].append(v)
    sig = lambda x: 1 / (1 + math.exp(-args.k * x))
    print(f"tuning-start self-play games: {n_games}; one position per game and class, |eval| >= {args.min}")
    print(f"{'class':22s} {'games':>5s}  favoured score  sigmoid  draws  median|eval|")
    for c, v in sorted(agg.items()):
        act = sum(x[1] for x in v) / len(v)
        pred = sum(sig(x[0]) for x in v) / len(v)
        draws = sum(x[1] == 0.5 for x in v) / len(v)
        print(f"{c:22s} {len(v):5d}  {act:14.3f}  {pred:7.3f}  {draws:5.2f}  {sorted(x[0] for x in v)[len(v) // 2]:12d}")


if __name__ == "__main__":
    main()
