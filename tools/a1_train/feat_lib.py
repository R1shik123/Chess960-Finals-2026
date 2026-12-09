"""Candidate evaluation features (White / Black) shared by the residual and results studies (A1, 9 Dec)."""
import chess

def side(b, col):
    f = {}
    k = b.king(col); ek = b.king(not col)
    own_p, opp_p = b.pieces(chess.PAWN, col), b.pieces(chess.PAWN, not col)
    own_m, opp_m = int(own_p), int(opp_p)
    fwd = 1 if col else -1
    # safe checks (reference feature from the earlier study)
    defm = 0
    for sq in chess.scan_forward(b.occupied_co[not col]): defm |= b.attacks_mask(sq)
    attm = 0
    for sq in chess.scan_forward(b.occupied_co[col]): attm |= b.attacks_mask(sq)
    occ = b.occupied
    chk = chess.BB_KNIGHT_ATTACKS[ek] | chess.BB_DIAG_ATTACKS[ek][chess.BB_DIAG_MASKS[ek] & occ] | chess.BB_RANK_ATTACKS[ek][chess.BB_RANK_MASKS[ek] & occ] | chess.BB_FILE_ATTACKS[ek][chess.BB_FILE_MASKS[ek] & occ]
    f["safe_checks"] = bin(attm & chk & ~b.occupied_co[col] & ~defm).count("1")
    # passed pawns: free path (no piece in front), supported by own king distance vs enemy king distance
    free = kclose = protected = 0
    for sq in own_p:
        file, rank = chess.square_file(sq), chess.square_rank(sq)
        front = [chess.square(ff, rr) for ff in (file - 1, file, file + 1) if 0 <= ff < 8
                 for rr in (range(rank + 1, 8) if col else range(0, rank))]
        if any(s in opp_p for s in front): continue          # not passed
        ahead = [chess.square(file, rr) for rr in (range(rank + 1, 8) if col else range(0, rank))]
        adv = rank if col else 7 - rank                       # 1..6
        if not any(b.piece_at(s) for s in ahead): free += adv
        stop = ahead[0] if ahead else sq
        kclose += adv * (chess.square_distance(ek, stop) - chess.square_distance(k, stop))
        if int(b.attackers(col, sq)) & own_m: protected += 1
    f["passer_free_path"] = free; f["passer_king_race"] = kclose; f["passer_protected"] = protected
    # rook on 7th (relative) with enemy king on 8th or pawns on 7th
    r7 = 6 if col else 1
    f["rook_7th"] = sum(1 for sq in b.pieces(chess.ROOK, col) if chess.square_rank(sq) == r7)
    # knight outposts: knight on ranks 4-6 (relative), protected by own pawn, not attackable by enemy pawns
    out = 0
    for sq in b.pieces(chess.KNIGHT, col):
        rr = chess.square_rank(sq) if col else 7 - chess.square_rank(sq)
        if 3 <= rr <= 5 and int(b.attackers(col, sq)) & own_m:
            fl = chess.square_file(sq)
            ahead = [chess.square(ff, x) for ff in (fl - 1, fl + 1) if 0 <= ff < 8 for x in (range(chess.square_rank(sq) + 1, 8) if col else range(0, chess.square_rank(sq)))]
            if not any(s in opp_p for s in ahead): out += 1
    f["knight_outpost"] = out
    # king in the centre (files c-f) with queens on, own pawns missing on the king file / neighbours
    kf = chess.square_file(k)
    open_near = sum(1 for ff in (kf - 1, kf, kf + 1) if 0 <= ff < 8 and not (own_m & chess.BB_FILES[ff]))
    f["king_open_files"] = open_near if b.pieces(chess.QUEEN, not col) else 0
    # space: safe squares in own half behind/at the pawn chain controlled by own pawns, ranks 2-4 relative
    pa = 0
    for sq in own_p: pa |= chess.BB_PAWN_ATTACKS[col][sq]
    half = chess.BB_RANK_2 | chess.BB_RANK_3 | chess.BB_RANK_4 if col else chess.BB_RANK_7 | chess.BB_RANK_6 | chess.BB_RANK_5
    centre = chess.BB_FILE_C | chess.BB_FILE_D | chess.BB_FILE_E | chess.BB_FILE_F
    opa = 0
    for sq in opp_p: opa |= chess.BB_PAWN_ATTACKS[not col][sq]
    f["space"] = bin(half & centre & ~opa & ~own_m).count("1") * (1 if len(b.piece_map()) > 20 else 0)
    # mobility-restricted pieces: minor / rook with <= 2 safe moves
    low = 0
    for pt in (chess.KNIGHT, chess.BISHOP, chess.ROOK):
        for sq in b.pieces(pt, col):
            if bin(b.attacks_mask(sq) & ~b.occupied_co[col] & ~opa).count("1") <= 2: low += 1
    f["trapped_ish"] = low
    # tempo-like: number of undeveloped minors still on the back rank (Chess960 starts vary: back rank = rank 1/8)
    back = chess.BB_RANK_1 if col else chess.BB_RANK_8
    f["undeveloped"] = bin((b.pieces_mask(chess.KNIGHT, col) | b.pieces_mask(chess.BISHOP, col)) & back).count("1") if b.fullmove_number <= 15 else 0
    # bishop pair is already in our eval; bishop with many own pawns on its colour (bad bishop)
    bad = 0
    for sq in b.pieces(chess.BISHOP, col):
        colour_mask = chess.BB_LIGHT_SQUARES if chess.BB_SQUARES[sq] & chess.BB_LIGHT_SQUARES else chess.BB_DARK_SQUARES
        bad += bin(own_m & colour_mask & centre).count("1")
    f["bad_bishop_pawns"] = bad
    # pawn islands
    files = [bool(own_m & chess.BB_FILES[ff]) for ff in range(8)]
    f["pawn_islands"] = sum(1 for i in range(8) if files[i] and (i == 0 or not files[i - 1]))
    return f
