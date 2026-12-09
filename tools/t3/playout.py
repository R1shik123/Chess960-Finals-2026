#!/usr/bin/env python3
"""T3 G4 (current-engine label check, no fitting): play out the first position of a class from each tuning-start
self-play game with today's engine on both sides, to the game's own 200-ply cap.

    python tools/t3/playout.py --cls ocb --out runs/t3/playout-ocb.jsonl --lo 0 --hi 20     # resumable chunks
    python tools/t3/playout.py --cls ocb --out runs/t3/playout-ocb.jsonl --report

Start: the first class position (ply >= 20, not in check) with |eval| >= --min (100), eval with the flag OFF.
Both sides: fresh imports of --bot, NODE_LIMIT --nodes (4,000) a move, the flag OFF (this measures results, not
the change). Draws as in the arena: 3-fold, 50 moves, insufficient material, stalemate, ply 200."""
import argparse
import json
import math
import sys
from pathlib import Path

import chess

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import load_bot, resolve_bot  # noqa: E402
from features import ocb_only, pawnless_small  # noqa: E402
from t3.archive import tuning_games  # noqa: E402

CLASSES = {"ocb": ocb_only, "pawnless": pawnless_small}


def starts(bot, member, minimum):
    out = []
    for key, game, result in tuning_games():
        board = game.board()
        for ply, move in enumerate(game.mainline_moves(), 1):
            board.push(move)
            if ply < 20 or board.is_check() or board.is_game_over() or not member(board):
                continue
            e = bot.evaluate(board)
            e = e if board.turn else -e
            if abs(e) >= minimum:
                out.append((key, board.copy(stack=True), ply, e, result))
                break
    return out


def play(path, board, ply, nodes):
    sides = [load_bot(path), load_bot(path)]
    for b in sides:
        b.NODE_LIMIT = nodes
    while ply < 200 and not board.is_game_over(claim_draw=True):
        bot = sides[0 if board.turn else 1]
        board.push(bot.get_move(board, 30.0))
        ply += 1
    if ply >= 200 and not board.is_checkmate():
        return 0.5, ply
    outcome = board.outcome(claim_draw=True)
    return (0.5 if outcome.winner is None else 1.0 if outcome.winner else 0.0), ply


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bot", default="my_bot")
    ap.add_argument("--cls", default="ocb", choices=sorted(CLASSES))
    ap.add_argument("--flag", default="USE_OCB_SCALE")
    ap.add_argument("--param", default="OCB_SCALE")
    ap.add_argument("--min", type=int, default=100)
    ap.add_argument("--nodes", type=int, default=4000)
    ap.add_argument("--k", type=float, default=0.00485)
    ap.add_argument("--out", default="runs/t3/playout-ocb.jsonl")
    ap.add_argument("--lo", type=int, default=0)
    ap.add_argument("--hi", type=int, default=10 ** 6)
    ap.add_argument("--report", action="store_true")
    args = ap.parse_args()
    path = resolve_bot(args.bot)
    bot = load_bot(path)
    setattr(bot, args.flag, False)
    todo = starts(bot, CLASSES[args.cls], args.min)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    old = [json.loads(line) for line in out.read_text().splitlines()] if out.exists() else []
    done = {r["key"] for r in old} | {r["fen"] for r in old}      # a start already played (or its twin) is skipped
    if not args.report:
        for i, (key, board, ply, e, result) in enumerate(todo):
            if not args.lo <= i < args.hi or repr(key) in done or board.fen() in done:
                continue
            done.add(board.fen())
            setattr(bot, args.flag, True)
            e_on = bot.evaluate(board)
            e_on = e_on if board.turn else -e_on
            setattr(bot, args.flag, False)
            score, end = play(path, board.copy(stack=True), ply, args.nodes)
            row = dict(key=repr(key), fen=board.fen(), ply=ply, end=end, eval_off=e, eval_on=e_on,
                       original=result, playout=score)
            with out.open("a") as fh:
                fh.write(json.dumps(row) + "\n")
            print(f"{i:3d} {key} ply {ply}->{end} eval off {e:+5d} on {e_on:+5d} original {result} playout {score}", flush=True)
    rows = [json.loads(line) for line in out.read_text().splitlines()] if out.exists() else []
    unique = {}
    for r in rows:                                 # identical start positions (paired games) count once
        unique.setdefault(r["fen"], r)
    rows = list(unique.values())
    setattr(bot, args.flag, True)                  # 'on' eval with the bot's CURRENT value, from the stored FEN
    for r in rows:
        b = chess.Board(r["fen"], chess960=True)
        e = bot.evaluate(b)
        r["eval_on"] = e if b.turn else -e
    setattr(bot, args.flag, False)
    if rows:
        sig = lambda x: 1 / (1 + math.exp(-args.k * x))
        fav = lambda r, s: s if r["eval_off"] > 0 else 1 - s
        n = len(rows)
        print(f"{n} unique of {len(todo)} start positions played out ({args.param} {getattr(bot, args.param)} for the on eval;  {args.nodes} nodes a move, flag off on both sides)")
        print(f"favoured side: playout score {sum(fav(r, r['playout']) for r in rows) / n:.3f} "
              f"(draws {sum(r['playout'] == 0.5 for r in rows) / n:.2f}); original games {sum(fav(r, r['original']) for r in rows) / n:.3f}; "
              f"sigmoid of its eval: off {sum(sig(abs(r['eval_off'])) for r in rows) / n:.3f}, "
              f"on {sum(sig(abs(r['eval_on'])) for r in rows) / n:.3f}")


if __name__ == "__main__":
    main()
