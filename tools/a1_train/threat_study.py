"""Threat / defender-quality study (A1 research 9 Dec; Codex T1). Residual logistic fit on 33k result-labelled quiet
positions: which threat features predict results beyond our current evaluation (which already has E1: minor / major
attacked by a pawn, hanging = attacked and not pawn-defended)? Features are counted against the side NOT to move
(threats the mover can execute; quiet positions have no winning capture for the mover, so threats AGAINST the mover are
what remain) and against the mover, separately, from White's view.
  lesser     : a piece attacked by a LOWER-valued enemy piece (knight/bishop attacked by a pawn excluded: E1 has it)
  undefended : a non-pawn piece attacked and not defended at all
  overloaded : a non-pawn piece attacked twice or more and defended once or less"""
import csv, random, importlib.util, numpy as np, chess
spec = importlib.util.spec_from_file_location("bot", "my_bot/bot.py"); B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
VAL = {1: 1, 2: 3, 3: 3, 4: 5, 5: 9, 6: 0}
rows = list(csv.reader(open("runs/a1_train/positions.csv")))
def feats(b, col):
    les = und = ovl = 0
    for sq, p in b.piece_map().items():
        if p.color != col or p.piece_type in (chess.KING, chess.PAWN): continue
        att = b.attackers(not col, sq)
        if not att: continue
        dfn = b.attackers(col, sq)
        least = min(VAL[b.piece_type_at(a)] for a in att)
        if least < VAL[p.piece_type] and not (least == 1 and p.piece_type in (2, 3)): les += 1
        if not dfn: und += 1
        if len(att) >= 2 and len(dfn) <= 1: ovl += 1
    return les, und, ovl
G, E, X, R = [], [], [], []
for gid, fen, r in rows:
    b = chess.Board(fen, chess960=True)
    e = B.evaluate(b); e = e if b.turn else -e
    mover = b.turn
    fm = feats(b, mover); fo = feats(b, not mover)          # threats against the mover / against the other side
    sgn = 1 if mover == chess.WHITE else -1                  # White's view: threats against White are negative
    X.append([-sgn * v for v in fm] + [sgn * v for v in fo]); G.append(int(gid)); E.append(e); R.append(float(r))
G, E, X, R = np.array(G), np.clip(np.array(E, float), -3000, 3000), np.array(X, float), np.array(R)
names = ["vs mover: attacked by lesser", "vs mover: undefended attacked", "vs mover: overloaded",
         "vs other: attacked by lesser", "vs other: undefended attacked", "vs other: overloaded"]
K = 1.95
def fit(idx):
    Xs = X[idx] * K / 400; off = K * E[idx] / 400; y = R[idx]; w = np.zeros(X.shape[1])
    for _ in range(25):
        p = 1 / (1 + np.exp(-(off + Xs @ w))); W = p * (1 - p) + 1e-9
        H = Xs.T @ (Xs * W[:, None]) + 1e-6 * np.eye(len(w)); w += np.linalg.solve(H, Xs.T @ (y - p))
    p = 1 / (1 + np.exp(-(off + Xs @ w)))
    return w, np.mean((y - p) ** 2)
w, mse = fit(np.arange(len(R))); base = np.mean((R - 1 / (1 + np.exp(-K * E / 400))) ** 2)
games = np.unique(G); byg = {g: np.where(G == g)[0] for g in games}; rng = random.Random(3)
boots = np.array([fit(np.concatenate([byg[rng.choice(games)] for _ in range(len(games))]))[0] for _ in range(120)])
lo, hi = np.percentile(boots, 2.5, 0), np.percentile(boots, 97.5, 0)
print(f"positions {len(R)}; prediction error {mse:.6f} vs {base:.6f} ({100*(mse/base-1):+.3f}%)")
for j, n in enumerate(names):
    print(f"  {n:<32} {w[j]:+7.1f} cp   95% CI [{lo[j]:+.1f}, {hi[j]:+.1f}]{'  *' if lo[j] > 0 or hi[j] < 0 else ''}   nonzero in {int((X[:, j] != 0).sum())}")
