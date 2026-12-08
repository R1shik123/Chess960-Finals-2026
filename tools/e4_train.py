"""E4b: learn king-relative piece-square tables on top of the frozen evaluation (A1 final plan).

  python tools/e4_train.py runs/e4/labels.csv --rank 4 --out runs/e4/krel.json

Model (symmetric by construction). For each side c: take c's king square, flip it vertically for Black and
mirror files when the king's file > 3 (sq ^ 7); kc = that canonical king square (files a-d: 32). Every piece on
the board is seen from c's side: 12 types (own / enemy x 6), squares transformed the same way (flip, and the king's
mirror), all 64 squares: no file fold, so the king's wing and the far wing stay apart (A1 review, 8 Dec). score_c = sum over pieces of sum_r U[kc][r][phase] * V[type][sq64][r], mg and eg apart;
eval += taper(score_white - score_black). Fitted: U and V only; the current evaluation is frozen.
Target = 0.75 * sigmoid(K * our search score) + 0.25 * game result (K fitted once on the frozen eval).
U and V are stored as integers with scale 64 each, T = sum(U * V) // 4096 (the bot expands T at import).
"""

import argparse
import csv
import json
import sys
from pathlib import Path

import chess
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import load_bot  # noqa: E402

SCALE = 64


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -60, 60)))


