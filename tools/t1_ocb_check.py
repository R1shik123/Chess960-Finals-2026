"""T1 check of T3's opposite-coloured-bishop scale (improver chat 7c3a, docs/workers/T1-safety.md P13).

  python tools/t1_ocb_check.py [--bot my_bot/bot.py] [--games 500] [--random 2000] [--seed 41]

Run it on a bot.py that has USE_OCB_SCALE (w/t3-ocb). Boards where T3's condition holds (one bishop each, on opposite
colours, nothing else but kings and pawns) come from (a) random playouts as tools/s3_parity.py plays them (a capture
40% of the time when one exists) and (b) random legal placements: both kings, the two bishops, 0-6 pawns each on
ranks 2-7. On every such board, with the switch on: evaluate(Core(board)) == evaluate(board) and evaluate(board) ==
evaluate(board.mirror()) (the bot's evaluation is side-to-move relative, as check_bot tests it); and it counts how
often the term changes the score (switch on vs off). Exit code 1 on any parity or mirror failure.
"""
import argparse
import random
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / "tools"))
sys.path.insert(0, str(KIT))

import chess  # noqa: E402
from _common import load_bot  # noqa: E402


def is_ocb(b):
    others = b.pawns | b.kings | b.bishops
    if b.occupied != others:
        return False
    wb, bb = b.bishops & b.occupied_co[chess.WHITE], b.bishops & b.occupied_co[chess.BLACK]
    return (chess.popcount(wb) == 1 and chess.popcount(bb) == 1
            and chess.popcount(b.bishops & chess.BB_LIGHT_SQUARES) == 1)


def playout_boards(rng, games):
    out = []
    for _ in range(games):
        b = chess.Board.from_chess960_pos(rng.randrange(960))
        b.chess960 = True
        for _ in range(rng.randrange(40, 220)):
            if b.is_game_over():
                break
            if is_ocb(b):
                out.append(b.copy(stack=False))
            moves = list(b.legal_moves)
            caps = [m for m in moves if b.is_capture(m)]
            b.push(rng.choice(caps if caps and rng.random() < 0.4 else moves))
    return out


def random_boards(rng, n):
    out = []
    light = [s for s in chess.SQUARES if chess.BB_SQUARES[s] & chess.BB_LIGHT_SQUARES]
    dark = [s for s in chess.SQUARES if not chess.BB_SQUARES[s] & chess.BB_LIGHT_SQUARES]
    while len(out) < n:
        b = chess.Board(None, chess960=True)
        wsq, bsq = (rng.choice(light), rng.choice(dark)) if rng.random() < 0.5 else (rng.choice(dark), rng.choice(light))
        squares = {wsq, bsq}
        b.set_piece_at(wsq, chess.Piece(chess.BISHOP, chess.WHITE))
        b.set_piece_at(bsq, chess.Piece(chess.BISHOP, chess.BLACK))
        for color in (chess.WHITE, chess.BLACK):
            k = rng.choice([s for s in chess.SQUARES if s not in squares])
            squares.add(k)
            b.set_piece_at(k, chess.Piece(chess.KING, color))
        for color in (chess.WHITE, chess.BLACK):
            for _ in range(rng.randrange(0, 7)):
                s = rng.choice([s for s in chess.SQUARES if s not in squares and 1 <= chess.square_rank(s) <= 6])
                squares.add(s)
                b.set_piece_at(s, chess.Piece(chess.PAWN, color))
        b.turn = rng.random() < 0.5
        if b.status() == chess.STATUS_VALID and not b.is_game_over() and is_ocb(b):
            out.append(b)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bot", default="my_bot/bot.py")
    ap.add_argument("--games", type=int, default=500)
    ap.add_argument("--random", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=41)
    a = ap.parse_args()
    bot = load_bot(str(KIT / a.bot) if not Path(a.bot).is_absolute() else a.bot)
    if not hasattr(bot, "USE_OCB_SCALE"):
        sys.exit("this bot has no USE_OCB_SCALE (use w/t3-ocb)")
    rng = random.Random(a.seed)
    sets = [("playouts", playout_boards(rng, a.games)), ("random", random_boards(rng, a.random))]
    bad = 0
    for name, boards in sets:
        fired = parity = mirror = 0
        for b in boards:
            bot.USE_OCB_SCALE = True
            on_board, on_core, on_mirror = bot.evaluate(b), bot.evaluate(bot.Core(b)), bot.evaluate(b.mirror())
            bot.USE_OCB_SCALE = False
            off = bot.evaluate(b)
            fired += on_board != off
            if on_core != on_board:
                parity += 1
                if parity <= 3:
                    print(f"PARITY {name}: {b.fen()} Core {on_core} vs board {on_board}")
            if on_mirror != on_board:
                mirror += 1
                if mirror <= 3:
                    print(f"MIRROR {name}: {b.fen()} {on_board} vs mirror {on_mirror}")
        bad += parity + mirror
        print(f"{name}: {len(boards)} OCB boards, term changed the score on {fired} "
              f"({100 * fired / max(1, len(boards)):.1f}%), Core/board mismatches {parity}, mirror mismatches {mirror}")
    bot.USE_OCB_SCALE = True
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
