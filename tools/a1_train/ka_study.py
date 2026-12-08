"""King-attack calibration study (A1, research loop 9 Dec): does the A5 king-attack term (units^2/4, cap 500, needs >= 2
attackers) predict game results as strongly as the evaluation assumes? Residual logistic fit on result labels:
    P(white scores) = sigmoid(K/400 * (E + a*KAq + b*KAnq + c*KAover))
E = current evaluate() from White's view; KAq / KAnq = the king-attack contribution (phase-scaled, as in evaluate) of
attackers that still have / no longer have a queen; KAover = the part of each side's attack above 250 (a lower cap).
a = b = c = 0 means the current weights are calibrated; b ~ -1 means queenless attack has no predictive value; c < 0
favours a lower cap. Bootstrap by game for 95% intervals."""
import csv, importlib.util, math, random, sys, numpy as np, chess
spec = importlib.util.spec_from_file_location("bot", "my_bot/bot.py"); B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
FA, FH, FULL = B._FILE_A, B._FILE_H, B._FULL
rows = list(csv.reader(open("runs/a1_train/positions.csv")))
G, E, KAq, KAnq, KAo, R, mat, kaw_raw = [], [], [], [], [], [], [], []
for gid, fen, r in rows:
    b = chess.Board(fen, chess960=True)
    e = B.evaluate(b); e = e if b.turn else -e
    ow, ob = b.occupied_co[True], b.occupied_co[False]; occ = ow | ob
    P, N, Bi, Rk, Q, K = b.pawns, b.knights, b.bishops, b.rooks, b.queens, b.kings
    wp, bp = P & ow, P & ob
    wa = (((wp & ~FA) << 7) | ((wp & ~FH) << 9)) & FULL; ba = ((bp & ~FA) >> 9) | ((bp & ~FH) >> 7)
    wk = (K & ow).bit_length() - 1; bk = (K & ob).bit_length() - 1
    _, _, wka, _ = B._mobility(occ, N, Bi, Rk, Q, ow, ba, bk)
    _, _, bka, _ = B._mobility(occ, N, Bi, Rk, Q, ob, wa, wk)
    ph = min(24, N.bit_count() + Bi.bit_count() + 2 * Rk.bit_count() + 4 * Q.bit_count()) / 24
    sc = B.EVAL_SCALE_KING / 100 * ph
    wq, bq = bool(Q & ow), bool(Q & ob)
    KAq.append(sc * ((wka if wq else 0) - (bka if bq else 0))); KAnq.append(sc * ((0 if wq else wka) - (0 if bq else bka)))
    KAo.append(sc * (max(0, wka - 250) - max(0, bka - 250)))
    G.append(int(gid)); E.append(e); R.append(float(r)); kaw_raw.append((wka, bka, wq, bq))
G, E, KAq, KAnq, KAo, R = map(np.array, (G, E, KAq, KAnq, KAo, R))
E = np.clip(E, -3000, 3000)
def loss_K(K): p = 1 / (1 + np.exp(-K * E / 400)); return np.mean((R - p) ** 2)
Ks = np.linspace(0.3, 3.0, 271); K = Ks[np.argmin([loss_K(k) for k in Ks])]
def fit(idx):
    X = np.stack([KAq[idx], KAnq[idx], KAo[idx]], 1) * K / 400; off = K * E[idx] / 400; y = R[idx]; w = np.zeros(3)
    for _ in range(25):                                   # IRLS for a logistic model with an offset and fractional labels
        z = off + X @ w; p = 1 / (1 + np.exp(-z)); W = p * (1 - p) + 1e-9
        H = X.T @ (X * W[:, None]) + 1e-6 * np.eye(3); g = X.T @ (y - p); w = w + np.linalg.solve(H, g)
    return w
n = len(R); allidx = np.arange(n); w = fit(allidx)
games = np.unique(G); byg = {g: np.where(G == g)[0] for g in games}; rng = random.Random(7); boots = []
for _ in range(200):
    pick = [byg[g] for g in (rng.choice(games) for _ in range(len(games)))]
    boots.append(fit(np.concatenate(pick)))
boots = np.array(boots); lo, hi = np.percentile(boots, 2.5, 0), np.percentile(boots, 97.5, 0)
print(f"positions {n}, games {len(games)}, Texel K {K:.2f}")
for name, i in (("a  (attack WITH queen)", 0), ("b  (attack WITHOUT queen)", 1), ("c  (attack above 250)", 2)):
    print(f"{name:<26} {w[i]:+.2f}   95% CI [{lo[i]:+.2f}, {hi[i]:+.2f}]")
nz = lambda x: int((np.abs(x) > 1).sum())
print(f"positions with a nonzero term: KAq {nz(KAq)}, KAnq {nz(KAnq)}, KAover {nz(KAo)}")
big = np.abs(KAq + KAnq) >= 100
p0 = 1 / (1 + np.exp(-K * E / 400))
for lab, m in (("all", np.ones(n, bool)), ("|king attack| >= 100 cp", big), ("king attack >= 100 cp for the side that is behind in eval-without-attack", big & (np.sign(KAq + KAnq) != np.sign(E - KAq - KAnq)))):
    print(f"calibration {lab:<70} n={int(m.sum()):>5}  predicted {p0[m].mean():.3f}  actual {R[m].mean():.3f}")
