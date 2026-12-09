"""T1 odd-position contract suite (improver chat 7c3a, docs/workers/T1-safety.md P3).

  python tools/t1_oddpos.py --bot dist/bot.py --time 0.25          # one pass (fresh import), one line per position
  python tools/t1_oddpos.py --validate-only                        # only check that every position is a legal board
  python tools/t1_oddpos.py --set guard --bot dist/bot.py --time 0.25   # P3b: the root draw guard on long histories

Every position goes through the bot's real get_move(board, time_limit) on a chess.Board built the way core/worker.py
builds it (chess960=True; the long-history boards carry their move stack). Per call: the answer is a chess.Move and
legal; the board's FEN, move stack and chess960 flag are unchanged; LAST_INFO has no error / fallback /
fast_fallback; wall time around get_move against the limit (check_bot's lines: WARN above the limit, FAIL above
limit + 40 ms). LAST_INFO and the time guard (_GUARD) are reset between positions, so each one starts like a new
game; the transposition table is kept (as within a game). Exit code 1 on any illegal answer, changed board,
error / fallback or a time above limit + 40 ms.
"""
import argparse
import random
import sys
import time
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / "tools"))
sys.path.insert(0, str(KIT))

import chess  # noqa: E402

FENS = [
    # en passant
    ("ep-pin-rank-w", "8/8/8/KPp4r/8/8/8/4k3 w - c6 0 2"),                 # bxc6 e.p. would expose Ka5: illegal
    ("ep-pin-rank-b", "4K3/8/8/8/kPp4R/8/8/8 b - b3 0 2"),                 # cxb3 e.p. would expose Ka4: illegal
    ("ep-pin-diag", "4k2b/8/8/3pP3/8/8/8/K7 w - d6 0 2"),                  # exd6 e.p. leaves the a1-h8 diagonal
    ("ep-answers-check", "4k3/8/8/3pP3/4K3/8/8/8 w - d6 0 2"),             # exd6 e.p. removes the checking pawn
    ("ep-disc-check", "4k3/8/8/3pP3/8/8/8/4RK2 w - d6 0 2"),               # exd6 e.p. uncovers Re1+
    ("ep-after-disc-check", "2k1qr1b/p2p1p2/4p2p/1P3Pp1/1P5P/3p1b2/NK1PPP2/BR2QR1B w k g6 0 15"),  # P2's case
    ("ep-square-no-pawn", "4k3/8/8/3p4/8/8/8/4K3 w - d6 0 2"),
    # Chess960 castling (Shredder-FEN rights: rook files)
    ("c960-kb1-both", "r5k1/8/8/8/8/8/8/RK5R w AH - 0 1"),
    ("c960-kg1-rh1", "6k1/8/8/8/8/8/8/R5KR w AH - 0 1"),                   # O-O leaves the king on g1
    ("c960-swap-f1g1", "k7/8/8/8/8/8/8/5KR1 w G - 0 1"),                  # O-O swaps king and rook
    ("c960-xray-illegal", "4k3/8/8/8/8/8/8/rRK5 w B - 0 1"),               # O-O-O uncovers Ra1 on Kc1: illegal
    ("c960-rook-path-attacked", "1r4k1/8/8/8/8/8/8/R5K1 w A - 0 1"),       # only the rook's path is attacked: legal
    ("castle-out-of-check", "4k3/8/8/8/8/8/4r3/R3K2R w AH - 0 1"),
    ("castle-into-check", "6k1/8/8/8/8/8/6r1/4K2R w H - 0 1"),
    ("c960-black-ooo", "r2k4/8/8/8/8/8/8/4K3 b a - 0 1"),
    ("xfen-kqkq-start0", "bbqnnrkr/pppppppp/8/8/8/8/PPPPPPPP/BBQNNRKR w KQkq - 0 1"),
    # promotions
    ("mass-promo-w", "nbrqqrbn/PPPPPPPP/8/8/8/k7/8/7K w - - 0 1"),
    ("mass-promo-b", "7k/8/K7/8/8/8/pppppppp/NBRQQRBN b - - 0 1"),
    ("promo-check", "3r3k/2P5/8/8/8/8/8/K7 w - - 0 1"),
    # mobility / material extremes
    ("max-mobility-218", "R6R/3Q4/1Q4Q1/4Q3/2Q4Q/Q4Q2/pp1Q4/kBNN1KB1 w - - 0 1"),
    ("queens-3v3", "k7/1q1q1q2/8/8/8/8/2Q1Q1Q1/7K w - - 0 1"),
    ("queens-3v3-b", "k7/1q1q1q2/8/8/8/8/2Q1Q1Q1/7K b - - 0 1"),
    # evasions and limits
    ("double-check", "4k3/8/8/8/8/5n2/8/4K2r w - - 0 1"),
    ("mate-at-halfmove-99", "7k/8/5K2/8/8/8/8/6Q1 w - - 99 120"),          # Qg7# on the 100th half-move
    ("fen-ply-198", "8/8/8/4k3/8/8/8/3QK3 w - - 0 100"),
    ("open-center-captures", "r1bqk2r/ppp2ppp/2n2n2/2bpp3/2BPP3/2N2N2/PPP2PPP/R1BQK2R w KQkq - 0 6"),
]


