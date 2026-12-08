"""King-danger feature study (A1, research loop 9 Dec). Teacher: Stockfish 16 at 20k nodes on a sample of quiet positions.
Residual = SF - ours (White's view, cp, clipped +-600). Regress the residual on candidate king-danger features (White's
attack on Black's king minus Black's on White's) to see which ones explain what our evaluation misses:
  zone_hits   : attacked squares in the king zone (our current notion, count)            [baseline]
  safe_checks : squares from which a piece of the attacker could give check, not attacked by the defender
  open_files  : open / semi-open (no defender pawn) files among the king file and its neighbours, x (attacker has R or Q)
  xray_files  : attacker rooks / queens on those files (whatever stands between)
  diag_xray   : attacker bishops / queens whose diagonal ray (through any pieces) passes the king zone
  zone2_hits  : attacked squares two ranks in front of the king (extended zone)
  has_queen   : attacker has a queen (interaction with safe_checks)"""
import csv, random, sys, importlib.util, numpy as np, chess, chess.engine
spec = importlib.util.spec_from_file_location("bot", "my_bot/bot.py"); B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
N = int(sys.argv[1]) if len(sys.argv) > 1 else 2500
MODE = sys.argv[2] if len(sys.argv) > 2 else "static"
OUR_NODES = int(sys.argv[3]) if len(sys.argv) > 3 else 1500
rows = list(csv.reader(open("runs/a1_train/positions.csv"))); random.Random(11).shuffle(rows); rows = rows[:N]
def side_feats(b, att):
    d = not att; k = b.king(d)
    if k is None: return [0] * 7
    zone = chess.BB_KING_ATTACKS[k] | chess.BB_SQUARES[k]
    att_map = 0; def_map = 0
    for sq in chess.scan_forward(b.occupied_co[att]): att_map |= b.attacks_mask(sq)
    for sq in chess.scan_forward(b.occupied_co[d]): def_map |= b.attacks_mask(sq)
    zone_hits = bin(att_map & zone).count("1")
    # safe checks: for each attacker piece type, squares that would check the king and that the piece can reach
    safe = 0
    occ = b.occupied
    for pt in (chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN):
        pcs = b.pieces(pt, att)
        if not pcs: continue
        if pt == chess.KNIGHT: chk = chess.BB_KNIGHT_ATTACKS[k]
        elif pt == chess.BISHOP: chk = chess.BB_DIAG_ATTACKS[k][chess.BB_DIAG_MASKS[k] & occ]
        elif pt == chess.ROOK: chk = chess.BB_RANK_ATTACKS[k][chess.BB_RANK_MASKS[k] & occ] | chess.BB_FILE_ATTACKS[k][chess.BB_FILE_MASKS[k] & occ]
        else: chk = (chess.BB_DIAG_ATTACKS[k][chess.BB_DIAG_MASKS[k] & occ] | chess.BB_RANK_ATTACKS[k][chess.BB_RANK_MASKS[k] & occ]
                     | chess.BB_FILE_ATTACKS[k][chess.BB_FILE_MASKS[k] & occ])
        reach = 0
        for sq in pcs: reach |= b.attacks_mask(sq)
        safe += bin(chk & reach & ~def_map & ~b.occupied_co[att]).count("1")
    kf = chess.square_file(k); files = [f for f in (kf - 1, kf, kf + 1) if 0 <= f <= 7]
    dp = b.pieces(chess.PAWN, d); heavy = b.pieces(chess.ROOK, att) | b.pieces(chess.QUEEN, att)
    open_files = sum(1 for f in files if not (dp & chess.BB_FILES[f])) * (1 if heavy else 0)
    xray_files = sum(1 for sq in heavy if chess.square_file(sq) in files)
    diag = 0
    for sq in b.pieces(chess.BISHOP, att) | b.pieces(chess.QUEEN, att):
        if chess.BB_DIAG_MASKS[sq] & zone or (chess.BB_DIAG_ATTACKS[sq][0] & zone): diag += 1
    step = 8 if d == chess.WHITE else -8
    ext = 0
    for r in (2, 3):
        t = k + step * r
        if 0 <= t < 64: ext |= chess.BB_SQUARES[t] | chess.BB_KING_ATTACKS[t]
    zone2 = bin(att_map & ext & ~zone).count("1")
    return [zone_hits, safe, open_files, xray_files, diag, zone2, 1 if b.pieces(chess.QUEEN, att) else 0]
X, Y = [], []
with chess.engine.SimpleEngine.popen_uci("/usr/games/stockfish") as sf:
    sf.configure({"Threads": 1, "Hash": 16})
    for i, (gid, fen, r) in enumerate(rows):
        b = chess.Board(fen, chess960=True)
        if MODE == "search":                                       # ours = our own search at OUR_NODES (cold table)
            B.TT[:] = [None] * len(B.TT); B.NODE_LIMIT = OUR_NODES
            B.get_move(b.copy(), 60.0); e = B.LAST_INFO.get("score", 0)
            e = max(-3000, min(3000, e)); e = e if b.turn else -e
        else:
            e = B.evaluate(b); e = e if b.turn else -e
        s = sf.analyse(b, chess.engine.Limit(nodes=20000))["score"].white().score(mate_score=3000)
        w = side_feats(b, chess.WHITE); bl = side_feats(b, chess.BLACK)
        f = [w[j] - bl[j] for j in range(6)] + [w[1] * w[6] - bl[1] * bl[6]]      # last: safe checks x attacker has queen
        X.append(f); Y.append(max(-600, min(600, s - e)))
X, Y = np.array(X, float), np.array(Y, float)
names = ["zone_hits", "safe_checks", "open_files", "xray_files", "diag_xray", "zone2_hits", "safe_checks x queen"]
A = np.column_stack([X, np.ones(len(Y))]); coef, *_ = np.linalg.lstsq(A, Y, rcond=None)
rng = np.random.default_rng(3); boots = []
for _ in range(300):
    idx = rng.integers(0, len(Y), len(Y)); c, *_ = np.linalg.lstsq(A[idx], Y[idx], rcond=None); boots.append(c)
boots = np.array(boots); lo, hi = np.percentile(boots, 2.5, 0), np.percentile(boots, 97.5, 0)
pred = A @ coef; r2 = 1 - np.var(Y - pred) / np.var(Y)
print(f"positions {len(Y)}; residual SF - ours: mean {Y.mean():+.1f} cp, sd {Y.std():.1f}; R^2 of the king-danger features {r2:.3f}")
for j, n in enumerate(names):
    sig = "  *" if lo[j] > 0 or hi[j] < 0 else ""
    print(f"  {n:<22} {coef[j]:+7.2f} cp per unit   95% CI [{lo[j]:+.2f}, {hi[j]:+.2f}]{sig}")
