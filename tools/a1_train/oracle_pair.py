"""Paired accuracy oracle (A1): two bots (or one bot with two option sets) pick a move at fixed nodes on the same
positions of tools/books/oracle.jsonl; loss = Stockfish's best win% - win% of the chosen move. Prints a JSON line with
the sums for chunk aggregation; with --summary FILES... aggregates chunk lines into mean +/- 95% CI.
Usage: python tools/a1_train/oracle_pair.py --a A.py --b B.py [--a-opt X=1] [--b-opt Y=1] [--nodes 12600] --lo 0 --hi 380
       python tools/a1_train/oracle_pair.py --summary runs/orders/oracle_*.jsonl"""
import argparse, json, math, random, sys, importlib.util, chess
ap = argparse.ArgumentParser(); ap.add_argument("--a"); ap.add_argument("--b")
ap.add_argument("--a-opt", action="append", default=[]); ap.add_argument("--b-opt", action="append", default=[])
ap.add_argument("--nodes", type=int, default=12600); ap.add_argument("--lo", type=int, default=0); ap.add_argument("--hi", type=int, default=380)
ap.add_argument("--summary", nargs="*")
a = ap.parse_args()
if a.summary is not None:
    n = s = ss = ba = bb = 0
    for f in a.summary:
        for line in open(f):
            if line.startswith("{"):
                d = json.loads(line); n += d["n"]; s += d["sum_diff"]; ss += d["sum_sq"]; ba += d["blA"]; bb += d["blB"]
    mean = s / n; sd = math.sqrt(max(0.0, ss / n - mean * mean))
    print(f"oracle B - A over {n} positions: {mean:+.3f} win% per move (95% CI +/-{1.96 * sd / math.sqrt(n):.3f}; negative = B better); blunders A {ba} / B {bb}")
    sys.exit(0)
def load(path, name, opts):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    for o in opts:
        k, v = o.split("="); old = getattr(m, k)
        setattr(m, k, (v.lower() in ("1", "true")) if type(old) is bool else type(old)(float(v)))
    return m
A = load(a.a, "a", a.a_opt); B = load(a.b, "b", a.b_opt)
rows = [json.loads(l) for l in open("tools/books/oracle.jsonl")]; random.Random(13).shuffle(rows); rows = rows[a.lo:a.hi]
diffs = []; blA = blB = 0
for r in rows:
    b = chess.Board(r["fen"], chess960=True); best = max(r["w"].values()); out = []
    for M in (A, B):
        M.TT[:] = [None] * len(M.TT)
        for side in M.HISTORY:
            for rr in side: rr[:] = [0] * len(rr)
        M.NODE_LIMIT = a.nodes; M.POLICY_CLOCK = 0.25 if a.nodes < 20000 else 0.5; mv = M.get_move(b.copy(), 600.0).uci(); M.POLICY_CLOCK = None
        out.append(best - r["w"].get(mv, 0.0))
    diffs.append(out[1] - out[0]); blA += out[0] >= 30; blB += out[1] >= 30
print(json.dumps({"n": len(diffs), "sum_diff": sum(diffs), "sum_sq": sum(d * d for d in diffs), "blA": blA, "blB": blB}))