def walk(fen, plies, seed, zone=None):
    """A long reversible history: random quiet piece moves that never end the game, repeat a third time or
    leave a capture for the other side."""
    rng = random.Random(seed)
    b = chess.Board(fen, chess960=True)
    for _ in range(plies):
        ok = []
        for m in b.legal_moves:
            if b.is_capture(m) or b.piece_type_at(m.from_square) == chess.PAWN:
                continue
            if zone is not None and not zone(b.turn, m):
                continue
            b.push(m)
            if (not b.is_game_over() and not b.is_repetition(3) and b.halfmove_clock < 100
                    and not any(b.is_capture(x) for x in b.legal_moves)):   # keep the material: nothing hangs
                ok.append(m)
            b.pop()
        if not ok:
            raise RuntimeError(f"walk stuck at {b.fen()}")
        b.push(rng.choice(ok))
    return b


def boards():
    out = [(name, chess.Board(fen, chess960=True)) for name, fen in FENS]
    out.append(("castle-std-board", chess.Board("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1", chess960=False)))
    # KQ v K, ply 190, halfmove 96, many repeated positions: the root draw guard runs (score >= GUARD_SCORE)
    out.append(("kqk-long-history", walk("8/8/8/4k3/8/8/8/3QK3 w - - 0 48", 96, 31)))
    # locked pawns, rooks shuffle to halfmove 99 at ply 199: every quiet move hits both limits
    # (white pieces stay on ranks 1-3 and black on 7-8, so no pawn is ever attacked)
    zone = lambda white, m: chess.square_rank(m.to_square) <= 2 if white else chess.square_rank(m.to_square) >= 6
    out.append(("rooks-halfmove-99", walk("4k3/1r6/p1p1p1p1/P1P1P1P1/8/8/1R6/4K3 w - - 0 51", 99, 32, zone)))
    return out


def guard_boards():
    """P3b: KQ v K with long reversible histories where mate is still reachable, so the root draw guard
    (score >= GUARD_SCORE) runs after the deadline on top of the search."""
    return [("guard-kqk-ply150-hm40", walk("8/8/8/4k3/8/8/8/3QK3 w - - 0 56", 40, 41)),
            ("guard-kqk-ply170-hm70", walk("8/8/8/4k3/8/8/8/3QK3 w - - 0 51", 70, 42))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["main", "guard"], default="main", help="main: the 29 P3 boards; guard: P3b")
    ap.add_argument("--bot", default="dist/bot.py")
    ap.add_argument("--time", type=float, default=0.25)
    ap.add_argument("--validate-only", action="store_true")
    a = ap.parse_args()
    cases = boards() if a.set == "main" else guard_boards()
    bad_boards = [(n, b.fen(), b.status()) for n, b in cases if b.status() != chess.STATUS_VALID or b.is_game_over()]
    if a.validate_only or bad_boards:
        for n, fen, st in bad_boards:
            print(f"INVALID {n}: {fen} status={st!r}")
        print(f"{len(cases)} positions, {len(bad_boards)} invalid or finished")
        sys.exit(1 if bad_boards else 0)
    from _common import load_bot
    bot = load_bot(str(KIT / a.bot) if not Path(a.bot).is_absolute() else a.bot)
    limit = a.time
    fails = warns = 0
    worst = (0.0, "")
    for name, b in cases:
        bot.LAST_INFO.clear()
        bot._GUARD[0] = 0.0
        fen, stack, c960 = b.fen(), [m.uci() for m in b.move_stack], b.chess960
        t0 = time.perf_counter()
        try:
            mv = bot.get_move(b, limit)
            exc = None
        except Exception as e:          # the arena scores a crash as a loss
            mv, exc = None, f"{type(e).__name__}: {e}"
        dt = time.perf_counter() - t0
        problems = []
        if exc:
            problems.append("CRASH " + exc)
        elif not isinstance(mv, chess.Move) or mv not in b.legal_moves:
            problems.append(f"ILLEGAL {mv!r}")
        if b.fen() != fen or [m.uci() for m in b.move_stack] != stack or b.chess960 != c960:
            problems.append("BOARD CHANGED")
        flags = [k for k in ("error", "fallback", "fast_fallback") if k in bot.LAST_INFO]
        if flags:
            problems.append("LAST_INFO " + ",".join(f"{k}={bot.LAST_INFO[k]}" for k in flags))
        if dt > limit + 0.040:
            problems.append(f"TIME {dt:.3f} s > limit + 40 ms")
        level = "FAIL" if problems else ("WARN" if dt > limit else "OK")
        fails += level == "FAIL"
        warns += level == "WARN"
        if dt > worst[0]:
            worst = (dt, name)
        uci = mv.uci() if isinstance(mv, chess.Move) else mv
        print(f"{level:4} {name:24} {uci!s:7} {dt:.3f} s  depth {bot.LAST_INFO.get('depth')} "
              f"score {bot.LAST_INFO.get('score')} {' | '.join(problems)}")
    print(f"SUMMARY bot={a.bot} time={limit} positions={len(cases)} FAIL={fails} WARN(over limit)={warns} "
          f"worst={worst[0]:.3f} s ({worst[1]})")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
