"""Quiescence cache semantics (Codex Build A): which stored entries may cut which quiescence searches.

  python tools/regress_qs_cache.py [--bot my_bot/bot.py]

Modes: a qply-0 search tries captures AND quiet checks ("checks"); a qply > 0 search tries captures only. A checks
search's value is >= the captures-only value of the same position (more moves to choose from), so:
  captures-only -> captures-only   any bound
  checks        -> checks          any bound
  captures-only -> checks          LOWER (and EXACT used as a lower bound) only: an upper bound there hid Ra8#
  checks        -> captures-only   any bound (Codex: the better-informed value; upper bounds are sound)
plus: mate scores keep their distance through the cache; a full-search entry (depth >= 1) is never overwritten by a
quiescence store and may cut either mode; the cache bug also shows through get_move (warm table), not only through
direct calls. Each case plants one entry and probes with a window that would be cut by it.
"""

import argparse
import sys
from pathlib import Path

import chess

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import load_bot  # noqa: E402

FEN = "6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1"       # Ra8# is a quiet check: only the checks mode can find it


PATH_MODE = ["core"]       # --path fallback: the python-chess quiescence (qsearch on a chess.Board)
BOARD = [None]


def setup(bot, fen=FEN):
    bot.TT[:] = [None] * bot.TT_SIZE
    bot.HARD, bot._CAP, bot._CHK, bot.NODES = float("inf"), 1 << 62, 0, 0
    b = chess.Board(fen, chess960=True)
    bot.PATH.clear()
    if PATH_MODE[0] == "fallback":
        bot._build_rep(b)
        BOARD[0] = b
        return bot.KEY(b)
    bot._c_setup(b)
    return bot.C.key


def qs(bot, alpha, beta, ply, qply):
    if PATH_MODE[0] == "fallback":
        return bot.qsearch(BOARD[0], alpha, beta, ply, qply)
    return bot._c_qsearch(alpha, beta, ply, qply)


def plant(bot, key, depth, flag, score, ply=1):
    bot.TT[key & bot.TT_MASK] = (key, depth, flag, bot.to_tt(score, ply), 0, bot.GEN, None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bot", default=str(Path(__file__).resolve().parents[1] / "my_bot" / "bot.py"))
    ap.add_argument("--path", choices=("core", "fallback"), default="core")
    args = ap.parse_args()
    PATH_MODE[0] = args.path
    bot = load_bot(args.bot)
    E, L, U = bot.EXACT, bot.LOWER, bot.UPPER
    # the captures-only depth tag, detected by behaviour (works on the minified release too; Codex review 9 Dec):
    # run a real captures-only search and read the depth its entry was stored with
    key = setup(bot)
    qs(bot, -bot.INF, bot.INF, 1, 1)
    e = bot.TT[key & bot.TT_MASK]
    co = e[1] if e is not None and e[0] == key else 0
    print(f"  captures-only entries are stored at depth {co} ({'mode tags' if co < 0 else 'no mode tags'})")
    fails = 0

    def case(name, want, got):
        nonlocal fails
        fails += want != got
        print(f"  {'OK  ' if want == got else 'FAIL'}  {name}: want {want}, got {got}")

    # seeded by a REAL captures-only search (window 300 / 400 stores its bound), then the checks search must mate
    key = setup(bot)
    qs(bot, 300, 400, 1, 1)
    case("real captures-only search, then checks search (Ra8#)", "mate", "mate" if qs(bot, 300, 400, 1, 0) >= 400 else "cut")
    # captures-only upper bound 300 planted; a checks search on (300, 400) must NOT stop at 300 (Ra8#)
    key = setup(bot); plant(bot, key, co, U, 300)
    case("captures-only UPPER -> checks (Ra8#)", "search", "cut" if qs(bot, 300, 400, 1, 0) == 300 else "search")
    key = setup(bot); plant(bot, key, co, L, 500)
    case("captures-only LOWER >= beta -> checks", "cut", "cut" if qs(bot, 300, 400, 1, 0) == 500 else "search")
    key = setup(bot); plant(bot, key, co, E, 450)
    case("captures-only EXACT >= beta -> checks (as a lower bound)", "cut",
         "cut" if qs(bot, 300, 400, 1, 0) == 450 else "search")
    key = setup(bot); plant(bot, key, co, E, 200)
    case("captures-only EXACT <= alpha -> checks (not as an upper bound)", "search",
         "cut" if qs(bot, 300, 400, 1, 0) == 200 else "search")
    key = setup(bot); plant(bot, key, co, U, 250)
    case("captures-only UPPER -> captures-only", "cut", "cut" if qs(bot, 300, 400, 1, 1) == 250 else "search")
    key = setup(bot); plant(bot, key, 0, U, 250)
    case("checks UPPER -> captures-only", "cut", "cut" if qs(bot, 300, 400, 1, 1) == 250 else "search")
    key = setup(bot); plant(bot, key, 0, L, 500)
    case("checks LOWER -> checks", "cut", "cut" if qs(bot, 300, 400, 1, 0) == 500 else "search")
    # reverse: a quiet-check mate cached EXACT (checks mode) must not be taken as an exact captures-only result
    # (a checks value is only an UPPER bound for the captures-only value of the same position)
    key = setup(bot); plant(bot, key, 0, E, bot.MATE - 3)
    got = qs(bot, -bot.INF, bot.INF, 1, 1)
    case("checks-mode EXACT mate -> captures-only (upper bound only)", "searched", "reused" if got == bot.MATE - 3 else "searched")
    # mate distance through the cache: stored at ply 3 as "mate in 5 plies from the root", probed at ply 1
    key = setup(bot); plant(bot, key, 0, E, bot.MATE - 5, ply=3)
    got = qs(bot, -bot.INF, bot.INF, 1, 0)
    case("mate score re-based to the probing ply", bot.MATE - 3, got)
    # a full-search entry occupies the slot: quiescence may use it and must not overwrite it
    key = setup(bot); plant(bot, key, 4, U, 250)
    r = qs(bot, 300, 400, 1, 0)
    case("full-search UPPER cuts a checks search", "cut", "cut" if r == 250 else "search")
    key = setup(bot); plant(bot, key, 4, L, -50)
    qs(bot, -bot.INF, bot.INF, 1, 1)
    case("full-search entry kept after a quiescence store", 4, bot.TT[key & bot.TT_MASK][1])
    # through get_move, warm table: plant the captures-only upper bound, then ask for a move
    if PATH_MODE[0] == "fallback":
        print(f"{fails} failures (fallback path: get_move case skipped, it runs Core)")
        return 1 if fails else 0
    b = chess.Board(FEN, chess960=True)
    key = setup(bot); plant(bot, key, co, U, 0)
    case("get_move with a warm captures-only entry finds Ra8#", "a1a8", bot.get_move(b, 0.3).uci())
    print(f"{fails} failures")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
