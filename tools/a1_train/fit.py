"""Residual fit of the structure features on top of the frozen current eval.
target = 0.5 x result + 0.5 x sigmoid(K x search score); K fitted on the current eval; holdout = games with gid % 10 == 0."""
import csv, math, importlib.util, numpy as np, chess
import features as F
spec = importlib.util.spec_from_file_location("bot", "./my_bot/bot.py"); bot = importlib.util.module_from_spec(spec); spec.loader.exec_module(bot)
rows, seen = [], set()
for r in csv.reader(open("runs/a1_train/labels.csv")):
    if r[1] not in seen: seen.add(r[1]); rows.append(r)
X, E, P, RES, S, G = [], [], [], [], [], []
for gid, fen, res, s in rows:
    b = chess.Board(fen, chess960=True); c = bot.Core(b)
    e = bot.evaluate(c); e = e if b.turn else -e                       # White's view (includes tempo)
    ph = min(24, len(b.pieces(2, 1)) + len(b.pieces(2, 0)) + len(b.pieces(3, 1)) + len(b.pieces(3, 0))
             + 2 * (len(b.pieces(4, 1)) + len(b.pieces(4, 0))) + 4 * (len(b.pieces(5, 1)) + len(b.pieces(5, 0))))
    X.append(F.features(F.bbs_of(b))); E.append(e); P.append(ph); RES.append(float(res)); S.append(float(s)); G.append(int(gid))
X, E, P, RES, S, G = map(np.array, (X, E, P, RES, S, G))
X = X.astype(float); sig = lambda z: 1 / (1 + np.exp(-z))
hold = G % 10 == 0; tr = ~hold
def fitK(score, y):
    best = None
    for K in np.linspace(0.002, 0.012, 101):
        m = np.mean((sig(K * score) - y) ** 2)
        if best is None or m < best[0]: best = (m, K)
    return best[1]
K = fitK(E[tr], RES[tr])
Y = 0.5 * RES + 0.5 * sig(K * np.clip(S, -3000, 3000))
mg_w = P / 24.0; eg_w = 1 - mg_w
A = np.hstack([X * mg_w[:, None], X * eg_w[:, None]])                 # 2 x NF columns
def loss(w, idx, y):
    z = K * (E[idx] + A[idx] @ w); p = sig(z); return np.mean((p - y[idx]) ** 2)
from scipy.optimize import minimize
lam = 2e-7
def fg(w):
    z = K * (E[tr] + A[tr] @ w); p = sig(z); d = p - Y[tr]
    f = np.mean(d ** 2) + lam * w @ w
    g = 2 * ((d * p * (1 - p) * K) @ A[tr]) / tr.sum() + 2 * lam * w
    return f, g
SC = 1e4                                                          # scale the loss so the optimiser doesn't stop early
res = minimize(lambda w: tuple(v * SC for v in fg(w)), np.zeros(A.shape[1]), jac=True, method="L-BFGS-B",
               bounds=[(-80, 80)] * A.shape[1], options={"ftol": 1e-15, "gtol": 1e-12, "maxiter": 2000})
w = res.x; print("optimizer:", res.message, "iterations", res.nit)
names = ["phalanx r2-3", "phalanx r4", "phalanx r5", "phalanx r6-7", "supported r2-3", "supported r4", "supported r5",
         "supported r6-7", "backward open", "backward closed", "bad bishop pawns", "rook on 7th", "queen on 7th",
         "knight outpost", "bishop outpost"]
print(f"positions {len(E)} (train {tr.sum()}, holdout {hold.sum()}), K {K:.5f}")
for nm, a, b in zip(names, w[:F.NF], w[F.NF:]): print(f"  {nm:<18} mg {a:6.1f}  eg {b:6.1f}   (mean |count| {np.mean(np.abs(X[:, names.index(nm)])):.2f})")
for lab, y in (("blended target", Y), ("game result only", RES)):
    b0, b1 = loss(np.zeros_like(w), hold, y), loss(w, hold, y)
    print(f"holdout MSE vs {lab}: {b0:.6f} -> {b1:.6f} ({100 * (b1 - b0) / b0:+.2f}%)")
np.save("runs/a1_train/w.npy", w)
