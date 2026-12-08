"""Paired comparison of two builds' games on the same colour-reversed starts (Codex review 9 Dec, item 4).

  python tools/paired_compare.py --a 'runs/farm/OLD/*/pgn-*/*.pgn' --b 'runs/farm/NEW/*/pgn-*/*.pgn' [--bot my_bot]

Games are joined by (start FEN, our colour). A "pair" is both colours of one start. For every start present in both
runs: our points per pair in A and in B (0-2), the per-pair change B - A, its mean, standard error and 95% interval
(paired, so opening difficulty cancels), and the openings that flipped from favourable (>= 1.5 of 2) to unfavourable
(<= 0.5) or back. Time forfeits are counted apart.
"""

import argparse
import glob
import math
import sys
from collections import defaultdict

import chess.pgn


def load(pattern, bot):
    games, forfeits = {}, 0
    for p in sorted(glob.glob(pattern)):
        with open(p) as fh:
            while (g := chess.pgn.read_game(fh)) is not None:
                w, b = g.headers.get("White", ""), g.headers.get("Black", "")
                if bot.lower() in w.lower():
                    ours = "w"
                elif bot.lower() in b.lower():
                    ours = "b"
                else:
                    continue
                res = g.headers.get("Result", "*")
                pts = {"1-0": 1.0, "0-1": 0.0, "1/2-1/2": 0.5}.get(res)
                if pts is None:
                    continue
                if ours == "b":
                    pts = 1 - pts
                if "time" in g.headers.get("Termination", ""):
                    forfeits += 1
                games[(g.headers.get("FEN", chess.STARTING_FEN), ours)] = pts
    return games, forfeits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", required=True, help="glob of the earlier build's PGNs")
    ap.add_argument("--b", required=True, help="glob of the later build's PGNs")
    ap.add_argument("--bot", default="my_bot")
    args = ap.parse_args()
    A, fa = load(args.a, args.bot)
    B, fb = load(args.b, args.bot)
    pairs = defaultdict(dict)
    for (fen, col), pts in A.items():
        pairs[fen].setdefault("A", {})[col] = pts
    for (fen, col), pts in B.items():
        pairs[fen].setdefault("B", {})[col] = pts
    full = {f: v for f, v in pairs.items() if len(v.get("A", {})) == 2 and len(v.get("B", {})) == 2}
    if not full:
        sys.exit("no start with both colours in both runs")
    d = [sum(v["B"].values()) - sum(v["A"].values()) for v in full.values()]
    n = len(d)
    mean = sum(d) / n
    sd = math.sqrt(sum((x - mean) ** 2 for x in d) / (n - 1)) if n > 1 else 0.0
    se = sd / math.sqrt(n)
    sa = sum(sum(v["A"].values()) for v in full.values()) / (2 * n)
    sb = sum(sum(v["B"].values()) for v in full.values()) / (2 * n)
    print(f"{n} complete pairs (both colours, both runs); score A {100 * sa:.1f}%, B {100 * sb:.1f}%")
    print(f"per-pair change B - A (points of 2): mean {mean:+.3f}, SE {se:.3f}, 95% interval "
          f"{mean - 1.96 * se:+.3f} .. {mean + 1.96 * se:+.3f}  (= {50 * mean:+.1f} % score points)")
    print(f"time forfeits in these files: A {fa}, B {fb}")
    flips = [(f, sum(v["A"].values()), sum(v["B"].values())) for f, v in full.items()]
    down = [x for x in flips if x[1] >= 1.5 and x[2] <= 0.5]
    up = [x for x in flips if x[1] <= 0.5 and x[2] >= 1.5]
    print(f"favourable -> unfavourable: {len(down)}; unfavourable -> favourable: {len(up)}")
    for f, a, b in down[:15]:
        print(f"  down {a:.1f} -> {b:.1f}  {f}")
    for f, a, b in up[:15]:
        print(f"  up   {a:.1f} -> {b:.1f}  {f}")


if __name__ == "__main__":
    sys.exit(main())
