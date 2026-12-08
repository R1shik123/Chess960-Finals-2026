"""Game limits vs the quiescence cache (Codex review 9 Dec): the position key ignores the game counters, so a limit must
be decided before any TT use and never stored. Both cache orders, both limits, and a mate delivered on the boundary,
with real searches (no planted entries). Runs on the readable or the minified bot.

  python tools/regress_limit_cache.py [--bot dist/bot.py]
"""
import argparse, sys
from pathlib import Path
import chess
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import load_bot  # noqa: E402

BEFORE = "6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1"        # Ra8# available: quiescence (qply 0) finds the mate
HALF = "6k1/5ppp/8/8/8/8/8/R5K1 w - - 100 80"       # the same placement at the 100-halfmove limit: a draw
MATED = "R5k1/5ppp/8/8/8/8/8/6K1 b - - 100 80"      # Black is mated ON the boundary: the mate stands


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bot", default=str(Path(__file__).resolve().parents[1] / "my_bot" / "bot.py"))
    args = ap.parse_args()
    bot = load_bot(args.bot)
    fails = 0

    def search(fen, root_ply=None, fresh=False):
        if fresh:
            bot.TT[:] = [None] * bot.TT_SIZE
        bot.HARD, bot._CAP, bot._CHK, bot.NODES = float("inf"), 1 << 62, 0, 0
        bot._c_setup(chess.Board(fen, chess960=True))
        if root_ply is not None:
            bot.ROOT_PLY = root_ply
        bot.PATH.clear()
        return bot._c_qsearch(-bot.INF, bot.INF, 2, 0)

    def case(name, ok, got):
        nonlocal fails
        fails += not ok
        print(f"  {'OK  ' if ok else 'FAIL'}  {name}: {got}")

    mate = bot.MATE - 3
    # limit = 200 plies: ROOT_PLY 198 + search ply 2
    for label, lim in (("200-ply", (BEFORE, 198)), ("100-halfmove", (HALF, None))):
        a = search(BEFORE, fresh=True); b = search(*lim)
        case(f"{label}: normal first, then the limit", abs(b) < 100 and a == mate, f"normal {a}, limit {b}")
        b = search(*lim, fresh=True); a = search(BEFORE)
        case(f"{label}: limit first, then normal", abs(b) < 100 and a == mate, f"limit {b}, normal {a}")
    m = search(MATED, fresh=True)
    case("mate delivered on the boundary stands", m == 2 - bot.MATE, f"{m} (want {2 - bot.MATE})")
    m = search(MATED, root_ply=198, fresh=True)
    case("mate on the 200-ply boundary stands", m == 2 - bot.MATE, f"{m}")
    print(f"{fails} failures")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
