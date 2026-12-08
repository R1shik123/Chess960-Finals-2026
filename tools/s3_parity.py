"""S3 gates: the bot's Core against python-chess and the bot's own chess.Board code (A1 S3 plan, gate e).

  python tools/s3_parity.py [--games 400] [--seed 1] [--depth-positions 200 --depth 5]

Random Chess960 playouts. At every ply: Core's legal moves == python-chess's (as moves), evaluate(Core) ==
evaluate(board), Core's incremental key == a fresh Core's key, _c_see == see on every capture, _c_insufficient ==
board.is_insufficient_material(), _c_quiet_checks == the quiet checking moves; _c_setup(board) gives the same key
as a fresh Core and the right repetition keys. Then fixed-depth best moves, Core search vs the chess.Board search.
"""

import argparse
import random
import sys
from pathlib import Path

import chess

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import load_bot  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=400)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--depth-positions", type=int, default=200)
    ap.add_argument("--depth", type=int, default=5)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    bot = load_bot(str(Path(__file__).resolve().parents[1] / "my_bot" / "bot.py"))
    bot.HARD, bot._CAP = float("inf"), 1 << 62
    bad = plies = evals = sees = 0
    samples = []

    def fail(what, b, extra=""):
        nonlocal bad
        bad += 1
        if bad <= 20:
            print(f"MISMATCH {what}: {b.fen()} {extra}")

    for g in range(args.games):
        b = chess.Board.from_chess960_pos(rng.randrange(960))
        b.chess960 = True
        c = bot.Core(b)
        for ply in range(rng.randrange(40, 220)):
            if b.is_game_over():
                break
            plies += 1
            legal = sorted(m.uci() for m in b.legal_moves)
            mine = sorted(bot._c_move(m).uci() for m in c.legal())
            if legal != mine:
                fail("legal", b, f"{set(legal) ^ set(mine)}")
            fresh = bot.Core(b)
            if fresh.key != c.key or fresh.mg != c.mg or fresh.eg != c.eg or fresh.t != c.t or fresh.box != c.box:
                fail("incremental state", b)
            if bot.evaluate(c) != bot.evaluate(b):
                fail("evaluate", b, f"{bot.evaluate(c)} vs {bot.evaluate(b)}")
            evals += 1
            if bot._c_insufficient(c) != b.is_insufficient_material():
                fail("insufficient", b)
            for m in c.legal():
                mv = bot._c_move(m)
                if b.is_capture(mv):
                    sees += 1
                    if bot._c_see(c, m) != bot.see(b, mv):
                        fail("see", b, mv.uci())
            want = sorted(m.uci() for m in b.legal_moves if not b.is_capture(m) and not m.promotion
                          and not b.is_castling(m) and b.gives_check(m))
            got = sorted(bot._c_move(m).uci() for m in bot._c_quiet_checks(c) if m in c.legal())
            if want != got:
                fail("quiet checks", b, f"{set(want) ^ set(got)}")
            if ply % 17 == 5:
                bot._c_setup(b)
                if bot.C.key != c.key or bot.ROOT_PLY != b.ply():
                    fail("setup key / ply", b)
                n = min(b.halfmove_clock, len(b.move_stack))
                if len(bot.REP) > n:
                    fail("setup rep size", b)
            if rng.random() < 0.02 and len(samples) < args.depth_positions:
                samples.append(b.copy())
            # prefer captures sometimes so the games reach endgames
            moves = list(b.legal_moves)
            caps = [m for m in moves if b.is_capture(m)]
            mv = rng.choice(caps if caps and rng.random() < 0.4 else moves)
            m = bot._c_int(c, mv)
            if bot._c_move(m).uci() != mv.uci():
                fail("int move", b, mv.uci())
            b.push(mv)
            c.make(m)
        # unmake everything back to the start
        while c.stack:
            c.unmake()
        while b.move_stack:
            b.pop()
        if bot.Core(b).key != c.key or bot.Core(b).box != c.box:
            fail("unmake to start", b)
        if (g + 1) % 100 == 0:
            print(f"{g + 1} games, {plies} plies, {sees} captures, {bad} mismatches", flush=True)
    print(f"playouts: {plies} plies, {evals} evals, {sees} SEE captures: {bad} mismatches")

    same = 0
    for b in samples:
        bot.USE_CORE = True
        m1, s1, n1 = bot.bench_search(b, args.depth)
        bot.USE_CORE = False
        m2, s2, n2 = bot.bench_search(b, args.depth)
        bot.USE_CORE = True
        same += m1 == m2
    if samples:
        print(f"fixed depth {args.depth}: same best move on {same}/{len(samples)} = {100 * same / len(samples):.1f}%")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
