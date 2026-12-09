"""Post-Texel pipeline (A1): turn a fitted weight file (runs/tune-*.py from tools/tune.py) into tested candidates.
  1 cand_w1.py   = my_bot/bot.py with W replaced (tools/loop_round.replace_weights)
  2 parity       = tools/tune.py --check cand_w1.py must print 2000/2000
  3 selftest     = tools/bench.py --bot cand_w1.py --selftest
  4 oracle       = paired accuracy vs the base bot at 12.6k nodes on N oracle positions (mean win% loss difference)
  5 pack_w1_on.py = the evaluation pack (safe checks + low mobility) on top of W1, both weights RE-FITTED jointly by a
                   residual logistic fit on result-labelled positions with the W1 evaluation, switches ON
Usage: python tools/a1_train/post_w1.py --tune runs/tune-XXXX.py [--oracle 380] [--fit-n 33079] [--out runs/w1]"""
import argparse, csv, importlib.util, json, math, random, subprocess, sys
from pathlib import Path
import numpy as np, chess
KIT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KIT / "tools"))
from loop_round import replace_weights
ap = argparse.ArgumentParser()
ap.add_argument("--tune", required=True); ap.add_argument("--base", default=str(KIT / "my_bot/bot.py"))
ap.add_argument("--pack", default=None, help="evaluation-pack bot source (default: origin/p1/a1-evalpack)")
ap.add_argument("--oracle", type=int, default=380); ap.add_argument("--fit-n", type=int, default=33079)
ap.add_argument("--fit-csv", default=str(KIT / "runs/a1_train/positions.csv")); ap.add_argument("--out", default=str(KIT / "runs/w1"))
a = ap.parse_args()
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
weights = Path(a.tune).read_text(encoding="ascii").partition("=")[2].strip()
base_src = Path(a.base).read_text()
cand = out / "cand_w1.py"; cand.write_text(replace_weights(base_src, weights), encoding="utf-8", newline="\n")
def run(cmd):
    r = subprocess.run(cmd, cwd=KIT, capture_output=True, text=True); return (r.stdout + r.stderr).strip().splitlines()[-1]
par = run([sys.executable, "tools/tune.py", "--check", str(cand)]); print("2 parity:", par)
if "2000/2000" not in par: sys.exit("FAIL: parity")
st = run([sys.executable, "tools/bench.py", "--bot", str(cand), "--selftest"]); print("3 selftest:", st)
if "12/12" not in st: sys.exit("FAIL: selftest")
def load(path, name, **o):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    for k, v in o.items(): setattr(m, k, v)
    return m
if a.oracle:
    A = load(a.base, "base"); C = load(str(cand), "cand")
    rows = [json.loads(l) for l in open(KIT / "tools/books/oracle.jsonl")]; random.Random(13).shuffle(rows); rows = rows[:a.oracle]
    d = []; bl = [0, 0]
    for r in rows:
        b = chess.Board(r["fen"], chess960=True); best = max(r["w"].values()); lo = []
        for M in (A, C):
            M.TT[:] = [None] * len(M.TT)
            for side in M.HISTORY:
                for rr in side: rr[:] = [0] * len(rr)
            M.NODE_LIMIT = 12600; M.POLICY_CLOCK = 0.25; mv = M.get_move(b.copy(), 600.0).uci(); M.POLICY_CLOCK = None
            lo.append(best - r["w"].get(mv, 0.0))
        d.append(lo[1] - lo[0]); bl[0] += lo[0] >= 30; bl[1] += lo[1] >= 30
    mean = sum(d) / len(d); sd = math.sqrt(sum((x - mean) ** 2 for x in d) / max(1, len(d) - 1))
    print(f"4 oracle ({len(d)} positions, 12.6k nodes): W1 - base = {mean:+.3f} win% per move, 95% CI +/-{1.96 * sd / math.sqrt(len(d)):.3f}; blunders base {bl[0]} / W1 {bl[1]}")
pack_src = Path(a.pack).read_text() if a.pack else subprocess.run(["git", "show", "origin/p1/a1-evalpack:my_bot/bot.py"], cwd=KIT, capture_output=True, text=True).stdout
packw = out / "pack_w1.py"; packw.write_text(replace_weights(pack_src, weights), encoding="utf-8", newline="\n")
P = load(str(packw), "packw1", SAFE_CHECK_MG=1, SAFE_CHECK_EG=0, LOWMOB_MG=1, LOWMOB_EG=1)
rows = list(csv.reader(open(a.fit_csv))); random.Random(2).shuffle(rows); rows = rows[:a.fit_n]
E, X, R, G = [], [], [], []
for gid, fen, r in rows:
    b = chess.Board(fen, chess960=True); w = 1 if b.turn else -1
    P.USE_SAFE_CHECKS = P.USE_LOWMOB = False; e0 = P.evaluate(b) * w
    P.USE_SAFE_CHECKS = True; f1 = P.evaluate(b) * w - e0; P.USE_SAFE_CHECKS = False
    P.USE_LOWMOB = True; f2 = P.evaluate(b) * w - e0; P.USE_LOWMOB = False
    E.append(e0); X.append([f1, f2]); R.append(float(r)); G.append(int(gid))
E, X, R = np.clip(np.array(E, float), -3000, 3000), np.array(X, float), np.array(R)
Ks = np.linspace(0.3, 3.0, 136); K = Ks[int(np.argmin([np.mean((R - 1 / (1 + np.exp(-k * E / 400))) ** 2) for k in Ks]))]
Xs = X * K / 400; off = K * E / 400; wv = np.zeros(2)
for _ in range(25):
    p = 1 / (1 + np.exp(-(off + Xs @ wv))); Wt = p * (1 - p) + 1e-9
    wv += np.linalg.solve(Xs.T @ (Xs * Wt[:, None]) + 1e-6 * np.eye(2), Xs.T @ (R - p))
sc, lm = int(round(max(0, wv[0]))), int(round(max(0, wv[1])))
on = packw.read_text().replace("USE_SAFE_CHECKS = False", "USE_SAFE_CHECKS = True", 1).replace("USE_LOWMOB = False", "USE_LOWMOB = True", 1)
import re
on = re.sub(r"^SAFE_CHECK_MG = \d+", f"SAFE_CHECK_MG = {sc}", on, count=1, flags=re.M)
on = re.sub(r"^LOWMOB_MG = \d+", f"LOWMOB_MG = {lm}", on, count=1, flags=re.M); on = re.sub(r"^LOWMOB_EG = \d+", f"LOWMOB_EG = {lm}", on, count=1, flags=re.M)
(out / "pack_w1_on.py").write_text(on, encoding="utf-8", newline="\n")
st2 = run([sys.executable, "tools/bench.py", "--bot", str(out / "pack_w1_on.py"), "--selftest"])
print(f"5 evaluation pack re-fitted on W1 ({len(R)} positions, K {K:.2f}): SAFE_CHECK_MG {sc}, LOWMOB {lm} -> {out / 'pack_w1_on.py'} | selftest: {st2}")
print("NEXT: fixed-node screen [0,10] at 12.6k nodes: cand_w1 vs base, then pack_w1_on vs cand_w1; timed SPRTs on passes")
