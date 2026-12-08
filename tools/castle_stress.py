"""Castling stress test (A1): Core's castling moves vs python-chess on every Chess960 start with the back ranks
cleared except kings and rooks, random enemy attackers dropped on the board, both colours to move.

  python tools/castle_stress.py [--per-start 16] [--seed 1]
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
    ap.add_argument("--per-start", type=int, default=16)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    bot = load_bot(str(Path(__file__).resolve().parents[1] / "my_bot" / "bot.py"))
    rng = random.Random(args.seed)
    positions = castles = bad = 0
    for start in range(960):
        for _ in range(args.per_start):
            b = chess.Board.from_chess960_pos(start)
            b.chess960 = True
            for sq in list(chess.SquareSet(chess.BB_RANK_1 | chess.BB_RANK_8)):
                p = b.piece_at(sq)
                if p and p.piece_type not in (chess.KING, chess.ROOK) and rng.random() < 0.8:
                    b.remove_piece_at(sq)
            for _ in range(rng.randrange(0, 4)):           # random attackers in the middle ranks
                sq = rng.randrange(16, 48)
                if b.piece_at(sq) is None:
                    b.set_piece_at(sq, chess.Piece(rng.choice((2, 3, 4, 5)), rng.choice((True, False))))
            b.turn = rng.choice((True, False))
            if not b.is_valid():
                continue
            positions += 1
            want = sorted(m.uci() for m in b.legal_moves if b.is_castling(m))
            c = bot.Core(b)
            got = sorted(bot._c_move(m).uci() for m in c.legal() if m >> 15 == 1)
            castles += len(want)
            if want != got:
                bad += 1
                if bad <= 10:
                    print("MISMATCH", b.fen(), want, got)
    print(f"{positions} positions, {castles} castling moves: {bad} mismatches")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
