"""Structure features (F1-F4) from raw bitboards, written so the same code can go into bot.py. Each returns
White-minus-Black counts. Black is handled by flipping the board vertically, so 'up' is always forward."""
import chess
FA, FH = chess.BB_FILE_A, chess.BB_FILE_H
R = [chess.BB_RANKS[i] for i in range(8)]
FILES = [chess.BB_FILES[i] for i in range(8)]
LIGHT = chess.BB_LIGHT_SQUARES
NF = 15
def _flip(x): return chess.flip_vertical(x)
def _side(P, E, N, B, Rk, Q, EK):
    f = [0] * NF
    atk = ((P & ~FA) << 7 | (P & ~FH) << 9) & chess.BB_ALL          # own pawn attacks
    eatk = ((E & ~FA) >> 9 | (E & ~FH) >> 7)                         # enemy pawn attacks (enemy moves down)
    ph = P & (((P & ~FH) << 1) | ((P & ~FA) >> 1))
    sup = P & atk
    for r, bucket in ((1, 0), (2, 0), (3, 1), (4, 2), (5, 3), (6, 3)):   # relative ranks 2-3 / 4 / 5 / 6-7
        f[bucket] += (ph & R[r]).bit_count()
        f[4 + bucket] += (sup & R[r]).bit_count()
    x = P
    while x:                                                         # backward pawns
        s = (x & -x).bit_length() - 1; x &= x - 1
        fl, rk = s & 7, s >> 3
        adj = (FILES[fl - 1] if fl > 0 else 0) | (FILES[fl + 1] if fl < 7 else 0)
        behind = 0
        for rr in range(rk + 1): behind |= R[rr]
        if not (P & adj & behind) and s + 8 < 64 and (eatk >> (s + 8)) & 1:
            ahead = 0
            for rr in range(rk + 1, 8): ahead |= R[rr]
            f[8 if not (E & FILES[fl] & ahead) else 9] += 1
    for bsq in chess.SquareSet(B):                                    # bad bishop: own pawns on its colour
        f[10] += (P & (LIGHT if (1 << bsq) & LIGHT else ~LIGHT & chess.BB_ALL)).bit_count()
    seventh = (EK & R[7]) or (E & R[6])
    if seventh:
        f[11] += (Rk & R[6]).bit_count(); f[12] += (Q & R[6]).bit_count()
    zone = R[3] | R[4] | R[5]
    for pc, idx in ((N, 13), (B, 14)):                               # outposts
        y = pc & zone & atk
        while y:
            s = (y & -y).bit_length() - 1; y &= y - 1
            fl, rk = s & 7, s >> 3
            adj = (FILES[fl - 1] if fl > 0 else 0) | (FILES[fl + 1] if fl < 7 else 0)
            ahead = 0
            for rr in range(rk + 1, 8): ahead |= R[rr]
            if not (E & adj & ahead): f[idx] += 1
    return f
def features(bbs):
    """bbs: dict of White / Black bitboards: wp bp wn bn wb bb wr br wq bq wk bk."""
    w = _side(bbs["wp"], bbs["bp"], bbs["wn"], bbs["wb"], bbs["wr"], bbs["wq"], bbs["bk"])
    fl = {k: _flip(v) for k, v in bbs.items()}
    b = _side(fl["bp"], fl["wp"], fl["bn"], fl["bb"], fl["br"], fl["bq"], fl["wk"])
    return [x - y for x, y in zip(w, b)]
def bbs_of(board):
    g = lambda pt, c: board.pieces_mask(pt, c)
    return {"wp": g(1, True), "bp": g(1, False), "wn": g(2, True), "bn": g(2, False), "wb": g(3, True), "bb": g(3, False),
            "wr": g(4, True), "br": g(4, False), "wq": g(5, True), "bq": g(5, False), "wk": g(6, True), "bk": g(6, False)}
