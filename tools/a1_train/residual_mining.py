"""Broad residual mining (A1 research 9 Dec): Stockfish 16 (20k nodes) minus our 1,500-node search, White's view, clipped
+-600, regressed on candidate evaluation features our bot lacks (White minus Black). Features with intervals excluding 0
are where our evaluation is systematically wrong AFTER our own search. Usage: residual_mining.py N"""
import csv, random, sys, os, importlib.util, numpy as np, chess, chess.engine
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("bot", "my_bot/bot.py"); B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
N = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
rows = list(csv.reader(open("runs/a1_train/positions.csv"))); random.Random(17).shuffle(rows); rows = rows[:N]
from feat_lib import side
names = None; X, Y = [], []
with chess.engine.SimpleEngine.popen_uci("/usr/games/stockfish") as sf:
    sf.configure({"Threads": 1, "Hash": 16})
    for gid, fen, r in rows:
        b = chess.Board(fen, chess960=True)
        if b.king(True) is None or b.king(False) is None: continue
        B.TT[:] = [None] * len(B.TT); B.NODE_LIMIT = 1500; B.get_move(b.copy(), 60.0)
        e = max(-3000, min(3000, B.LAST_INFO.get("score", 0))); e = e if b.turn else -e
        s = sf.analyse(b, chess.engine.Limit(nodes=20000))["score"].white().score(mate_score=3000)
        w, bl = side(b, True), side(b, False)
        names = list(w)
        X.append([w[k] - bl[k] for k in names]); Y.append(max(-600, min(600, s - e)))
X, Y = np.array(X, float), np.array(Y, float)
A = np.column_stack([X, np.ones(len(Y))]); coef, *_ = np.linalg.lstsq(A, Y, rcond=None)
rng = np.random.default_rng(5); boots = []
for _ in range(300):
    idx = rng.integers(0, len(Y), len(Y)); c, *_ = np.linalg.lstsq(A[idx], Y[idx], rcond=None); boots.append(c)
boots = np.array(boots); lo, hi = np.percentile(boots, 2.5, 0), np.percentile(boots, 97.5, 0)
r2 = 1 - np.var(Y - A @ coef) / np.var(Y)
print(f"positions {len(Y)}; residual SF - ours(1,500 nodes) sd {Y.std():.1f}; R^2 of all features {r2:.3f}")
for j, n in enumerate(names):
    print(f"  {n:<18} {coef[j]:+7.2f} cp/unit  95% CI [{lo[j]:+.2f}, {hi[j]:+.2f}]{'  *' if lo[j] > 0 or hi[j] < 0 else ''}   nonzero {int((X[:, j] != 0).sum())}")
