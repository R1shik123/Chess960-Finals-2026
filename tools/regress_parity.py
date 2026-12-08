"""Core vs python-chess parity on Chess960 edge cases (Codex plan, 9 Dec).

  python tools/regress_parity.py [--bot my_bot/bot.py] [--depth 3]

The referee's rules (python-chess legal moves) are the oracle. For every case position and a few Chess960 starts:
- a perft walk to --depth: at every node the Core legal-move set equals board.legal_moves, the incremental Zobrist
  key after make equals a fresh Core's key, and unmake restores the key;
- SEE: castling scores 0; Core SEE equals the python-chess see() on every capture;
- insufficient material: Core equals board.is_insufficient_material() (promoted same-colour bishops included).
Cases: stationary king, stationary rook, king/rook swap, horizontally pinned castling rook, castling through check,
same- and opposite-colour bishops. Exit code = number of failures.
"""

import argparse
import importlib.util
import sys
from pathlib import Path

import chess

CASES = {
    "stationary king (K g1, R h1: O-O keeps the king)": "4k3/8/8/8/8/8/8/6KR w H - 0 1",
    "stationary rook (K e1, R d1: O-O-O keeps the rook)": "4k3/8/8/8/8/8/8/3RK3 w D - 0 1",
    "king/rook swap (K f1, R g1)": "4k3/8/8/8/8/8/8/5KR1 w G - 0 1",
    "pinned castling rook (K d1, R c1, black r a1: O-O-O illegal)": "4k3/8/8/8/8/8/8/r1RK4 w C - 0 1",
    "castling through check (K b1, R a1... f-file attacked)": "4kr2/8/8/8/8/8/8/1K4R1 w G - 0 1",
    "swap with rook attacked only (K f1, R g1, black r g8)": "4k1r1/8/8/8/8/8/8/5KR1 w G - 0 1",
    "both sides, all rights": "rk4r1/pppppppp/8/8/8/8/PPPPPPPP/RK4R1 w GAga - 0 1",
    "black stationary king (k g8, r h8)": "6kr/8/8/8/8/8/8/4K3 b h - 0 1",
    "same-colour promoted bishops (a1, c1)": "4k3/8/8/8/8/8/8/B1B1K3 w - - 0 1",
    "opposite-colour bishops (a1, b1)": "4k3/8/8/8/8/8/8/BB2K3 w - - 0 1",
    "bishops both sides same colour": "2b1k3/8/8/8/8/8/8/2B1K3 w - - 0 1",
    "bishops both sides opposite colour": "1b2k3/8/8/8/8/8/8/2B1K3 w - - 0 1",
    "pinned SEE attacker": "4k3/4r3/8/8/4p3/3P4/4B3/4K3 w - - 0 1",
    "x-ray SEE battery": "3qk3/3r4/8/3p4/8/8/3R4/3QK3 w - - 0 1",
    "en passant": "4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 2",
}


def load_bot(path):
    spec = importlib.util.spec_from_file_location("bot_parity", path)
    bot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bot)
    return bot


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bot", default="my_bot/bot.py")
    ap.add_argument("--depth", type=int, default=3)
    ap.add_argument("--starts", type=int, default=8)
    args = ap.parse_args()
    bot = load_bot(args.bot)
    fails = []
    cases = dict(CASES)
    book = Path(__file__).resolve().parent / "books" / "chess960.epd"
    if book.exists():
        for i, line in enumerate(book.read_text().splitlines()[:: 960 // max(1, args.starts)][:args.starts]):
            cases[f"chess960 start {i}"] = " ".join(line.split()[:4]) + " 0 1"
    stats = {"nodes": 0, "see": 0}

    def walk(board, c, depth, name):
        stats["nodes"] += 1
        want = set(board.legal_moves)
        core = c.legal()
        got = {bot._c_move(m, True) for m in core}
        if got != want:
            fails.append(f"{name}: legal moves differ at {board.fen()}: missing {sorted(m.uci() for m in want - got)}"
                         f" extra {sorted(m.uci() for m in got - want)}")
            return
        if bot._c_insufficient(c) != board.is_insufficient_material():
            fails.append(f"{name}: insufficient material differs at {board.fen()}")
        for m in core:
            mv = bot._c_move(m, True)
            if m >> 15 == 1 and bot._c_see(c, m) != 0:
                fails.append(f"{name}: castling SEE {bot._c_see(c, m)} at {board.fen()} {mv.uci()}")
            if board.is_capture(mv) and not board.is_castling(mv):
                stats["see"] += 1
                a, b = bot._c_see(c, m), bot.see(board, mv)
                if a != b:
                    fails.append(f"{name}: SEE core {a} vs board {b} at {board.fen()} {mv.uci()}")
        if depth == 0:
            return
        for m in core:
            mv = bot._c_move(m, True)
            k0 = c.key
            c.make(m)
            board.push(mv)
            fresh = bot.Core(board).key
            if c.key != fresh:
                fails.append(f"{name}: incremental key differs after {mv.uci()} from {board.fen()}")
            walk(board, c, depth - 1, name)
            board.pop()
            c.unmake()
            if c.key != k0:
                fails.append(f"{name}: unmake did not restore the key after {mv.uci()} at {board.fen()}")

    for name, fen in cases.items():
        board = chess.Board(fen, chess960=True)
        n0 = len(fails)
        walk(board, bot.Core(board), args.depth, name)
        print(f"{'OK  ' if len(fails) == n0 else 'FAIL'} {name}", flush=True)
    for f in fails[:20]:
        print("  " + f)
    print(f"{len(fails)} failures; {stats['nodes']} nodes, {stats['see']} SEE comparisons, {len(cases)} positions")
    return min(len(fails), 100)


if __name__ == "__main__":
    sys.exit(main())
