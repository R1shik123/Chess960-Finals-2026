"""Fast self-play screen (A1): LOCAL ONLY, to catch gross regressions (e.g. Texel W1, -86.8 on the farm) and crashes
before farm time; never an Elo claim (only timed farm SPRTs decide). Two bot files play paired games (each opening twice, colours swapped) at a fixed node
budget per move, to catch LARGE regressions cheaply before farm time (validated on Texel W1, which lost -86.8 on the
farm). Not a substitute for the timed SPRT: the error is about +-40 Elo at 80 games.
Usage: python tools/a1_train/selfplay_screen.py A.py B.py [--nodes 1500] [--lo 0 --hi 40] [--book tools/books/chess960_holdout.epd]
Prints one JSON line {"pairs", "a_points", "b_points", "games"} for chunk aggregation, then an Elo estimate for B vs A."""
import argparse, json, math, importlib.util, chess
ap = argparse.ArgumentParser(); ap.add_argument("a"); ap.add_argument("b")
ap.add_argument("--nodes", type=int, default=1500); ap.add_argument("--lo", type=int, default=0); ap.add_argument("--hi", type=int, default=40)
ap.add_argument("--book", default="tools/books/chess960_tune.epd")   # never holdout starts for choosing (IMPROVER rule 3); ap.add_argument("--summary", nargs="*")
a = ap.parse_args()
def elo(p): p = min(max(p, 1e-3), 1 - 1e-3); return -400 * math.log10(1 / p - 1)
if a.summary is not None:
    A = B = G = 0.0
    for f in a.summary:
        for line in open(f):
            if line.startswith("{"): d = json.loads(line); A += d["a_points"]; B += d["b_points"]; G += d["games"]
    p = B / G; se = math.sqrt(p * (1 - p) / G)
    print(f"B vs A over {int(G)} games: score {p:.3f} -> Elo {elo(p):+.0f} (95% {elo(p - 1.96 * se):+.0f} .. {elo(p + 1.96 * se):+.0f})"); raise SystemExit
def load(path, name):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
E = {"A": load(a.a, "eA"), "B": load(a.b, "eB")}
fens = [" ".join(l.split()[:4]) + " 0 1" for l in open(a.book) if l.strip()][a.lo:a.hi]
pts = {"A": 0.0, "B": 0.0}; games = 0
for fen in fens:
    for white in ("A", "B"):
        black = "B" if white == "A" else "A"; b = chess.Board(fen, chess960=True)
        for k in E.values():
            k.TT[:] = [None] * len(k.TT)
            for side in k.HISTORY:
                for rr in side: rr[:] = [0] * len(rr)
        while not b.is_game_over(claim_draw=True) and b.ply() < 200:
            M = E[white if b.turn == chess.WHITE else black]
            M.NODE_LIMIT = a.nodes; M.POLICY_CLOCK = 0.25; mv = M.get_move(b.copy(), 600.0); M.POLICY_CLOCK = None
            b.push(mv)
        res = b.result(claim_draw=True) if b.is_game_over(claim_draw=True) else "1/2-1/2"
        w = 1.0 if res == "1-0" else (0.0 if res == "0-1" else 0.5)
        pts[white] += w; pts[black] += 1 - w; games += 1
print(json.dumps({"pairs": len(fens), "a_points": pts["A"], "b_points": pts["B"], "games": games}))
