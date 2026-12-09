"""Sparse, white-view Appendix A trace. W maps the names in NAMES to centipawns."""

import random
from pathlib import Path

import chess


MAX_PHASE = 24
PHASE = (0, 0, 1, 1, 2, 4, 0)
MOBILE = (chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN)
MOBILITY_CENTER = (4, 6, 6, 12)
ATTACK_UNITS = (2, 2, 3, 5)
SECTIONS = frozenset(("A4", "A5", "A6", "A7", "A8"))
BOOK = Path(__file__).resolve().parent / "books" / "chess960.epd"
FILES = chess.BB_FILES
ADJACENT = tuple(
    (FILES[f - 1] if f else 0) | (FILES[f + 1] if f < 7 else 0) for f in range(8)
)
PASSED = tuple(
    tuple(
        (FILES[sq % 8] | ADJACENT[sq % 8])
        & (sum(chess.BB_RANKS[sq // 8 + 1:]) if color else sum(chess.BB_RANKS[:sq // 8]))
        for sq in chess.SQUARES
    )
    for color in (chess.BLACK, chess.WHITE)
)


def center_distance(square):
    f, r = chess.square_file(square), chess.square_rank(square)
    return max(3 - f, f - 4) + max(3 - r, r - 4)


def pst_seed(piece, square):
    f, r = chess.square_file(square), chess.square_rank(square)
    d = center_distance(square)
    if piece == chess.PAWN:
        center = {2: 5, 3: 10, 4: 10, 5: 5}.get(f, 0) if r in (3, 4) else 0
        return (0, 0, 4, 8, 16, 30, 55, 0)[r] + center, (0, 0, 8, 16, 30, 55, 95, 0)[r]
    if piece == chess.KNIGHT:
        return 24 - 8 * d, 24 - 8 * d
    if piece == chess.BISHOP:
        return 12 - 4 * d + 8 * (f == r or f + r == 7), 10 - 3 * d
    if piece == chess.ROOK:
        return 16 * (r == 6) + 6 * (f in (3, 4)), 10 * (r == 6)
    if piece == chess.QUEEN:
        return (4 - 2 * d if r else 0), 12 - 4 * d
    back_ranks = (20 * (f in (0, 1, 2, 6, 7)), -10)
    return (back_ranks[r] if r < 2 else -30 - 12 * (r - 2)), 30 - 10 * d


MATERIAL = {piece: f"material_{chess.piece_name(piece)}" for piece in chess.PIECE_TYPES[:-1]}
SYMBOL = {chess.piece_name(piece): chess.piece_symbol(piece).upper() for piece in chess.PIECE_TYPES}
PST = {
    piece: tuple(f"pst_{chess.piece_name(piece)}_{sq}" for sq in chess.SQUARE_NAMES)
    for piece in chess.PIECE_TYPES
}
MOBILITY = {piece: f"mobility_{chess.piece_name(piece)}" for piece in MOBILE}
PAIRED = dict(zip(MATERIAL.values(), zip((90, 320, 335, 470, 950), (115, 305, 325, 520, 960))))
PAIRED.update(
    (name, pst_seed(piece, square))
    for piece, names in PST.items() for square, name in enumerate(names)
)
PAIRED.update(zip(MOBILITY.values(), zip((4, 4, 2, 1), (4, 5, 4, 2))))
PAIRED.update({
    "doubled": (-10, -20), "isolated": (-10, -15), "bishop_pair": (30, 50),
    "rook_open": (25, 10), "rook_semi_open": (12, 6),
})
PAIRED.update(
    (f"passed_{rank}", (mg, eg))
    for rank, (mg, eg) in enumerate(zip((5, 10, 15, 25, 40, 60), (10, 20, 35, 55, 85, 130)), 1)
)
MG_ONLY = {"shield": 10, "king_open_file": -15, "castle_rights": 10, "development": -10}


def weight_name(term, phase):
    group, _, detail = term.partition("_")
    if group == "material":
        return f"MAT_{phase}[{SYMBOL[detail]}]"
    if group == "pst":
        piece, square = detail.split("_")
        return f"PST_{phase}[{SYMBOL[piece]}][{square}]"
    if group == "mobility":
        return f"MOB_{phase}[{SYMBOL[detail]}]"
    if group == "passed":
        return f"PASSED_{phase}[{detail}]"
    stem = {"shield": "SHELTER_PAWN", "king_open_file": "SHELTER_OPEN",
            "development": "UNDEVELOPED", "rook_semi_open": "ROOK_SEMI"}.get(term, term.upper())
    return f"{stem}_{phase}"


MG_NAMES = {name: weight_name(name, "MG") for name in (*PAIRED, *MG_ONLY)}
EG_NAMES = {name: weight_name(name, "EG") for name in PAIRED}
W = {index: PAIRED[name][0] if name in PAIRED else MG_ONLY[name] for name, index in MG_NAMES.items()}
W.update((index, PAIRED[name][1]) for name, index in EG_NAMES.items())
W["TEMPO"] = 10
NAMES = list(W)
INDEX = {name: index for index, name in enumerate(NAMES)}
MATERIAL_NAMES = {name for name in NAMES if name.startswith("MAT_")}


def threat_parameters(bot):
    if not getattr(bot, "USE_THREATS", False):
        return None
    return bot.THREAT_MINOR, bot.THREAT_MAJOR, bot.HANGING


def endgame_parameters(bot):
    passer_king = bot.PASSER_KING if getattr(bot, "USE_PASSER_KING", False) else None
    mop_up = ((bot.MOPUP_EDGE, bot.MOPUP_DIST, bot.MOPUP_CORNER)
              if getattr(bot, "USE_MOPUP2", False) else None)
    ocb = bot.OCB_SCALE if getattr(bot, "USE_OCB_SCALE", False) else None   # T3: a third term only when on
    return (passer_king, mop_up) if ocb is None else (passer_king, mop_up, ocb)


def ocb_only(board):
    """T3: one bishop each, on opposite colours, and no knights, rooks or queens (bot: phase == 2)."""
    bishops = board.bishops
    return bool(not (board.knights | board.rooks | board.queens) and bishops.bit_count() == 2
                and bishops & board.occupied_co[True] and bishops & board.occupied_co[False]
                and (bishops & chess.BB_LIGHT_SQUARES).bit_count() == 1)


def _ocb_scale(board, sections, endgame_terms):
    """T3: the OCB multiplier in 64ths, or None when it does not apply."""
    if len(endgame_terms) > 2 and "A8" in sections and ocb_only(board):
        return endgame_terms[2]
    return None


def _mop_bonus(board, strong, lone, owned, parameters):
    bishops = board.bishops & owned
    knights = board.knights & owned
    majors = (board.rooks | board.queens) & owned
    light = bishops & chess.BB_LIGHT_SQUARES
    dark = bishops & chess.BB_DARK_SQUARES
    if not (majors or (parameters is not None and bishops and (knights or (light and dark)))):
        return None
    edge, distance, corner = parameters if parameters is not None else (22, 14, 0)
    score = 400 + edge * center_distance(lone) - distance * chess.square_distance(strong, lone)
    if not majors and knights and not (light and dark):
        corners = (chess.H1, chess.A8) if light else (chess.A1, chess.H8)
        score += corner * (7 - min(chess.square_distance(lone, square) for square in corners))
    return score


def _threat_score(board, weights, pawn_attacks, piece_attacks):
    minor_weight, major_weight, hanging_weight = weights
    minors = board.knights | board.bishops
    majors = board.rooks | board.queens
    score = 0
    for color in (chess.WHITE, chess.BLACK):
        enemy = not color
        owned = board.occupied_co[color]
        pawns = pawn_attacks[enemy]
        king = board.king(enemy)
        king_attacks = 0 if king is None else chess.BB_KING_ATTACKS[king]
        hanging = (minors | majors) & owned & (pawns | piece_attacks[enemy] | king_attacks)
        hanging &= ~pawn_attacks[color]
        penalty = minor_weight * (minors & owned & pawns).bit_count()
        penalty += major_weight * (majors & owned & pawns).bit_count()
        penalty += hanging_weight * hanging.bit_count()
        score += -penalty if color else penalty
    return score


def _components(board, sections, threats=None, endgame_terms=(None, None)):
    counts, blocked = {}, {}
    passer_king, mop_parameters = endgame_terms[:2]
    phase = attack = mop_up = passer = 0
    mop_applies = False
    pawn_terms, mobility, shelter, development, endgame = (
        section in sections for section in ("A4", "A5", "A6", "A7", "A8")
    )
    pawns = board.pawns & board.occupied_co[False], board.pawns & board.occupied_co[True]
    include_threats = mobility and threats is not None
    pawn_attacks, piece_attacks = [0, 0], [0, 0]

    for color in (chess.WHITE, chess.BLACK):
        sign = 1 if color else -1
        mirror = 0 if color else 56
        own_pawns, enemy_pawns = pawns[color], pawns[not color]
        owned = board.occupied_co[color]
        king = board.king(color)
        enemy_king = board.king(not color)
        zone = 0 if enemy_king is None else chess.BB_KING_ATTACKS[enemy_king] | chess.BB_SQUARES[enemy_king]
        enemy_attacks = 0
        if mobility:
            for square in chess.scan_forward(enemy_pawns):
                enemy_attacks |= chess.BB_PAWN_ATTACKS[not color][square]
            pawn_attacks[not color] = enemy_attacks

        def add(name, count=1):
            counts[name] = counts.get(name, 0) + sign * count

        attackers = units = 0
        for piece in chess.PIECE_TYPES:
            pieces = board.pieces_mask(piece, color)
            count = pieces.bit_count()
            phase += PHASE[piece] * count
            if piece in MATERIAL:
                add(MATERIAL[piece], count)
            if development and piece == chess.BISHOP and count >= 2:
                add("bishop_pair")
            for square in chess.scan_forward(pieces):
                relative = square ^ mirror
                rank, file = divmod(relative, 8)
                add(PST[piece][relative])
                if mobility and piece in MOBILE:
                    index = piece - chess.KNIGHT
                    attacks = board.attacks_mask(square)
                    if include_threats:
                        piece_attacks[color] |= attacks
                    add(MOBILITY[piece], (attacks & ~owned & ~enemy_attacks).bit_count() - MOBILITY_CENTER[index])
                    hits = (attacks & zone).bit_count()
                    attackers += bool(hits)
                    units += ATTACK_UNITS[index] * hits
                if development and piece in (chess.KNIGHT, chess.BISHOP) and rank == 0:
                    add("development")
                if pawn_terms and piece == chess.PAWN:
                    if not own_pawns & ADJACENT[file]:
                        add("isolated")
                    if 1 <= rank <= 6 and not enemy_pawns & PASSED[color][square]:
                        name = f"passed_{rank}"
                        add(name)
                        if passer_king is not None and king is not None and enemy_king is not None:
                            stop = square + (8 if color else -8)
                            if rank > 2:
                                near = chess.square_distance
                                passer += sign * (rank - 2) * passer_king * (5 * near(enemy_king, stop)
                                                                             - 3 * near(king, stop))
                            if board.occupied_co[not color] & chess.BB_SQUARES[stop]:
                                weight = EG_NAMES[name]
                                blocked[weight] = blocked.get(weight, 0) + sign
                if development and piece == chess.ROOK and not own_pawns & FILES[file]:
                    add("rook_semi_open" if enemy_pawns & FILES[file] else "rook_open")
        if attackers >= 2:
            attack += sign * min(500, units * units // 4)
        if pawn_terms:
            for file_mask in FILES:
                doubled = (own_pawns & file_mask).bit_count() - 1
                if doubled > 0:
                    add("doubled", doubled)
        if shelter and king is not None and (king ^ mirror) < 16:
            king_rank, king_file = divmod(king ^ mirror, 8)
            front = chess.BB_RANKS[(king_rank + 1) ^ (mirror // 8)]
            front |= chess.BB_RANKS[(king_rank + 2) ^ (mirror // 8)]
            for file in range(max(0, king_file - 1), min(8, king_file + 2)):
                file_pawns = own_pawns & FILES[file]
                if file_pawns & front:
                    add("shield")
                elif not file_pawns:
                    add("king_open_file")
        if (endgame and king is not None and enemy_king is not None
                and board.occupied_co[not color] == chess.BB_SQUARES[enemy_king]):
            bonus = _mop_bonus(board, king, enemy_king, owned, mop_parameters)
            if bonus is not None:
                mop_up += sign * bonus
                mop_applies = True

    if shelter:
        rights = board.castling_rights
        counts["castle_rights"] = (rights & chess.BB_RANK_1).bit_count() - (rights & chess.BB_RANK_8).bit_count()
    mg = {MG_NAMES[name]: n for name, n in counts.items() if n}
    eg = {EG_NAMES[name]: n for name, n in counts.items() if n and name in EG_NAMES}
    fade = 100
    if endgame and board.halfmove_clock > 20 and not (mop_applies and mop_parameters is not None):
        fade = 120 - board.halfmove_clock
    threat = _threat_score(board, threats, pawn_attacks, piece_attacks) if include_threats else 0
    return mg, eg, min(MAX_PHASE, phase), attack, mop_up, fade, threat, passer, blocked


def coefficients(board):
    """Return (mg dict, eg dict, phase) for the linear weights in Appendix A."""
    mg, eg, phase, *_ = _components(board, SECTIONS)
    mg["TEMPO"] = eg["TEMPO"] = 1 if board.turn else -1
    return mg, eg, phase


def can_win(board, color):
    owned = board.occupied_co[color]
    bishops = (board.bishops & owned).bit_count()
    return bool(owned & (board.pawns | board.rooks | board.queens)
                or bishops >= 2 or (bishops and board.knights & owned))


def _truncate(numerator, denominator):
    # v2 truncates toward zero so mirrored positions have exactly opposite white scores.
    return numerator // denominator if numerator >= 0 else -(-numerator // denominator)


def _taper(mg, eg, phase, attack, weights, threat, passer=0):
    mg_score = attack + threat + sum(count * weights[name] for name, count in mg.items())
    eg_score = threat + passer + sum(count * weights[name] for name, count in eg.items())
    return _truncate(mg_score * phase + eg_score * (MAX_PHASE - phase), MAX_PHASE)


def exact_eval(board, weights=W, sections=SECTIONS, threats=None, endgame_terms=(None, None)):
    """Evaluate with v2's signed rounding and Appendix A8's order of operations."""
    mg, eg, phase, attack, mop_up, fade, threat, passer, blocked = _components(
        board, sections, threats, endgame_terms)
    passer -= sum(count * (weights[name] // 2) for name, count in blocked.items())
    score = _taper(mg, eg, phase, attack, weights, threat, passer)
    if "A8" in sections and score and not can_win(board, score > 0):
        score = 0
    score = _truncate((score + mop_up) * fade, 100)
    ocb = _ocb_scale(board, sections, endgame_terms)
    if ocb is not None:                     # T3: after A8, like the bot
        score = _truncate(score * ocb, 64)
    return (score if board.turn else -score) + weights["TEMPO"]


def trace(board, sections=SECTIONS, threats=None, weights=W, endgame_terms=(None, None)):
    """Return sparse columns, phase coefficients, faded offset, fade and scale-zero flag."""
    mg, eg, phase, attack, mop_up, fade, threat, passer, blocked = _components(
        board, sections, threats, endgame_terms)
    drop = False
    if "A8" in sections:
        exact_passer = passer - sum(count * (weights[name] // 2) for name, count in blocked.items())
        score = _taper(mg, eg, phase, attack, weights, threat, exact_passer)
        drop = bool(score and not can_win(board, score > 0))
    mg["TEMPO"] = eg["TEMPO"] = 1 if board.turn else -1
    # The linear fit uses half the passed-pawn weight for a blocked pawn.
    # Keep the integer rounding residual at the starting weights.
    passer += sum(count * (weights[name] / 2 - weights[name] // 2) for name, count in blocked.items())
    for name, count in blocked.items():
        eg[name] = eg.get(name, 0) - count / 2
    names = dict.fromkeys((*mg, *eg))
    ocb = _ocb_scale(board, sections, endgame_terms)
    scale = fade / 100 * (1 if ocb is None else ocb / 64)   # T3: the OCB multiplier rides on the fade
    offset = ((attack * phase + passer * (MAX_PHASE - phase)) / MAX_PHASE + threat + mop_up) * scale
    return (
        [INDEX[name] for name in names], [mg.get(name, 0) for name in names],
        [eg.get(name, 0) for name in names], phase, offset, scale, drop,
    )


def sample_positions(n=2000, seed=1):
    """Sample one reproducible nonterminal position per capture-biased Chess960 playout."""
    rng = random.Random(seed)
    openings = BOOK.read_text(encoding="ascii").splitlines()
    positions = []
    while len(positions) < n:
        board = chess.Board(rng.choice(openings) + " 0 1", chess960=True)
        for _ in range(rng.randint(6, 120)):
            captures = list(board.generate_legal_captures()) if rng.random() < 0.5 else []
            moves = captures or list(board.legal_moves)
            if not moves:
                break
            board.push(rng.choice(moves))
        if any(board.legal_moves):
            positions.append(board.copy(stack=False))
    return positions
