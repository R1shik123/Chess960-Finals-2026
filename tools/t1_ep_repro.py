"""T1 (improver chat 7c3a) repro of the 3 Core.key mismatches from s3_parity.py --games 500 --seed 13 / 14.

  python tools/t1_ep_repro.py my_bot/bot.py        # main: 0/3 keys equal (bug)
  python tools/t1_ep_repro.py BOT.py               # any bot file, e.g. p1/buildA's: 3/3

Each case is a double pawn push that gives a DISCOVERED CHECK while an enemy pawn stands beside the pushed pawn. The
en passant capture cannot answer the check, so it is illegal: python-chess's has_legal_en_passant() is False and a
fresh Core's key carries no ep. The incremental Core (Core(before).make(push)) keeps the ep in its key, so the same
position has two keys (TT keying only: no repetition is possible right after a pawn push).
"""
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / "tools"))
sys.path.insert(0, str(KIT))
import chess  # noqa: E402
from _common import load_bot  # noqa: E402

CASES = [("2k1qr1b/p2p1pp1/4p2p/1P3P2/1P5P/3p1b2/NK1PPP2/BR2QR1B b k - 1 14", "g7g5"),   # seed 13, game 95
         ("r1rnb1n1/1kppp3/p7/5p1p/5P1p/2KP4/P1P1PNPP/5BNQ w - - 0 13", "g2g4"),         # seed 14, game 208
         ("4qnb1/1prppp1p/2n5/2k1P1p1/5P2/P5N1/KbP3PP/R1RN3B b - - 0 14", "f7f5")]       # seed 14, game 492


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else str(KIT / "my_bot" / "bot.py")
    bot = load_bot(path)
    ok = 0
    for before, uci in CASES:
        b = chess.Board(before, chess960=True)
        c = bot.Core(b)
        mv = chess.Move.from_uci(uci)
        c.make(bot._c_int(c, mv))
        b.push(mv)
        same = c.key == bot.Core(b).key
        ok += same
        print(f"  {uci}: check {b.is_check()}, ep {chess.square_name(b.ep_square)}, legal ep {b.has_legal_en_passant()}, "
              f"incremental key == fresh key: {same}")
    print(f"{path}: {ok}/{len(CASES)} keys equal")
    sys.exit(0 if ok == len(CASES) else 1)


if __name__ == "__main__":
    main()