def features(board):
    """[(kc, [feature indices]) for White, then Black]; feature = type * 64 + transformed square."""
    out = []
    for c in (chess.WHITE, chess.BLACK):
        k = board.king(c)
        flip = 0 if c else 56
        ks = k ^ flip
        mir = 7 if (ks & 7) > 3 else 0
        ks ^= mir
        kc = (ks >> 3) * 4 + (ks & 7)
        feats = []
        for sq, p in board.piece_map().items():
            t = (p.piece_type - 1) + (0 if p.color == c else 6)
            feats.append(t * 64 + (sq ^ flip ^ mir))
        out.append((kc, feats))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("labels")
    ap.add_argument("--out", required=True)
    ap.add_argument("--rank", type=int, default=4)
    ap.add_argument("--steps", type=int, default=1500)
    ap.add_argument("--lr", type=float, default=0.05)
    ap.add_argument("--l2", type=float, default=1e-6)
    ap.add_argument("--lam", type=float, default=0.25, help="weight of the game result in the target")
    ap.add_argument("--holdout", type=float, default=0.1)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--init", type=float, default=0.1)
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)
    bot = load_bot(str(Path(__file__).resolve().parents[1] / "my_bot" / "bot.py"))

    rows, kcs, signs, frozen, phase, scores, results, games = [], [], [], [], [], [], [], []
    feat_rows, feat_idx = [], []
    with open(args.labels) as fh:
        for rec in csv.DictReader(fh):
            if not rec["score"].strip():
                continue
            b = chess.Board(rec["fen"], chess960=True)
            if b.is_check() or b.king(True) is None or b.king(False) is None:
                continue
            e = bot.evaluate(b)
            frozen.append(e if b.turn else -e)          # White's view
            ph = (b.knights.bit_count() + b.bishops.bit_count() + 2 * b.rooks.bit_count()
                  + 4 * b.queens.bit_count())
            phase.append(min(24, ph) / 24)
            scores.append(float(rec["score"]))
            results.append(float(rec["result"]))
            games.append(rec["game"])
            n = len(frozen) - 1
            for side, (kc, feats) in enumerate(features(b)):
                kcs.append(kc)
                r = 2 * n + side
                feat_rows.extend([r] * len(feats))
                feat_idx.extend(feats)
    N = len(frozen)
    frozen, phase = np.array(frozen, float), np.array(phase)
    scores, results = np.array(scores), np.array(results)
    kcs = np.array(kcs)
    feat_rows, feat_idx = np.array(feat_rows), np.array(feat_idx)
    side_sign = np.tile([1.0, -1.0], N)
    print(f"{N} positions, {len(feat_idx)} piece features", flush=True)

    # K on the frozen eval vs the game results (as tools/tune.py)
    ks = np.linspace(0.001, 0.02, 96)
    K = float(ks[np.argmin([np.mean((sigmoid(k * frozen) - results) ** 2) for k in ks])])
    target = args.lam * results + (1 - args.lam) * sigmoid(K * scores)
    uniq = np.unique(games)
    hold_games = set(rng.choice(uniq, max(1, int(len(uniq) * args.holdout)), replace=False))
    hold = np.array([g in hold_games for g in games])
    train = ~hold

    R = args.rank
    U = rng.normal(0, args.init, (32, R, 2))
    V = rng.normal(0, args.init, (12 * 64, R))
    params = [U, V]
    m = [np.zeros_like(p) for p in params]
    v = [np.zeros_like(p) for p in params]
    w_mg = np.repeat(phase, 2)
    w_eg = 1 - w_mg
    tmask = np.repeat(train, 2)

    def forward(U, V):
        A = np.stack([np.bincount(feat_rows, weights=V[feat_idx, r], minlength=2 * N) for r in range(R)], 1)
        mg = (U[kcs, :, 0] * A).sum(1)
        eg = (U[kcs, :, 1] * A).sum(1)
        side = side_sign * (mg * w_mg + eg * w_eg)
        add = side.reshape(N, 2).sum(1)
        return A, add

    def loss_of(add, mask):
        p = sigmoid(K * (frozen + add))
        return float(np.mean((p[mask] - target[mask]) ** 2))

    base_tr, base_ho = loss_of(np.zeros(N), train), loss_of(np.zeros(N), hold)
    print(f"K={K:.5f}; frozen eval MSE train {base_tr:.6f} holdout {base_ho:.6f}", flush=True)
    best = (base_ho, U.copy(), V.copy(), 0)        # early stopping on the holdout (games never trained on)
    for step in range(1, args.steps + 1):
        A, add = forward(U, V)
        p = sigmoid(K * (frozen + add))
        g = 2 * (p - target) * p * (1 - p) * K * train / max(1, train.sum())    # dL/d add
        gs = np.repeat(g, 2) * side_sign * tmask                                  # per (position, side)
        dA = gs[:, None] * (U[kcs, :, 0] * w_mg[:, None] + U[kcs, :, 1] * w_eg[:, None])
        gU = np.zeros_like(U)
        for ph, w in ((0, w_mg), (1, w_eg)):
            for r in range(R):
                gU[:, r, ph] = np.bincount(kcs, weights=gs * w * A[:, r], minlength=32)
        gV = np.stack([np.bincount(feat_idx, weights=dA[feat_rows, r], minlength=12 * 64) for r in range(R)], 1)
        grads = [gU + args.l2 * U, gV + args.l2 * V]
        for i, (pa, gr) in enumerate(zip(params, grads)):
            m[i] = 0.9 * m[i] + 0.1 * gr
            v[i] = 0.999 * v[i] + 0.001 * gr * gr
            pa -= args.lr * (m[i] / (1 - 0.9 ** step)) / (np.sqrt(v[i] / (1 - 0.999 ** step)) + 1e-12)
        if step % 20 == 0:
            ho = loss_of(forward(U, V)[1], hold)
            if ho < best[0]:
                best = (ho, U.copy(), V.copy(), step)
        if step % 100 == 0 or step == args.steps:
            print(f"step {step}: train {loss_of(add, train):.6f} holdout {loss_of(add, hold):.6f}", flush=True)
    U, V = best[1], best[2]
    print(f"best holdout at step {best[3]}", flush=True)

    # integers: U, V scaled by SCALE; T = sum(U*V) // SCALE^2 as the bot computes it
    Ui, Vi = np.rint(U * SCALE).astype(int), np.rint(V * SCALE).astype(int)

    def int_add(Ui, Vi):
        T = np.einsum("krp,fr->kfp", Ui, Vi) // (SCALE * SCALE)          # [32, 768, 2]
        mg = np.bincount(feat_rows, weights=T[kcs[feat_rows], feat_idx, 0], minlength=2 * N)
        eg = np.bincount(feat_rows, weights=T[kcs[feat_rows], feat_idx, 1], minlength=2 * N)
        side = side_sign * (mg * w_mg + eg * w_eg)
        return side.reshape(N, 2).sum(1)

    _, add = forward(U, V)
    fl_ho = loss_of(add, hold)
    in_ho = loss_of(int_add(Ui, Vi), hold)
    print(f"holdout MSE: frozen {base_ho:.6f}, float {fl_ho:.6f}, integer {in_ho:.6f}")
    Path(args.out).write_text(json.dumps({"rank": R, "scale": SCALE, "K": K, "U": Ui.tolist(), "V": Vi.tolist(),
                                          "holdout": [base_ho, fl_ho, in_ho], "positions": N}))
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
