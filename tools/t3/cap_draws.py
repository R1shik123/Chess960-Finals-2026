#!/usr/bin/env python3
"""T3 diagnostic: 200-ply draws in our tuning-start self-play, by what was left at ply 199 (current eval).

    python tools/t3/cap_draws.py                 # calib self-play (tools/t3/archive.py)
    python tools/t3/cap_draws.py --sf            # diagnostics only: our archived games vs Stockfish levels, tuning starts

Never used for fitting or choosing."""
import argparse
import gzip
import subprocess
import sys
from collections import Counter
from pathlib import Path

import chess
import chess.pgn

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import load_bot, resolve_bot  # noqa: E402
from t3.archive import ARCHIVE, KIT, RESULT, starts, tuning_games  # noqa: E402

V = {1: 1, 2: 3, 3: 3, 4: 5, 5: 9}


def kind(board, ew):
    strong = ew >= 0
    nonpawn = {c: sum(len(board.pieces(pt, c)) for pt in (2, 3, 4, 5)) for c in (True, False)}
    pawns = {c: len(board.pieces(1, c)) for c in (True, False)}
    if abs(ew) < 150:
        return "level (|eval| < 150)"
    if not nonpawn[not strong] and not pawns[not strong]:
        return "lone king"
    if not pawns[strong]:
        return "strong side has no pawns"
    if board.bishops.bit_count() == 2 and not (board.knights | board.rooks | board.queens) \
            and (board.bishops & chess.BB_LIGHT_SQUARES).bit_count() == 1 and nonpawn[True] == nonpawn[False] == 1:
        return "OCB only"
    return "other, strong side has pawns"


def sf_games():
    tune = starts("starts_tune.txt")
    names = subprocess.run(["git", "ls-tree", "-r", "--name-only", "origin/data"], cwd=KIT, check=True,
                           capture_output=True, text=True).stdout.split()
    for name in names:
        if (name.startswith("games/sfgames/") or name.startswith("games/ladder/")) and name.endswith(".pgn.gz"):
            path = ARCHIVE / name.replace("/", "_")
            if not path.exists():
                path.write_bytes(subprocess.run(["git", "show", f"origin/data:{name}"], cwd=KIT, check=True,
                                                capture_output=True).stdout)
            with gzip.open(path, "rt", errors="replace") as fh:
                while (game := chess.pgn.read_game(fh)) is not None:
                    if int(game.headers.get("YslStart", "-1")) in tune:
                        yield path.name, game


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bot", default="my_bot")
    ap.add_argument("--sf", action="store_true")
    args = ap.parse_args()
    if args.sf:
        per = {}
        for name, game in sf_games():
            ours_white = "stockfish" not in game.headers.get("White", "").lower()
            score = RESULT[game.headers["Result"]]
            score = score if ours_white else 1 - score
            moves = list(game.mainline_moves())
            row = per.setdefault(name.split("_")[-1].split(".")[0], Counter())
            row["games"] += 1
            row["points"] += score
            if len(moves) >= 200 and game.headers["Result"] == "1/2-1/2":
                row["cap draws"] += 1
                board = game.board()
                for move in moves:
                    board.push(move)
                diff = sum(V[pt] * (len(board.pieces(pt, ours_white)) - len(board.pieces(pt, not ours_white))) for pt in V)
                row["cap draws, ours >= +3 material"] += diff >= 3
        for run, row in sorted(per.items()):
            print(f"{run:12s} games {row['games']:4d} score {row['points'] / row['games']:.3f} cap draws {row['cap draws']:3d}"
                  f" (ours >= +3 material: {row['cap draws, ours >= +3 material']})")
        return
    bot = load_bot(resolve_bot(args.bot))
    count, total = Counter(), 0
    for _, game, result in tuning_games():
        total += 1
        moves = list(game.mainline_moves())
        if result != 0.5 or len(moves) < 200:
            continue
        board = game.board()
        for move in moves[:199]:
            board.push(move)
        e = bot.evaluate(board)
        count[kind(board, e if board.turn else -e)] += 1
    print(f"tuning-start self-play games {total}; 200-ply draws {sum(count.values())}; by the position at ply 199:")
    for k, v in count.most_common():
        print(f"  {k:30s} {v:4d}")


if __name__ == "__main__":
    main()
