"""E4a: pick quiet training positions for the king-relative tables (A1 final plan).

  python tools/e4_select.py runs/night/data/pos-*.csv --out runs/e4/select.csv --count 200000

From our own Chess960 games: at most --per-game positions per game, spread over the game; quiet means the
side to move is not in check, the last move was not a capture or promotion, and |static eval - qsearch| <= 30.
Writes the columns tools/relabel.py needs (fen, result, score, game, ply); score is a placeholder that
relabel.py replaces with our own search at --nodes.
"""

import argparse
import csv
import glob
import random
import sys
from collections import defaultdict
from pathlib import Path

import chess

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import load_bot  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sources", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--count", type=int, default=200_000)
    ap.add_argument("--per-game", type=int, default=8)
    ap.add_argument("--margin", type=int, default=30)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    random.seed(args.seed)
    bot = load_bot(str(Path(__file__).resolve().parents[1] / "my_bot" / "bot.py"))
    bot.HARD = float("inf")
    bot._CAP = 1 << 62

    games = defaultdict(list)
    for pattern in args.sources:
        for f in glob.glob(pattern):
            with open(f) as fh:
                for row in csv.DictReader(fh):
                    games[row["game"]].append(row)
    keys = list(games)
    random.shuffle(keys)
    print(f"{len(keys)} games, {sum(len(v) for v in games.values())} positions", flush=True)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    kept = 0
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["fen", "result", "score", "game", "ply"])
        for g in keys:
            rows = games[g]
            random.shuffle(rows)
            took = 0
            for row in rows:
                if took >= args.per_game:
                    break
                try:
                    b = chess.Board(row["fen"], chess960=True)
                except ValueError:
                    continue
                if b.is_check() or b.is_game_over():
                    continue
                bot._build_rep(b)
                bot.NODES, bot._CHK = 0, 0
                static = bot.evaluate(b)
                try:
                    q = bot.qsearch(b, -bot.INF, bot.INF, 0)
                except bot.OutOfTime:
                    continue
                if abs(static - q) > args.margin:
                    continue
                w.writerow([row["fen"], row["result"], 0, g, row["ply"]])
                took += 1
                kept += 1
            if kept >= args.count:
                break
            if kept and kept % 20000 < took:
                print(f"{kept} kept", flush=True)
    print(f"kept {kept} positions -> {out}")


if __name__ == "__main__":
    main()
