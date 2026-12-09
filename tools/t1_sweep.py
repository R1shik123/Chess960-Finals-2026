"""T1 random-position sweep (improver chat 7c3a, docs/workers/T1-safety.md P11).

  python tools/t1_sweep.py --bot dist/bot.py --time 0.25 [--first 0 --count 600] [--seed 1101]

Board i comes from its own random playout: a TUNING start (tools/books/starts_tune.txt, never the holdout list), then
random legal moves (a capture 40% of the time when one exists, as tools/s3_parity.py), stopped at a random ply 10-180
and kept with its move history, built the way core/worker.py builds the board (chess960=True + pushed moves).
Each board goes through the bot's real get_move(board, time_limit). Checks: a legal chess.Move; FEN, move stack and
chess960 flag unchanged; no "error" / "fallback" / "fast_fallback" in LAST_INFO (the error text is printed, because
the safety wrapper otherwise hides a search exception); wall time against the limit (FAIL above limit + 40 ms).
LAST_INFO and the time guard are reset per board. Prints only problems and over-limit moves, then a summary.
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
from _common import load_bot  # noqa: E402


def make_boards(seed, n):
    starts = [int(x) for x in (KIT / "tools" / "books" / "starts_tune.txt").read_text().split()]
    out = []
    for i in range(n):
        rng = random.Random(seed * 1000003 + i)
        while True:
            b = chess.Board.from_chess960_pos(rng.choice(starts))
            b.chess960 = True
            target = rng.randrange(10, 181)
            for _ in range(target):
                if b.is_game_over():
                    break
                moves = list(b.legal_moves)
                caps = [m for m in moves if b.is_capture(m)]
                b.push(rng.choice(caps if caps and rng.random() < 0.4 else moves))
            if not b.is_game_over():
                break
        out.append(b)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bot", default="dist/bot.py")
    ap.add_argument("--time", type=float, default=0.25)
    ap.add_argument("--seed", type=int, default=1101)
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--count", type=int, default=600)
    a = ap.parse_args()
    boards = make_boards(a.seed, a.first + a.count)[a.first:]
    bot = load_bot(str(KIT / a.bot) if not Path(a.bot).is_absolute() else a.bot)
    limit = a.time
    fails = over = 0
    worst = (0.0, -1)
    times = []
    for k, b in enumerate(boards):
        idx = a.first + k
        bot.LAST_INFO.clear()
        bot._GUARD[0] = 0.0
        fen, stack, c960 = b.fen(), [m.uci() for m in b.move_stack], b.chess960
        t0 = time.perf_counter()
        try:
            mv, exc = bot.get_move(b, limit), None
        except Exception as e:
            mv, exc = None, f"{type(e).__name__}: {e}"
        dt = time.perf_counter() - t0
        times.append(dt)
        problems = []
        if exc:
            problems.append("CRASH " + exc)
        elif not isinstance(mv, chess.Move) or mv not in b.legal_moves:
            problems.append(f"ILLEGAL {mv!r}")
        if b.fen() != fen or [m.uci() for m in b.move_stack] != stack or b.chess960 != c960:
            problems.append("BOARD CHANGED")
        flags = [k2 for k2 in ("error", "fallback", "fast_fallback") if k2 in bot.LAST_INFO]
        if flags:
            problems.append("LAST_INFO " + ", ".join(f"{k2}={bot.LAST_INFO[k2]!r}" for k2 in flags))
        if dt > limit + 0.040:
            problems.append(f"TIME {dt:.3f} s")
        fails += bool(problems)
        over += dt > limit
        if dt > worst[0]:
            worst = (dt, idx)
        if problems or dt > limit:
            print(f"{'FAIL' if problems else 'OVER'} board {idx} ply {b.ply()} {fen} {dt:.3f} s {' | '.join(problems)}")
    times.sort()
    med = times[len(times) // 2]
    print(f"SUMMARY bot={a.bot} time={limit} seed={a.seed} boards={a.first}..{a.first + len(boards) - 1} FAIL={fails} "
          f"over-limit={over} median={med:.3f} s worst={worst[0]:.3f} s (board {worst[1]})")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
