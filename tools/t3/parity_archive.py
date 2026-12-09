#!/usr/bin/env python3
"""T3: exact parity features.exact_eval == bot.evaluate on real game positions (tune.py --check uses 2,000 random
playouts; this adds every --step-th ply of our tuning-start self-play games).

    python tools/t3/parity_archive.py --bot path/to/bot.py [--step 5]"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import load_bot, resolve_bot  # noqa: E402
from features import SECTIONS, endgame_parameters, exact_eval, threat_parameters  # noqa: E402
from t3.archive import unique_tuning_games  # noqa: E402
from tune import read_bot_weights  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bot", default="my_bot")
    ap.add_argument("--step", type=int, default=5)
    args = ap.parse_args()
    bot = load_bot(resolve_bot(args.bot))
    weights, threats, terms = read_bot_weights(bot), threat_parameters(bot), endgame_parameters(bot)
    n = bad = 0
    for _, _, game, _ in unique_tuning_games():
        board = game.board()
        for ply, move in enumerate(game.mainline_moves(), 1):
            board.push(move)
            if ply % args.step or board.is_game_over():
                continue
            n += 1
            expected, actual = exact_eval(board, weights, SECTIONS, threats, terms), bot.evaluate(board)
            if expected != actual:
                bad += 1
                if bad <= 3:
                    print(f"trace={expected} bot={actual} FEN={board.fen()}")
    print(f"{n - bad}/{n} archive positions matched {args.bot} (extras: {sorted(terms[2]) if len(terms) > 2 else []})")


if __name__ == "__main__":
    main()
