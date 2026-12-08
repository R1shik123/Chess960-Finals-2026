"""Regressions for C1 (quiescence mode tags) and C2 (limits and draws), from the external review via A1.

  python tools/regress_c1c2.py [--bot my_bot/bot.py]

1. Ra8# (C1): a captures-only quiescence entry (stored at qply > 0) must not cut the qply-0 search, which also
   tries quiet checks: on 6k1/5ppp/8/8/8/8/8/R5K1 w the qply-0 quiescence finds the mate.
2. TT near the 200-ply limit (C2): an old score (-938) stored for a position must not be reused at ply 199 of the
   game, where every line ends in a draw.
3. Quiescence at the limit (C2): at game ply >= 200 or halfmove clock >= 100, _c_qs returns the draw score.
4. Quiescence stalemate (C2): the side to move has only a king and blocked pawns, no legal move, not in check:
   a draw, not the static eval.
5. Forced reply (C2): the reply search runs one game ply later (ROOT_PLY + 1) and ROOT_PLY is restored after.
"""

import argparse
import sys
from pathlib import Path

import chess

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import load_bot  # noqa: E402


def fresh(bot, fen, root_ply=None):
    b = chess.Board(fen, chess960=True)
    bot.TT[:] = [None] * bot.TT_SIZE
    bot.HARD, bot._CAP, bot._CHK, bot.NODES = float("inf"), 1 << 62, 0, 0
    bot._c_setup(b)
    if root_ply is not None:
        bot.ROOT_PLY = root_ply
    bot.PATH.clear()
    return b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bot", default=str(Path(__file__).resolve().parents[1] / "my_bot" / "bot.py"))
    args = ap.parse_args()
    bot = load_bot(args.bot)
    fails = 0

    def check(name, ok, detail):
        nonlocal fails
        fails += not ok
        print(f"  {'OK  ' if ok else 'FAIL'}  {name}: {detail}")

    # 1. Ra8#
    fresh(bot, "6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1")
    inf = bot.INF
    s1 = bot._c_qsearch(300, 400, 1, 1)           # captures only: stand-pat ~195 <= alpha, an upper bound stored
    s0 = bot._c_qsearch(300, 400, 1, 0)           # qply 0 tries quiet checks: Ra8# fails high
    check("Ra8# after a captures-only entry", s0 >= 400, f"qply-1 {s1}, qply-0 {s0} (window 300 / 400)")

    # 2. TT score near the 200-ply limit
    fen = "8/8/4k3/8/8/3K4/8/7R w - - 10 80"
    fresh(bot, fen, root_ply=198)
    key = bot.C.key
    bot.TT[key & bot.TT_MASK] = (key, 6, bot.EXACT, -938, 0, bot.GEN, None)
    s = bot._c_negamax(3, -inf, inf, 1, False)
    check("old TT score at game ply 199", abs(s) < 100, f"score {s} (a draw expected, -938 stored)")

    # 3. quiescence at the limit
    fresh(bot, "8/8/4k3/8/8/3K4/8/7R w - - 0 80", root_ply=200)
    s = bot._c_qsearch(-inf, inf, 0, 0)
    check("quiescence at game ply 200", abs(s) < 100, f"score {s}")
    fresh(bot, "8/8/4k3/8/8/3K4/8/7R w - - 100 80")
    s = bot._c_qsearch(-inf, inf, 0, 0)
    check("quiescence at halfmove 100", abs(s) < 100, f"score {s}")

    # 4. quiescence stalemate: Black king a8, own pawn a7 blocked by a6; White queen c7, king c1
    fen = "k7/p1Q5/P7/8/8/8/8/2K5 b - - 0 1"
    b = fresh(bot, fen)
    assert b.is_stalemate(), "test position must be stalemate"
    s = bot._c_qsearch(-inf, inf, 0, 0)
    check("quiescence stalemate", abs(s) < 100, f"score {s} (python-chess: stalemate)")

    # 5. forced reply runs at ROOT_PLY + 1
    seen = []
    orig = bot._iterate

    def spy(board, root_moves, result, max_depth):
        seen.append(bot.ROOT_PLY)
        return orig(board, root_moves, result, max_depth)

    bot._iterate = spy
    b = chess.Board("k7/8/8/8/8/8/1r6/K7 w - - 0 1", chess960=True)    # one legal move: Kxb2
    moves = list(b.legal_moves)
    ply0 = b.ply()
    bot.get_move(b, 0.1)
    bot._iterate = orig
    check("forced reply searched one ply later", len(moves) != 1 or (seen and seen[0] == ply0 + 1),
          f"legal moves {len(moves)}, ROOT_PLY in the reply search {seen[:1]}, game ply {ply0}")
    check("ROOT_PLY restored after it", bot.ROOT_PLY == ply0, f"ROOT_PLY {bot.ROOT_PLY}, game ply {ply0}")

    print(f"{fails} failures")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
