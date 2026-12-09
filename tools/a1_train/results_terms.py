"""Results-based residual fit (33k positions, game results) for the candidate features in feat_lib.side(), to cross-check
the Stockfish-teacher residual mining (A1, 9 Dec)."""
import csv, os, sys, random, importlib.util, numpy as np, chess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from feat_lib import side
spec = importlib.util.spec_from_file_location("bot", "my_bot/bot.py"); B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
rows = list(csv.reader(open("runs/a1_train/positions.csv")))
N = int(sys.argv[1]) if len(sys.argv) > 1 else len(rows)
random.Random(2).shuffle(rows); rows = rows[:N]
G, E, X, R = [], [], [], []; names = None
for gid, fen, r in rows:
    b = chess.Board(fen, chess960=True)
    if b.king(True) is None or b.king(False) is None: continue
    e = B.evaluate(b); e = e if b.turn else -e
    w, bl = side(b, True), side(b, False); names = list(w)
    X.append([w[k] - bl[k] for k in names]); G.append(int(gid)); E.append(e); R.append(float(r))
G, E, X, R = np.array(G), np.clip(np.array(E, float), -3000, 3000), np.array(X, float), np.array(R)
K = 1.95
def fit(idx):
    Xs = X[idx] * K / 400; off = K * E[idx] / 400; y = R[idx]; w = np.zeros(X.shape[1])
    for _ in range(25):
        p = 1 / (1 + np.exp(-(off + Xs @ w))); W = p * (1 - p) + 1e-9
        H = Xs.T @ (Xs * W[:, None]) + 1e-6 * np.eye(len(w)); w += np.linalg.solve(H, Xs.T @ (y - p))
    p = 1 / (1 + np.exp(-(off + Xs @ w))); return w, np.mean((y - p) ** 2)
w, mse = fit(np.arange(len(R))); base = np.mean((R - 1 / (1 + np.exp(-K * E / 400))) ** 2)
games = np.unique(G); byg = {g: np.where(G == g)[0] for g in games}; rng = random.Random(3)
boots = np.array([fit(np.concatenate([byg[rng.choice(games)] for _ in range(len(games))]))[0] for _ in range(80)])
lo, hi = np.percentile(boots, 2.5, 0), np.percentile(boots, 97.5, 0)
print(f"positions {len(R)}; prediction error {mse:.6f} vs {base:.6f} ({100*(mse/base-1):+.3f}%)")
for j, n in enumerate(names):
    print(f"  {n:<18} {w[j]:+7.1f} cp/unit  95% CI [{lo[j]:+.1f}, {hi[j]:+.1f}]{'  *' if lo[j] > 0 or hi[j] < 0 else ''}")
