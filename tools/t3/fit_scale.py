#!/usr/bin/env python3
"""T3 FIT (PROTOCOL step 2, no games): fit an endgame scale factor on our own self-play, tuning starts only.

    python tools/t3/fit_scale.py --flag USE_OCB_SCALE --param OCB_SCALE --cls ocb

Positions: every ply >= 20 (not in check, game not over) of the class, from the tuning-start calib games
(tools/t3/archive.py). Label: the game result. Loss: Brier of sigmoid(K x eval) vs result, each GAME weighted
equally (long games don't dominate). K: fitted with the flag off on every 4th ply >= 20 of the same games.
Split (default --split start, P1-fix): exact duplicate games dropped, then by YslStart parity: even starts = fit
half (chooses the value), odd starts = validation half (only reported), so both games of a pair share a half.
--split index is the original 11:24 procedure (game index parity, duplicates kept), kept to reproduce that trial.
Also checks exact parity tools/features.py exact_eval == bot.evaluate on every class position at the chosen value."""
import argparse
import math
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import load_bot, resolve_bot  # noqa: E402
from features import SECTIONS, endgame_parameters, exact_eval, ocb_only, pawnless_small, threat_parameters  # noqa: E402
from t3.archive import tuning_games, unique_tuning_games  # noqa: E402
from tune import read_bot_weights  # noqa: E402

CLASSES = {"ocb": ocb_only, "pawnless": pawnless_small}


def brier(rows, k):
    """rows: (game, white eval, white result) -> game-weighted mean squared error."""
    per = defaultdict(list)
    for g, e, r in rows:
        per[g].append((1 / (1 + math.exp(-k * e)) - r) ** 2)
    return sum(sum(v) / len(v) for v in per.values()) / max(1, len(per))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bot", default="my_bot")
    ap.add_argument("--flag", default="USE_OCB_SCALE")
    ap.add_argument("--param", default="OCB_SCALE")
    ap.add_argument("--cls", default="ocb", choices=sorted(CLASSES))
    ap.add_argument("--grid", default="8,12,16,20,24,28,32,36,40,44,48,52,56,60,64")
    ap.add_argument("--split", default="start", choices=("start", "index"))
    args = ap.parse_args()
    bot = load_bot(resolve_bot(args.bot))
    member = CLASSES[args.cls]
    sample, cls = [], []
    games = (((key, key[1], game, result) for key, game, result in tuning_games()) if args.split == "index"
             else unique_tuning_games())
    for key, part, game, result in games:
        key = (key, part % 2)                 # the half travels with the game key
        board = game.board()
        for ply, move in enumerate(game.mainline_moves(), 1):
            board.push(move)
            if ply < 20 or board.is_check() or board.is_game_over():
                continue
            if member(board):
                cls.append((key, board.copy(stack=False), result))
            elif ply % 4 == 0:
                sample.append((key, board.copy(stack=False), result))
    setattr(bot, args.flag, False)
    white = lambda b: (lambda e: e if b.turn else -e)(bot.evaluate(b))
    base = [(key, white(b), r) for key, b, r in sample + cls]
    k = min((brier(base, kk / 1e5), kk / 1e5) for kk in range(300, 1001, 5))[1]
    print(f"positions: {len(cls)} in class '{args.cls}' from {len({x[0] for x in cls})} games; "
          f"{len(base)} for K; K = {k:.5f} (flag off)")
    unit = "starts" if args.split == "start" else "games"
    fit_name, val_name = f"fit (even {unit})", f"validation (odd {unit})"
    halves = {fit_name: [x for x in cls if x[0][1] == 0], val_name: [x for x in cls if x[0][1] == 1]}
    print(f"split by {args.split}; games per half: fit {len({x[0] for x in halves[fit_name]})}, "
          f"validation {len({x[0] for x in halves[val_name]})}")
    grid = [int(v) for v in args.grid.split(",")]
    table = {}
    setattr(bot, args.flag, True)
    for value in grid:
        setattr(bot, args.param, value)
        table[value] = {name: brier([(key, white(b), r) for key, b, r in rows], k) for name, rows in halves.items()}
    best = min(grid, key=lambda v: table[v][fit_name])
    print(f"{args.param:>10s}  " + "  ".join(f"{name:>22s}" for name in halves))
    for value in grid:
        mark = " <- chosen on the fit half" if value == best else (" (= flag off)" if value == 64 else "")
        print(f"{value:10d}  " + "  ".join(f"{table[value][name]:22.5f}" for name in halves) + mark)
    v_best, v_off = table[best][val_name], table[64][val_name]
    print(f"validation half: {v_best:.5f} at {best} vs {v_off:.5f} at 64 (off): "
          f"{'better' if v_best < v_off else 'NOT better'} by {v_off - v_best:+.5f}")
    setattr(bot, args.param, best)
    weights, threats, terms = read_bot_weights(bot), threat_parameters(bot), endgame_parameters(bot)
    bad = sum(exact_eval(b, weights, SECTIONS, threats, terms) != bot.evaluate(b) for _, b, _ in cls)
    print(f"parity at {args.param}={best}: features.exact_eval == bot.evaluate on {len(cls) - bad}/{len(cls)} class positions")


if __name__ == "__main__":
    main()
