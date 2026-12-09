"""T1 fault injection for get_move's Core fallback paths (improver chat 7c3a, docs/workers/T1-safety.md P8).

  python tools/t1_fault.py --bot dist/bot.py --time 0.25

The arena only reaches these paths after a Core bug, so normal games never test them. Each mode loads a fresh copy
of the bot and monkeypatches one fault, then calls the real get_move(board, time_limit) on 4 boards from
tools/t1_oddpos.py (needs that file, branch w/t1-oddpos):
  setup  _c_setup raises before any search      -> get_move re-searches on the referee's board with the time left
  late   the Core search raises once 60% of the limit has passed -> play the best legal move of the last iteration
  null   the Core answer is replaced by the null move (as a stale table move or hash collision would) -> same
Checks per call: a legal chess.Move, the board unchanged, LAST_INFO["fast_fallback"] set, wall time against the
limit (FAIL above limit + 40 ms, as check_bot). Exit code 1 on any failure. Self-contained: the boards are copies of
four tools/t1_oddpos.py boards (branch w/t1-oddpos), the long-history one rebuilt by the same seeded walk.
"""
import argparse
import sys
import time
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / "tools"))
sys.path.insert(0, str(KIT))

import chess  # noqa: E402
from _common import load_bot  # noqa: E402

import random  # noqa: E402


def walk(fen, plies, seed):
    """Same walk as tools/t1_oddpos.py: quiet piece moves that never end the game, repeat thrice or hang anything."""
    rng = random.Random(seed)
    b = chess.Board(fen, chess960=True)
    for _ in range(plies):
        ok = []
        for m in b.legal_moves:
            if b.is_capture(m) or b.piece_type_at(m.from_square) == chess.PAWN:
                continue
            b.push(m)
            if (not b.is_game_over() and not b.is_repetition(3) and b.halfmove_clock < 100
                    and not any(b.is_capture(x) for x in b.legal_moves)):
                ok.append(m)
            b.pop()
        b.push(rng.choice(ok))
    return b


def boards():
    return [("open-center-captures", chess.Board("r1bqk2r/ppp2ppp/2n2n2/2bpp3/2BPP3/2N2N2/PPP2PPP/R1BQK2R w KQkq - 0 6",
                                                 chess960=True)),
            ("c960-kb1-both", chess.Board("r5k1/8/8/8/8/8/8/RK5R w AH - 0 1", chess960=True)),
            ("ep-pin-rank-w", chess.Board("8/8/8/KPp4r/8/8/8/4k3 w - c6 0 2", chess960=True)),
            ("kqk-long-history", walk("8/8/8/4k3/8/8/8/3QK3 w - - 0 48", 96, 31))]


def inject(bot, mode, limit, t0):
    if mode == "setup":
        def broken_setup(board):
            raise RuntimeError("injected: _c_setup")
        bot._c_setup = broken_setup
    elif mode == "late":
        real = bot._c_negamax

        def late_negamax(*args, **kw):
            if time.perf_counter() - t0[0] > 0.6 * limit:
                raise RuntimeError("injected: Core search after 60% of the limit")
            return real(*args, **kw)
        bot._c_negamax = late_negamax
    elif mode == "null":
        real = bot._choose_move

        def null_answer(board, time_limit, start=None, core=False):
            move = real(board, time_limit, start, core)
            return chess.Move.null() if core else move
        bot._choose_move = null_answer


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bot", default="dist/bot.py")
    ap.add_argument("--time", type=float, default=0.25)
    a = ap.parse_args()
    path = str(KIT / a.bot) if not Path(a.bot).is_absolute() else a.bot
    limit = a.time
    cases = boards()
    fails = over = 0
    worst = 0.0
    for mode in ("setup", "late", "null"):
        bot = load_bot(path)
        t0 = [0.0]
        inject(bot, mode, limit, t0)
        for name, board in cases:
            b = board.copy()
            bot.LAST_INFO.clear()
            bot._GUARD[0] = 0.0
            fen, stack = b.fen(), [m.uci() for m in b.move_stack]
            t0[0] = time.perf_counter()
            try:
                mv, exc = bot.get_move(b, limit), None
            except Exception as e:
                mv, exc = None, f"{type(e).__name__}: {e}"
            dt = time.perf_counter() - t0[0]
            problems = []
            if exc:
                problems.append("CRASH " + exc)
            elif not isinstance(mv, chess.Move) or mv not in b.legal_moves:
                problems.append(f"ILLEGAL {mv!r}")
            if b.fen() != fen or [m.uci() for m in b.move_stack] != stack:
                problems.append("BOARD CHANGED")
            if not bot.LAST_INFO.get("fast_fallback"):
                problems.append("no fast_fallback flag (fault not reached?)")
            if dt > limit + 0.040:
                problems.append(f"TIME {dt:.3f} s > limit + 40 ms")
            fails += bool(problems)
            over += dt > limit
            worst = max(worst, dt)
            uci = mv.uci() if isinstance(mv, chess.Move) else mv
            print(f"{'FAIL' if problems else 'OK':4} {mode:5} {name:22} {uci!s:6} {dt:.3f} s  {' | '.join(problems)}")
    print(f"SUMMARY bot={a.bot} time={limit} calls={3 * len(cases)} FAIL={fails} over-limit={over} worst={worst:.3f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
