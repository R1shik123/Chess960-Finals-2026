"""
YSL TWIZZY: Chessbot League 2026 bot.

Every UPPERCASE switch is ON only after a timed SPRT accepted it; versions/CHANGELOG.md has each
decision and its numbers, docs/ENGINE.md explains the parts. Rejected features are deleted,
not kept behind a switch.

What this file must respect (problem statement + starter kit):
  * get_move(board, time_limit) returns a chess.Move from board.legal_moves.
  * board is a python-chess board in Chess960 mode with the full move history.
    In the finals it may be a subclass with different rules, so never rebuild
    it from a FEN and never hard-code the rules: ask the board (legal_moves,
    push/pop, outcome).
  * time_limit is for this move only (0.25 / 0.5 / 1.0 s). The referee starts
    its clock before our process has even rebuilt the board, so we stop well
    short of it.
  * Only this file is submitted: standard library, chess and numpy only; no
    threads, no files, no prints in the final version.

File layout (docs/PLAN.md), one job per section:
  CONSTANTS: SEARCH (B1)  limits, search tunables and feature flags (all UCI options in tests)
  CONSTANTS: EVAL (B2)    evaluation weights and flags
  EVALUATION (B2)         evaluate(board): side to move's view, colour-symmetric
  SEARCH (B1)             tables, ordering, SEE, qsearch, negamax, root, iterative deepening
  ENTRY POINT (B1)        get_move(): deadline, draw guard, forced moves, safe fallback
"""

import gc
import math
import time
from operator import itemgetter

import chess

# Python's cyclic garbage collector paused for 40-80 ms in tests once a big
# table existed, which alone can lose a 0.25 s move. Reference counting still
# frees almost everything; just don't build reference cycles.
gc.disable()


# ===== CONSTANTS: SEARCH =====
# Every UPPERCASE int/float/bool here is a UCI option in tools/uci_bot.py (A/B tests, SPSA).
# Anything derived from them at import is rebuilt by on_options_changed().

# Fractions of time_limit, measured from the moment get_move() is called.
HARD_STOP = 1.0    # share of the limit the search may use; 1.0 since p1-16 (the deadline is time_limit - HARD_MARGIN)
SOFT_STOP = 0.45   # unused since Phase 1 (time can't be banked, so we search up to HARD_STOP); name kept
WARM_UP = 0.15     # seconds of throwaway search at import (p1-16): the arena times import separately (5 s),
                   # so the first real move no longer pays for cold code paths
HARD_MARGIN = 0.060  # seconds the search stops before time_limit (docs/ENGINE.md, "HARD_MARGIN")

MATE = 100_000     # mate in `ply` plies scores MATE - ply
DRAW = 0           # neutral draw score (the search uses draw_score(ply), which adds contempt)
MAX_PLY = 64
INF = 1_000_000
MATE_BOUND = MATE - 1000   # scores beyond this are mates
CONTEMPT = 10      # a draw scores -CONTEMPT for the side that was to move at the root

# Transposition table: 2^18 slots, about 55 MB when full. MUST NOT go above 19 (256 MB limit).
TT_BITS = 18
TT_SIZE = 1 << TT_BITS
TT_MASK = TT_SIZE - 1
EXACT, LOWER, UPPER = 0, 1, 2

# Piece values by type (-, P, N, B, R, Q, K) for move ordering (MVV-LVA), delta pruning and SEE.
SEE_VAL = (0, 100, 320, 330, 500, 900, 20000)

# Test hook: when an int, the search stops after this many nodes (node-limited games in
# tools/sprt.py --nodes, independent of CPU speed). The arena never sets it.
NODE_LIMIT = None

# Search tunables (Appendix B's numbers). Most are used by the Phase 2 bundles.
RFP_DEPTH = 6
RFP_MARGIN = 90
RFP_IMPROVING = 40
NMP_MIN_DEPTH = 3
NMP_BASE = 2       # R = 2 below depth 8 (Heinz 1999: adaptive null-move R)
NMP_DIV = 4
LMR_MIN_DEPTH = 3
LMR_BASE = 0.75
LMR_DIV = 2.25
LMR_SHALLOW = 6     # below this depth a late move is reduced by at most one ply (p1-07)
FUT_DEPTH = 3
FUT_MARGIN = 120
DELTA_MARGIN = 200   # quiescence: skip a capture that can't lift the score to alpha even with this bonus
ASP_WINDOW = 81
IIR_DEPTH = 4

# Phase 2 feature flags: each bundle sets its flag to True when its SPRT accepts it (A/B via UCI).
USE_ASP = True
USE_NMP = True
USE_LMR = True
R2_PARAMS = {}       # R2a: Round 2 values (time_limit >= 0.45 s) of the SPSA parameters: name -> value
USE_TT_KEEP = True   # an UPPER-bound store keeps the slot's old move for the same position (D1, night 2)
USE_RFP = True
USE_FUT = True
USE_SEE = True
USE_IIR = True
DEBUG_TT_EVAL = False     # tools only (D1-057): check every static eval reused from the TT against evaluate()
USE_QS_CHECKS = True      # p1-14: quiet checking moves in the first ply of quiescence (standard chess only)
QS_CHECK_SEE = True       # ... skipping checks whose piece is simply lost (SEE < 0)
QS_CHECK_MARGIN = 453     # ... and only when stand-pat + this margin reaches alpha (10000 = always)

# Root draw guard (BUILD_SPEC 4a): when winning by at least GUARD_SCORE, don't play a move that
# draws at once if another root move scored within GUARD_LOSS of the best.
GUARD_SCORE = 800
GUARD_LOSS = 250

# Day-4 switches (A1 final build plan), each default off until its tests pass.
USE_CLOCK_BATCH = True    # S1: read the clock every CLOCK_BATCH nodes, every node within CLOCK_NEAR s of the deadline
CLOCK_BATCH = 256
CLOCK_NEAR = 0.030
USE_QS_TT = True          # Q1: quiescence probes and stores the main TT (depth-0 entries)
USE_HLMR = False          # Q4: LMR reduces history-good quiets one ply less, history-bad ones one more
LMR_HIST_DIV = 1024
USE_FSEE = False          # Q6: at depth <= 2 (non-PV, after one move) skip captures losing more than FSEE_MARGIN x depth
FSEE_MARGIN = 100
USE_WINCONT = False       # Q7: contempt rises when the previous move's root score was clearly winning
USE_PANIC = False         # P1: a fail-low at depth >= 5 moves the deadline to limit - PANIC_MARGIN until it recovers
PANIC_DROP = 50
USE_MTEXT = False         # Q9: extend one ply when the null move shows a mate threat (once per path)


# ===== CONSTANTS: EVAL =====
# Track E switches (B1, day 4): own weights, outside W, each default off.
USE_THREATS = False       # E1: own pieces attacked by enemy pawns; hanging pieces
THREAT_MINOR = 30
THREAT_MAJOR = 45
HANGING = 20
USE_PASSER_KING = False   # E2: passed pawns score by both kings' distance to their stop square
PASSER_KING = 2
USE_SHELTER960 = False    # E3: Chess960-aware king shelter
CASTLE_CENTER = 10        # ... extra per castling right while the king is still on the d or e file
KFILE_SEMI = 10           # ... king-side file with no own pawn while the enemy has a rook or queen
KFILE_OPEN = 20           # ... the same file with no pawns at all
ROOK_TRAPPED = 40         # ... rook behind its own king on the back rank, no castling rights left
# E4 king-relative tables (B1, trained by tools/e4_train.py on our own search labels, frozen eval): for each side,
# its king square (flipped for Black, files mirrored when the king is on e-h) picks a row of U; every piece, seen
# from that side (own / enemy x 6 types, same square transform, files folded to a-d) picks a row of V; the term is
# sum_r U[kc][r][phase] * V[type * 32 + sq32][r] // 4096, White's sum minus Black's. Own constants, outside W.
USE_KREL = False
KREL_RANK = 4
KREL_U = (
    67,70,34,42,119,87,-68,-88,194,53,249,122,193,83,-193,-50,189,-6,-115,-25,160,-43,-244,-149,185,-42,-210,-2,224,104,-164,-57,
    19,-6,94,67,98,89,-84,-77,46,60,51,19,48,1,-77,-87,-5,16,9,61,113,125,-88,-69,26,7,27,12,91,134,-20,-55,
    -1,9,3,3,17,22,-20,-26,-6,55,-1,10,20,44,2,-22,11,24,-3,-6,8,27,-7,-44,26,21,10,23,16,52,-8,-24,
    9,18,4,2,6,10,-6,-16,8,20,-3,1,5,-1,-6,-14,2,-6,-2,-14,4,9,-3,-4,0,-21,-3,-26,-2,-9,0,3,
    -2,6,0,2,1,10,-1,-9,0,-8,0,-12,1,-5,-3,-7,-1,-7,0,-6,-1,-7,0,3,-2,-14,-1,-7,0,-7,0,9,
    0,1,0,-4,1,-1,-1,-4,1,-1,1,-3,2,-2,-2,0,-1,-13,-1,-10,-1,-12,-1,7,2,-10,-1,-10,2,0,-2,2,
    -1,-3,0,-2,-1,-4,1,3,-1,-3,-1,-2,-1,-5,0,2,0,9,-1,2,0,0,0,-5,1,2,0,0,1,2,-1,-4,
    0,0,0,-1,0,1,-1,-1,0,1,0,1,0,2,0,-3,0,0,0,0,0,0,0,1,0,-1,0,0,0,0,0,1,
)
KREL_V = (
    0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,-111,-73,-93,90,-90,29,5,102,-90,6,-130,54,-125,29,-53,65,
    -99,-41,-128,131,-67,-55,-103,69,-70,-98,-53,83,-86,44,-104,71,-76,-48,-102,94,-73,-24,-68,69,-45,-30,-76,52,-40,18,-67,105,
    -62,-2,-69,76,-87,-79,-88,77,-63,-66,-80,107,-31,-41,-58,40,-49,51,-54,57,-55,-6,-59,62,-11,1,-37,32,-74,-38,-83,98,
    -40,17,-45,57,-29,-14,-30,40,-7,3,-12,16,-22,-11,-26,28,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
    6,-15,7,20,12,-26,3,10,7,25,22,-30,33,12,20,-20,14,-3,16,-16,-35,-3,-29,39,-5,30,4,22,-10,2,-11,-4,
    6,-17,8,-11,-8,-26,12,30,6,-14,13,-14,31,-38,42,-22,0,41,9,13,-6,-13,19,-12,-32,-16,-35,1,-15,-2,16,13,
    37,39,54,-44,-11,46,-13,9,-6,9,-4,8,-22,17,-2,-4,0,-19,13,3,4,-22,0,-5,-13,15,4,3,4,0,1,-10,
    -8,-3,-15,12,-4,-16,-1,7,-4,13,-6,8,-8,-7,-16,1,5,0,4,-8,-11,8,-12,14,-6,3,-6,5,-15,-2,-20,18,
    28,-11,43,-27,25,26,46,-24,38,25,1,-38,-11,14,14,-2,31,-15,43,-40,15,29,22,-20,15,53,19,-4,3,-57,-9,-6,
    -20,-4,-9,14,6,-38,-3,-6,9,43,11,-3,-38,16,-32,13,-22,-19,-20,28,4,-36,11,-9,-11,-10,-10,9,-15,-6,9,9,
    -28,-5,-32,35,-30,0,-38,45,-24,31,-23,26,-42,40,-24,27,15,-30,3,-27,5,7,3,-5,-7,-2,-12,0,7,19,16,-11,
    -10,17,-12,6,19,-2,22,-21,11,5,16,-13,3,19,4,-8,-1,12,4,5,-1,3,-4,3,-15,-10,-14,15,0,-7,-7,-1,
    -49,-151,18,36,-25,-24,-41,9,-9,-33,28,30,8,11,-23,-22,-6,4,-4,6,-15,3,-17,33,-10,-34,-13,16,-34,-5,-38,34,
    9,8,14,-9,-8,79,-38,18,-8,-27,-15,-4,-15,-18,-17,12,-12,23,-9,16,1,53,-3,1,-29,-40,-14,18,-8,-5,-18,5,
    5,-24,7,-5,0,1,-3,5,-23,-8,-32,27,-11,-5,-17,6,8,18,5,-7,-11,-7,-10,8,0,0,6,-1,-3,11,-6,6,
    2,28,1,2,4,15,9,-6,-11,12,1,14,1,18,1,-2,3,-5,7,-13,7,11,21,-24,-3,2,1,-1,-3,0,-5,9,
    26,-81,34,-31,32,9,46,-16,36,35,5,-39,26,69,23,-10,30,8,46,-33,35,-1,37,-23,39,29,22,-50,31,3,26,-22,
    5,56,-5,-17,-10,-24,-15,-7,-4,21,-13,5,-17,26,-17,23,7,-27,-1,-15,-11,48,-5,3,-3,-3,4,-13,-1,-13,1,-9,
    33,-29,34,-46,-25,-5,-17,22,-3,45,-4,-1,-38,30,-19,33,10,27,18,-11,5,58,18,3,7,25,19,-13,-43,4,-42,39,
    -12,25,-1,11,-5,8,3,2,4,24,11,-14,-12,16,-1,6,14,-6,21,-20,3,4,7,-7,2,-5,-2,-5,5,-4,3,-6,
    -1,0,-2,0,20,22,18,-20,-38,23,-33,46,-28,24,-9,10,1,23,27,-23,-2,2,3,2,1,8,26,-17,-2,-3,-14,5,
    0,0,2,-3,-14,-3,-10,6,2,0,2,-4,-3,-2,-4,2,-2,0,-1,2,-2,0,0,2,0,0,0,0,1,1,0,0,
    0,0,0,0,0,-1,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,-2,-1,-1,1,0,0,0,0,
    0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
    0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,39,9,64,-59,21,33,42,-27,1,-4,12,-19,5,4,29,-24,
    9,11,49,-41,32,0,35,-45,8,58,43,-24,41,44,84,-65,49,46,84,-62,48,69,75,-29,19,-4,61,-68,11,41,35,-40,
    42,-17,61,-62,52,-10,9,-47,43,-32,14,-130,11,-8,67,-71,49,76,129,-84,4,34,20,-66,41,-43,11,-68,16,-38,57,-39,
    55,53,119,-132,17,22,84,-45,36,-37,79,-49,66,-4,106,-35,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
    -1,-6,-3,4,10,-6,9,-11,4,2,5,-5,16,12,18,-18,10,31,10,-11,4,25,2,-7,-4,13,12,-1,8,7,15,-3,
    6,42,-7,-2,-5,21,-20,11,-10,-18,-4,26,-2,11,-5,8,-26,-2,-42,31,13,20,18,-13,6,29,-6,1,30,-27,-2,-22,
    -10,-13,-15,1,-18,-14,-27,25,36,-12,28,-14,10,10,-4,-23,-8,29,-12,5,-8,-8,6,18,-13,-40,13,20,34,-14,12,-52,
    -16,-13,-21,14,42,17,32,-45,-12,18,17,8,-8,-25,-18,-13,-19,39,-10,17,11,30,16,-15,-38,17,-20,58,-26,-10,-9,8,
    4,-7,5,-3,4,-3,2,-7,10,8,14,-9,0,1,2,-2,9,1,10,-6,-14,25,-18,18,-10,1,-10,8,0,7,-1,12,
    -17,-16,-9,17,-21,4,-9,25,-9,8,1,7,-21,-6,-24,25,21,40,28,-24,38,9,29,-69,28,-35,39,-28,39,-57,19,-32,
    27,-24,21,-38,-14,12,-5,18,-8,-43,14,6,3,-1,-3,11,21,-38,12,-22,-14,-11,-12,15,35,-21,-33,-53,-12,-50,-1,15,
    -31,2,-34,46,-4,19,-5,-5,2,9,14,5,-2,-52,15,6,-38,-15,-27,44,-51,8,-34,63,-31,-11,-30,21,-6,32,-27,0,
    -13,2,-17,11,-15,5,-9,21,-5,-8,-9,12,-1,7,11,-7,-7,5,-13,18,-13,-13,2,20,-1,-13,0,2,-5,20,11,7,
    -9,-4,-14,16,15,27,4,-6,-6,-9,-9,5,-3,-12,7,0,-2,12,-2,0,-3,-6,-5,-2,21,6,24,-28,1,-8,6,-5,
    16,-6,15,-16,10,-7,17,-4,19,11,19,-13,7,-10,18,-11,-7,15,-16,10,27,-54,37,-40,10,29,14,-1,-5,-30,-7,-12,
    -3,12,-9,-1,13,16,20,-30,-23,35,4,14,22,-41,12,-38,3,58,-14,-45,10,36,30,4,-13,-6,3,31,-6,25,36,-40,
    -23,14,-23,30,-3,21,-4,5,-5,2,-2,6,-1,5,-2,2,-3,74,2,26,8,29,-13,-16,-7,-4,-9,15,-4,-18,-12,-2,
    -27,-14,-29,24,-18,9,-15,27,-19,2,-28,22,33,6,32,-28,-48,-12,-44,56,21,25,21,-15,15,2,16,0,4,-33,2,-4,
    4,45,5,8,2,-17,-13,-3,8,4,-1,-2,-4,9,-14,11,12,23,9,2,0,15,17,5,11,-10,20,0,21,-10,23,-25,
    -44,17,-46,51,-14,-38,-17,8,-7,31,-13,15,-13,-1,-23,-7,-26,-32,-34,29,-24,-26,-39,17,-31,28,-31,16,6,-9,15,11,
    0,0,2,0,-1,0,0,1,0,0,1,0,0,0,1,0,0,0,1,0,0,0,-1,1,1,1,1,0,0,-1,-1,0,
    0,3,5,2,0,0,-5,1,0,0,-9,9,1,-3,-2,1,0,0,-2,1,1,4,-2,1,2,3,1,-4,-3,0,-2,0,
    3,6,13,-7,4,5,13,-2,-4,3,6,-2,2,4,1,-9,-14,-19,-21,18,5,-5,-1,-5,4,1,-9,0,2,-6,36,-16,
    -20,-22,-28,33,-23,6,11,20,-19,-17,-11,-2,6,25,10,-17,-20,61,4,22,-25,30,-30,-9,11,-23,5,-14,21,37,18,-12,
)
USE_CORRIDOR = False      # E6: pieces standing where castling needs empty squares, per right still held
CORRIDOR_BLOCK = 6
USE_DEVDEF = False        # E7: development deficit (opponent's developed minors - own >= 2), squared
DEVDEF = 3
USE_EVAL_A4 = True
USE_EVAL_A5 = True
USE_EVAL_A6 = True
USE_EVAL_A7 = True
USE_EVAL_A8 = True
PAWN_HASH_MAX = 1 << 15

_SYMBOLS = "-PNBRQK"
_FULL = chess.BB_ALL
_FILE_A, _FILE_H = chess.BB_FILES[0], chess.BB_FILES[7]
_NA, _KA, _SQ = chess.BB_KNIGHT_ATTACKS, chess.BB_KING_ATTACKS, chess.BB_SQUARES
_DA, _DM = chess.BB_DIAG_ATTACKS, chess.BB_DIAG_MASKS
_RA, _RM = chess.BB_RANK_ATTACKS, chess.BB_RANK_MASKS
_FA, _FM = chess.BB_FILE_ATTACKS, chess.BB_FILE_MASKS

def _pst(pt, sq, endgame):
    """Piece-square bonus for a WHITE piece of type pt on sq (Appendix A2 formulas).

    cd is the distance from the centre (0 in the middle four squares, 6 in a corner):
    most pieces like the centre, pawns like to advance, the king hides in the middlegame
    and centralises in the endgame."""
    f, r = sq & 7, sq >> 3
    cd = max(3 - f, f - 4) + max(3 - r, r - 4)
    if pt == chess.PAWN:
        if endgame:
            return (0, 0, 8, 16, 30, 55, 95, 0)[r]
        v = (0, 0, 4, 8, 16, 30, 55, 0)[r]
        if r in (3, 4):
            v += 10 if f in (3, 4) else 5 if f in (2, 5) else 0
        return v
    if pt == chess.KNIGHT:
        return 24 - 8 * cd
    if pt == chess.BISHOP:
        if endgame:
            return 10 - 3 * cd
        return 12 - 4 * cd + (8 if f == r or f + r == 7 else 0)   # long diagonals
    if pt == chess.ROOK:
        if endgame:
            return 10 if r == 6 else 0
        return (16 if r == 6 else 0) + (6 if f in (3, 4) else 0)
    if pt == chess.QUEEN:
        if endgame:
            return 12 - 4 * cd
        return 0 if r == 0 else 4 - 2 * cd
    if endgame:                                                     # king
        return 30 - 10 * cd
    if r == 0:
        return 20 if f in (0, 1, 2, 6, 7) else 0
    return -10 if r == 1 else -30 - 12 * (r - 2)


def _seed_weights():
    """Seed our Appendix A weights under the canonical tracing names."""
    weights = {
        "TEMPO": 10, "SHELTER_PAWN_MG": 10, "SHELTER_OPEN_MG": -15,
        "CASTLE_RIGHTS_MG": 10, "UNDEVELOPED_MG": -10,
    }
    phase_seeds = (
        ("MG", (90, 320, 335, 470, 950), (-10, -10, 30, 25, 12), (5, 10, 15, 25, 40, 60), (4, 4, 2, 1)),
        ("EG", (115, 305, 325, 520, 960), (-20, -15, 50, 10, 6), (10, 20, 35, 55, 85, 130), (4, 5, 4, 2)),
    )
    for phase, material, structure, passed, mobility in phase_seeds:
        for symbol, value in zip(_SYMBOLS[1:6], material):
            weights[f"MAT_{phase}[{symbol}]"] = value
        for pt in chess.PIECE_TYPES:
            for sq, name in enumerate(chess.SQUARE_NAMES):
                weights[f"PST_{phase}[{_SYMBOLS[pt]}][{name}]"] = _pst(pt, sq, phase == "EG")
        for name, value in zip(("DOUBLED", "ISOLATED", "BISHOP_PAIR", "ROOK_OPEN", "ROOK_SEMI"), structure):
            weights[f"{name}_{phase}"] = value
        for rank, value in enumerate(passed, 1):
            weights[f"PASSED_{phase}[{rank}]"] = value
        for symbol, value in zip("NBRQ", mobility):
            weights[f"MOB_{phase}[{symbol}]"] = value
    return weights


W = {
    'MAT_MG[P]': 90,
    'MAT_MG[N]': 320,
    'MAT_MG[B]': 335,
    'MAT_MG[R]': 470,
    'MAT_MG[Q]': 950,
    'PST_MG[P][a1]': 0,
    'PST_MG[P][b1]': 0,
    'PST_MG[P][c1]': 0,
    'PST_MG[P][d1]': 0,
    'PST_MG[P][e1]': 0,
    'PST_MG[P][f1]': 0,
    'PST_MG[P][g1]': 0,
    'PST_MG[P][h1]': 0,
    'PST_MG[P][a2]': -29,
    'PST_MG[P][b2]': -20,
    'PST_MG[P][c2]': -6,
    'PST_MG[P][d2]': -16,
    'PST_MG[P][e2]': -16,
    'PST_MG[P][f2]': -6,
    'PST_MG[P][g2]': -20,
    'PST_MG[P][h2]': -29,
    'PST_MG[P][a3]': -22,
    'PST_MG[P][b3]': -11,
    'PST_MG[P][c3]': -4,
    'PST_MG[P][d3]': -8,
    'PST_MG[P][e3]': -8,
    'PST_MG[P][f3]': -4,
    'PST_MG[P][g3]': -11,
    'PST_MG[P][h3]': -22,
    'PST_MG[P][a4]': -22,
    'PST_MG[P][b4]': -16,
    'PST_MG[P][c4]': 3,
    'PST_MG[P][d4]': 2,
    'PST_MG[P][e4]': 2,
    'PST_MG[P][f4]': 3,
    'PST_MG[P][g4]': -16,
    'PST_MG[P][h4]': -22,
    'PST_MG[P][a5]': -8,
    'PST_MG[P][b5]': -10,
    'PST_MG[P][c5]': 15,
    'PST_MG[P][d5]': 21,
    'PST_MG[P][e5]': 21,
    'PST_MG[P][f5]': 15,
    'PST_MG[P][g5]': -10,
    'PST_MG[P][h5]': -8,
    'PST_MG[P][a6]': 1,
    'PST_MG[P][b6]': 28,
    'PST_MG[P][c6]': 31,
    'PST_MG[P][d6]': 44,
    'PST_MG[P][e6]': 44,
    'PST_MG[P][f6]': 31,
    'PST_MG[P][g6]': 28,
    'PST_MG[P][h6]': 1,
    'PST_MG[P][a7]': 72,
    'PST_MG[P][b7]': 106,
    'PST_MG[P][c7]': -12,
    'PST_MG[P][d7]': 35,
    'PST_MG[P][e7]': 35,
    'PST_MG[P][f7]': -12,
    'PST_MG[P][g7]': 106,
    'PST_MG[P][h7]': 72,
    'PST_MG[P][a8]': 0,
    'PST_MG[P][b8]': 0,
    'PST_MG[P][c8]': 0,
    'PST_MG[P][d8]': 0,
    'PST_MG[P][e8]': 0,
    'PST_MG[P][f8]': 0,
    'PST_MG[P][g8]': 0,
    'PST_MG[P][h8]': 0,
    'PST_MG[N][a1]': -21,
    'PST_MG[N][b1]': -16,
    'PST_MG[N][c1]': -7,
    'PST_MG[N][d1]': -8,
    'PST_MG[N][e1]': -8,
    'PST_MG[N][f1]': -7,
    'PST_MG[N][g1]': -16,
    'PST_MG[N][h1]': -21,
    'PST_MG[N][a2]': -19,
    'PST_MG[N][b2]': -12,
    'PST_MG[N][c2]': -11,
    'PST_MG[N][d2]': 1,
    'PST_MG[N][e2]': 1,
    'PST_MG[N][f2]': -11,
    'PST_MG[N][g2]': -12,
    'PST_MG[N][h2]': -19,
    'PST_MG[N][a3]': -19,
    'PST_MG[N][b3]': -7,
    'PST_MG[N][c3]': -8,
    'PST_MG[N][d3]': 2,
    'PST_MG[N][e3]': 2,
    'PST_MG[N][f3]': -8,
    'PST_MG[N][g3]': -7,
    'PST_MG[N][h3]': -19,
    'PST_MG[N][a4]': 1,
    'PST_MG[N][b4]': 0,
    'PST_MG[N][c4]': 22,
    'PST_MG[N][d4]': 14,
    'PST_MG[N][e4]': 14,
    'PST_MG[N][f4]': 22,
    'PST_MG[N][g4]': 0,
    'PST_MG[N][h4]': 1,
    'PST_MG[N][a5]': -1,
    'PST_MG[N][b5]': 11,
    'PST_MG[N][c5]': 17,
    'PST_MG[N][d5]': 31,
    'PST_MG[N][e5]': 31,
    'PST_MG[N][f5]': 17,
    'PST_MG[N][g5]': 11,
    'PST_MG[N][h5]': -1,
    'PST_MG[N][a6]': -13,
    'PST_MG[N][b6]': 28,
    'PST_MG[N][c6]': 46,
    'PST_MG[N][d6]': 64,
    'PST_MG[N][e6]': 64,
    'PST_MG[N][f6]': 46,
    'PST_MG[N][g6]': 28,
    'PST_MG[N][h6]': -13,
    'PST_MG[N][a7]': -33,
    'PST_MG[N][b7]': 4,
    'PST_MG[N][c7]': 27,
    'PST_MG[N][d7]': 14,
    'PST_MG[N][e7]': 14,
    'PST_MG[N][f7]': 27,
    'PST_MG[N][g7]': 4,
    'PST_MG[N][h7]': -33,
    'PST_MG[N][a8]': -97,
    'PST_MG[N][b8]': -30,
    'PST_MG[N][c8]': -4,
    'PST_MG[N][d8]': 75,
    'PST_MG[N][e8]': 75,
    'PST_MG[N][f8]': -4,
    'PST_MG[N][g8]': -30,
    'PST_MG[N][h8]': -97,
    'PST_MG[B][a1]': 6,
    'PST_MG[B][b1]': -6,
    'PST_MG[B][c1]': 2,
    'PST_MG[B][d1]': -2,
    'PST_MG[B][e1]': -2,
    'PST_MG[B][f1]': 2,
    'PST_MG[B][g1]': -6,
    'PST_MG[B][h1]': 6,
    'PST_MG[B][a2]': -5,
    'PST_MG[B][b2]': 9,
    'PST_MG[B][c2]': -6,
    'PST_MG[B][d2]': -2,
    'PST_MG[B][e2]': -2,
    'PST_MG[B][f2]': -6,
    'PST_MG[B][g2]': 9,
    'PST_MG[B][h2]': -5,
    'PST_MG[B][a3]': 1,
    'PST_MG[B][b3]': -8,
    'PST_MG[B][c3]': -5,
    'PST_MG[B][d3]': -2,
    'PST_MG[B][e3]': -2,
    'PST_MG[B][f3]': -5,
    'PST_MG[B][g3]': -8,
    'PST_MG[B][h3]': 1,
    'PST_MG[B][a4]': 3,
    'PST_MG[B][b4]': -17,
    'PST_MG[B][c4]': 0,
    'PST_MG[B][d4]': -6,
    'PST_MG[B][e4]': -6,
    'PST_MG[B][f4]': 0,
    'PST_MG[B][g4]': -17,
    'PST_MG[B][h4]': 3,
    'PST_MG[B][a5]': -8,
    'PST_MG[B][b5]': 4,
    'PST_MG[B][c5]': -1,
    'PST_MG[B][d5]': 19,
    'PST_MG[B][e5]': 19,
    'PST_MG[B][f5]': -1,
    'PST_MG[B][g5]': 4,
    'PST_MG[B][h5]': -8,
    'PST_MG[B][a6]': -23,
    'PST_MG[B][b6]': -5,
    'PST_MG[B][c6]': 15,
    'PST_MG[B][d6]': 11,
    'PST_MG[B][e6]': 11,
    'PST_MG[B][f6]': 15,
    'PST_MG[B][g6]': -5,
    'PST_MG[B][h6]': -23,
    'PST_MG[B][a7]': -32,
    'PST_MG[B][b7]': -29,
    'PST_MG[B][c7]': -41,
    'PST_MG[B][d7]': 9,
    'PST_MG[B][e7]': 9,
    'PST_MG[B][f7]': -41,
    'PST_MG[B][g7]': -29,
    'PST_MG[B][h7]': -32,
    'PST_MG[B][a8]': -63,
    'PST_MG[B][b8]': -52,
    'PST_MG[B][c8]': -91,
    'PST_MG[B][d8]': -75,
    'PST_MG[B][e8]': -75,
    'PST_MG[B][f8]': -91,
    'PST_MG[B][g8]': -52,
    'PST_MG[B][h8]': -63,
    'PST_MG[R][a1]': -37,
    'PST_MG[R][b1]': -19,
    'PST_MG[R][c1]': -14,
    'PST_MG[R][d1]': -5,
    'PST_MG[R][e1]': -6,
    'PST_MG[R][f1]': -14,
    'PST_MG[R][g1]': -10,
    'PST_MG[R][h1]': -30,
    'PST_MG[R][a2]': -46,
    'PST_MG[R][b2]': -41,
    'PST_MG[R][c2]': -23,
    'PST_MG[R][d2]': -20,
    'PST_MG[R][e2]': -17,
    'PST_MG[R][f2]': -13,
    'PST_MG[R][g2]': -18,
    'PST_MG[R][h2]': -51,
    'PST_MG[R][a3]': -17,
    'PST_MG[R][b3]': -20,
    'PST_MG[R][c3]': -41,
    'PST_MG[R][d3]': -28,
    'PST_MG[R][e3]': -44,
    'PST_MG[R][f3]': -40,
    'PST_MG[R][g3]': -22,
    'PST_MG[R][h3]': -30,
    'PST_MG[R][a4]': -34,
    'PST_MG[R][b4]': -44,
    'PST_MG[R][c4]': -38,
    'PST_MG[R][d4]': -52,
    'PST_MG[R][e4]': -62,
    'PST_MG[R][f4]': -43,
    'PST_MG[R][g4]': -40,
    'PST_MG[R][h4]': -19,
    'PST_MG[R][a5]': -22,
    'PST_MG[R][b5]': -19,
    'PST_MG[R][c5]': -23,
    'PST_MG[R][d5]': -8,
    'PST_MG[R][e5]': -13,
    'PST_MG[R][f5]': -14,
    'PST_MG[R][g5]': -72,
    'PST_MG[R][h5]': -40,
    'PST_MG[R][a6]': -20,
    'PST_MG[R][b6]': 0,
    'PST_MG[R][c6]': 37,
    'PST_MG[R][d6]': 37,
    'PST_MG[R][e6]': 11,
    'PST_MG[R][f6]': 4,
    'PST_MG[R][g6]': 1,
    'PST_MG[R][h6]': 10,
    'PST_MG[R][a7]': -1,
    'PST_MG[R][b7]': 13,
    'PST_MG[R][c7]': 8,
    'PST_MG[R][d7]': 89,
    'PST_MG[R][e7]': 9,
    'PST_MG[R][f7]': 6,
    'PST_MG[R][g7]': -16,
    'PST_MG[R][h7]': -3,
    'PST_MG[R][a8]': 33,
    'PST_MG[R][b8]': 26,
    'PST_MG[R][c8]': 25,
    'PST_MG[R][d8]': 75,
    'PST_MG[R][e8]': -28,
    'PST_MG[R][f8]': 18,
    'PST_MG[R][g8]': -50,
    'PST_MG[R][h8]': -39,
    'PST_MG[Q][a1]': 40,
    'PST_MG[Q][b1]': 48,
    'PST_MG[Q][c1]': 61,
    'PST_MG[Q][d1]': 57,
    'PST_MG[Q][e1]': 57,
    'PST_MG[Q][f1]': 61,
    'PST_MG[Q][g1]': 48,
    'PST_MG[Q][h1]': 40,
    'PST_MG[Q][a2]': 36,
    'PST_MG[Q][b2]': 50,
    'PST_MG[Q][c2]': 51,
    'PST_MG[Q][d2]': 62,
    'PST_MG[Q][e2]': 62,
    'PST_MG[Q][f2]': 51,
    'PST_MG[Q][g2]': 50,
    'PST_MG[Q][h2]': 36,
    'PST_MG[Q][a3]': 42,
    'PST_MG[Q][b3]': 42,
    'PST_MG[Q][c3]': 36,
    'PST_MG[Q][d3]': 39,
    'PST_MG[Q][e3]': 39,
    'PST_MG[Q][f3]': 36,
    'PST_MG[Q][g3]': 42,
    'PST_MG[Q][h3]': 42,
    'PST_MG[Q][a4]': 40,
    'PST_MG[Q][b4]': 33,
    'PST_MG[Q][c4]': 33,
    'PST_MG[Q][d4]': 26,
    'PST_MG[Q][e4]': 26,
    'PST_MG[Q][f4]': 33,
    'PST_MG[Q][g4]': 33,
    'PST_MG[Q][h4]': 40,
    'PST_MG[Q][a5]': 33,
    'PST_MG[Q][b5]': 39,
    'PST_MG[Q][c5]': 31,
    'PST_MG[Q][d5]': 42,
    'PST_MG[Q][e5]': 42,
    'PST_MG[Q][f5]': 31,
    'PST_MG[Q][g5]': 39,
    'PST_MG[Q][h5]': 33,
    'PST_MG[Q][a6]': 33,
    'PST_MG[Q][b6]': 39,
    'PST_MG[Q][c6]': 76,
    'PST_MG[Q][d6]': 80,
    'PST_MG[Q][e6]': 80,
    'PST_MG[Q][f6]': 76,
    'PST_MG[Q][g6]': 39,
    'PST_MG[Q][h6]': 33,
    'PST_MG[Q][a7]': 24,
    'PST_MG[Q][b7]': 53,
    'PST_MG[Q][c7]': 19,
    'PST_MG[Q][d7]': 47,
    'PST_MG[Q][e7]': 47,
    'PST_MG[Q][f7]': 19,
    'PST_MG[Q][g7]': 53,
    'PST_MG[Q][h7]': 24,
    'PST_MG[Q][a8]': 39,
    'PST_MG[Q][b8]': 50,
    'PST_MG[Q][c8]': 40,
    'PST_MG[Q][d8]': 15,
    'PST_MG[Q][e8]': 15,
    'PST_MG[Q][f8]': 40,
    'PST_MG[Q][g8]': 50,
    'PST_MG[Q][h8]': 39,
    'PST_MG[K][a1]': 39,
    'PST_MG[K][b1]': 42,
    'PST_MG[K][c1]': 32,
    'PST_MG[K][d1]': 8,
    'PST_MG[K][e1]': 7,
    'PST_MG[K][f1]': 26,
    'PST_MG[K][g1]': 47,
    'PST_MG[K][h1]': 20,
    'PST_MG[K][a2]': 15,
    'PST_MG[K][b2]': 33,
    'PST_MG[K][c2]': 21,
    'PST_MG[K][d2]': -5,
    'PST_MG[K][e2]': 3,
    'PST_MG[K][f2]': 10,
    'PST_MG[K][g2]': 37,
    'PST_MG[K][h2]': 34,
    'PST_MG[K][a3]': 14,
    'PST_MG[K][b3]': -40,
    'PST_MG[K][c3]': -47,
    'PST_MG[K][d3]': -63,
    'PST_MG[K][e3]': -61,
    'PST_MG[K][f3]': -45,
    'PST_MG[K][g3]': -35,
    'PST_MG[K][h3]': -62,
    'PST_MG[K][a4]': -86,
    'PST_MG[K][b4]': -106,
    'PST_MG[K][c4]': -68,
    'PST_MG[K][d4]': -121,
    'PST_MG[K][e4]': -61,
    'PST_MG[K][f4]': -86,
    'PST_MG[K][g4]': -47,
    'PST_MG[K][h4]': -25,
    'PST_MG[K][a5]': -112,
    'PST_MG[K][b5]': 23,
    'PST_MG[K][c5]': -99,
    'PST_MG[K][d5]': -112,
    'PST_MG[K][e5]': -124,
    'PST_MG[K][f5]': -103,
    'PST_MG[K][g5]': -12,
    'PST_MG[K][h5]': -128,
    'PST_MG[K][a6]': -93,
    'PST_MG[K][b6]': 5,
    'PST_MG[K][c6]': 22,
    'PST_MG[K][d6]': -12,
    'PST_MG[K][e6]': -119,
    'PST_MG[K][f6]': 20,
    'PST_MG[K][g6]': 5,
    'PST_MG[K][h6]': -107,
    'PST_MG[K][a7]': -144,
    'PST_MG[K][b7]': -17,
    'PST_MG[K][c7]': -145,
    'PST_MG[K][d7]': -114,
    'PST_MG[K][e7]': -110,
    'PST_MG[K][f7]': 4,
    'PST_MG[K][g7]': -110,
    'PST_MG[K][h7]': -28,
    'PST_MG[K][a8]': -110,
    'PST_MG[K][b8]': -142,
    'PST_MG[K][c8]': -36,
    'PST_MG[K][d8]': -45,
    'PST_MG[K][e8]': -31,
    'PST_MG[K][f8]': -3,
    'PST_MG[K][g8]': -18,
    'PST_MG[K][h8]': -29,
    'MOB_MG[N]': 6,
    'MOB_MG[B]': 7,
    'MOB_MG[R]': 5,
    'MOB_MG[Q]': 5,
    'DOUBLED_MG': -9,
    'ISOLATED_MG': -13,
    'BISHOP_PAIR_MG': 43,
    'ROOK_OPEN_MG': 47,
    'ROOK_SEMI_MG': 18,
    'PASSED_MG[1]': 6,
    'PASSED_MG[2]': -2,
    'PASSED_MG[3]': -3,
    'PASSED_MG[4]': 9,
    'PASSED_MG[5]': 30,
    'PASSED_MG[6]': 23,
    'SHELTER_PAWN_MG': 6,
    'SHELTER_OPEN_MG': -16,
    'CASTLE_RIGHTS_MG': 7,
    'UNDEVELOPED_MG': -9,
    'MAT_EG[P]': 115,
    'MAT_EG[N]': 305,
    'MAT_EG[B]': 325,
    'MAT_EG[R]': 520,
    'MAT_EG[Q]': 960,
    'PST_EG[P][a1]': 0,
    'PST_EG[P][b1]': 0,
    'PST_EG[P][c1]': 0,
    'PST_EG[P][d1]': 0,
    'PST_EG[P][e1]': 0,
    'PST_EG[P][f1]': 0,
    'PST_EG[P][g1]': 0,
    'PST_EG[P][h1]': 0,
    'PST_EG[P][a2]': 11,
    'PST_EG[P][b2]': 0,
    'PST_EG[P][c2]': -4,
    'PST_EG[P][d2]': 0,
    'PST_EG[P][e2]': 0,
    'PST_EG[P][f2]': -4,
    'PST_EG[P][g2]': 0,
    'PST_EG[P][h2]': 11,
    'PST_EG[P][a3]': 8,
    'PST_EG[P][b3]': 3,
    'PST_EG[P][c3]': -13,
    'PST_EG[P][d3]': -7,
    'PST_EG[P][e3]': -7,
    'PST_EG[P][f3]': -13,
    'PST_EG[P][g3]': 3,
    'PST_EG[P][h3]': 8,
    'PST_EG[P][a4]': 17,
    'PST_EG[P][b4]': 0,
    'PST_EG[P][c4]': -8,
    'PST_EG[P][d4]': -13,
    'PST_EG[P][e4]': -13,
    'PST_EG[P][f4]': -8,
    'PST_EG[P][g4]': 0,
    'PST_EG[P][h4]': 17,
    'PST_EG[P][a5]': 31,
    'PST_EG[P][b5]': 27,
    'PST_EG[P][c5]': 13,
    'PST_EG[P][d5]': -6,
    'PST_EG[P][e5]': -6,
    'PST_EG[P][f5]': 13,
    'PST_EG[P][g5]': 27,
    'PST_EG[P][h5]': 31,
    'PST_EG[P][a6]': 55,
    'PST_EG[P][b6]': 55,
    'PST_EG[P][c6]': 17,
    'PST_EG[P][d6]': -1,
    'PST_EG[P][e6]': -1,
    'PST_EG[P][f6]': 17,
    'PST_EG[P][g6]': 55,
    'PST_EG[P][h6]': 55,
    'PST_EG[P][a7]': 104,
    'PST_EG[P][b7]': 128,
    'PST_EG[P][c7]': 108,
    'PST_EG[P][d7]': 84,
    'PST_EG[P][e7]': 84,
    'PST_EG[P][f7]': 108,
    'PST_EG[P][g7]': 128,
    'PST_EG[P][h7]': 104,
    'PST_EG[P][a8]': 0,
    'PST_EG[P][b8]': 0,
    'PST_EG[P][c8]': 0,
    'PST_EG[P][d8]': 0,
    'PST_EG[P][e8]': 0,
    'PST_EG[P][f8]': 0,
    'PST_EG[P][g8]': 0,
    'PST_EG[P][h8]': 0,
    'PST_EG[N][a1]': -23,
    'PST_EG[N][b1]': -7,
    'PST_EG[N][c1]': -9,
    'PST_EG[N][d1]': 29,
    'PST_EG[N][e1]': 29,
    'PST_EG[N][f1]': -9,
    'PST_EG[N][g1]': -7,
    'PST_EG[N][h1]': -23,
    'PST_EG[N][a2]': 12,
    'PST_EG[N][b2]': 13,
    'PST_EG[N][c2]': 21,
    'PST_EG[N][d2]': 6,
    'PST_EG[N][e2]': 6,
    'PST_EG[N][f2]': 21,
    'PST_EG[N][g2]': 13,
    'PST_EG[N][h2]': 12,
    'PST_EG[N][a3]': 13,
    'PST_EG[N][b3]': 9,
    'PST_EG[N][c3]': 24,
    'PST_EG[N][d3]': 34,
    'PST_EG[N][e3]': 34,
    'PST_EG[N][f3]': 24,
    'PST_EG[N][g3]': 9,
    'PST_EG[N][h3]': 13,
    'PST_EG[N][a4]': 31,
    'PST_EG[N][b4]': 22,
    'PST_EG[N][c4]': 23,
    'PST_EG[N][d4]': 31,
    'PST_EG[N][e4]': 31,
    'PST_EG[N][f4]': 23,
    'PST_EG[N][g4]': 22,
    'PST_EG[N][h4]': 31,
    'PST_EG[N][a5]': -4,
    'PST_EG[N][b5]': 33,
    'PST_EG[N][c5]': 30,
    'PST_EG[N][d5]': 32,
    'PST_EG[N][e5]': 32,
    'PST_EG[N][f5]': 30,
    'PST_EG[N][g5]': 33,
    'PST_EG[N][h5]': -4,
    'PST_EG[N][a6]': -28,
    'PST_EG[N][b6]': 8,
    'PST_EG[N][c6]': 5,
    'PST_EG[N][d6]': 6,
    'PST_EG[N][e6]': 6,
    'PST_EG[N][f6]': 5,
    'PST_EG[N][g6]': 8,
    'PST_EG[N][h6]': -28,
    'PST_EG[N][a7]': 47,
    'PST_EG[N][b7]': 16,
    'PST_EG[N][c7]': 29,
    'PST_EG[N][d7]': 33,
    'PST_EG[N][e7]': 33,
    'PST_EG[N][f7]': 29,
    'PST_EG[N][g7]': 16,
    'PST_EG[N][h7]': 47,
    'PST_EG[N][a8]': -81,
    'PST_EG[N][b8]': -36,
    'PST_EG[N][c8]': 31,
    'PST_EG[N][d8]': -49,
    'PST_EG[N][e8]': -49,
    'PST_EG[N][f8]': 31,
    'PST_EG[N][g8]': -36,
    'PST_EG[N][h8]': -81,
    'PST_EG[B][a1]': -23,
    'PST_EG[B][b1]': -7,
    'PST_EG[B][c1]': 9,
    'PST_EG[B][d1]': 19,
    'PST_EG[B][e1]': 19,
    'PST_EG[B][f1]': 9,
    'PST_EG[B][g1]': -7,
    'PST_EG[B][h1]': -23,
    'PST_EG[B][a2]': 13,
    'PST_EG[B][b2]': -4,
    'PST_EG[B][c2]': 14,
    'PST_EG[B][d2]': 14,
    'PST_EG[B][e2]': 14,
    'PST_EG[B][f2]': 14,
    'PST_EG[B][g2]': -4,
    'PST_EG[B][h2]': 13,
    'PST_EG[B][a3]': 6,
    'PST_EG[B][b3]': 44,
    'PST_EG[B][c3]': 38,
    'PST_EG[B][d3]': 32,
    'PST_EG[B][e3]': 32,
    'PST_EG[B][f3]': 38,
    'PST_EG[B][g3]': 44,
    'PST_EG[B][h3]': 6,
    'PST_EG[B][a4]': 6,
    'PST_EG[B][b4]': 25,
    'PST_EG[B][c4]': 39,
    'PST_EG[B][d4]': 29,
    'PST_EG[B][e4]': 29,
    'PST_EG[B][f4]': 39,
    'PST_EG[B][g4]': 25,
    'PST_EG[B][h4]': 6,
    'PST_EG[B][a5]': 37,
    'PST_EG[B][b5]': 33,
    'PST_EG[B][c5]': 24,
    'PST_EG[B][d5]': 29,
    'PST_EG[B][e5]': 29,
    'PST_EG[B][f5]': 24,
    'PST_EG[B][g5]': 33,
    'PST_EG[B][h5]': 37,
    'PST_EG[B][a6]': 34,
    'PST_EG[B][b6]': 33,
    'PST_EG[B][c6]': 20,
    'PST_EG[B][d6]': 30,
    'PST_EG[B][e6]': 30,
    'PST_EG[B][f6]': 20,
    'PST_EG[B][g6]': 33,
    'PST_EG[B][h6]': 34,
    'PST_EG[B][a7]': 15,
    'PST_EG[B][b7]': 50,
    'PST_EG[B][c7]': 38,
    'PST_EG[B][d7]': 4,
    'PST_EG[B][e7]': 4,
    'PST_EG[B][f7]': 38,
    'PST_EG[B][g7]': 50,
    'PST_EG[B][h7]': 15,
    'PST_EG[B][a8]': 33,
    'PST_EG[B][b8]': 51,
    'PST_EG[B][c8]': 55,
    'PST_EG[B][d8]': 50,
    'PST_EG[B][e8]': 50,
    'PST_EG[B][f8]': 55,
    'PST_EG[B][g8]': 51,
    'PST_EG[B][h8]': 33,
    'PST_EG[R][a1]': 44,
    'PST_EG[R][b1]': 32,
    'PST_EG[R][c1]': 34,
    'PST_EG[R][d1]': 31,
    'PST_EG[R][e1]': 34,
    'PST_EG[R][f1]': 39,
    'PST_EG[R][g1]': 33,
    'PST_EG[R][h1]': 32,
    'PST_EG[R][a2]': 47,
    'PST_EG[R][b2]': 54,
    'PST_EG[R][c2]': 61,
    'PST_EG[R][d2]': 62,
    'PST_EG[R][e2]': 46,
    'PST_EG[R][f2]': 50,
    'PST_EG[R][g2]': 55,
    'PST_EG[R][h2]': 49,
    'PST_EG[R][a3]': 51,
    'PST_EG[R][b3]': 54,
    'PST_EG[R][c3]': 58,
    'PST_EG[R][d3]': 60,
    'PST_EG[R][e3]': 66,
    'PST_EG[R][f3]': 63,
    'PST_EG[R][g3]': 56,
    'PST_EG[R][h3]': 51,
    'PST_EG[R][a4]': 57,
    'PST_EG[R][b4]': 67,
    'PST_EG[R][c4]': 78,
    'PST_EG[R][d4]': 74,
    'PST_EG[R][e4]': 76,
    'PST_EG[R][f4]': 78,
    'PST_EG[R][g4]': 70,
    'PST_EG[R][h4]': 73,
    'PST_EG[R][a5]': 77,
    'PST_EG[R][b5]': 73,
    'PST_EG[R][c5]': 85,
    'PST_EG[R][d5]': 84,
    'PST_EG[R][e5]': 75,
    'PST_EG[R][f5]': 54,
    'PST_EG[R][g5]': 101,
    'PST_EG[R][h5]': 78,
    'PST_EG[R][a6]': 90,
    'PST_EG[R][b6]': 70,
    'PST_EG[R][c6]': 80,
    'PST_EG[R][d6]': 41,
    'PST_EG[R][e6]': 65,
    'PST_EG[R][f6]': 76,
    'PST_EG[R][g6]': 58,
    'PST_EG[R][h6]': 64,
    'PST_EG[R][a7]': 67,
    'PST_EG[R][b7]': 68,
    'PST_EG[R][c7]': 64,
    'PST_EG[R][d7]': 37,
    'PST_EG[R][e7]': 64,
    'PST_EG[R][f7]': 78,
    'PST_EG[R][g7]': 84,
    'PST_EG[R][h7]': 64,
    'PST_EG[R][a8]': 56,
    'PST_EG[R][b8]': 50,
    'PST_EG[R][c8]': 53,
    'PST_EG[R][d8]': 58,
    'PST_EG[R][e8]': 73,
    'PST_EG[R][f8]': 61,
    'PST_EG[R][g8]': 85,
    'PST_EG[R][h8]': 83,
    'PST_EG[Q][a1]': -16,
    'PST_EG[Q][b1]': 13,
    'PST_EG[Q][c1]': 19,
    'PST_EG[Q][d1]': 28,
    'PST_EG[Q][e1]': 28,
    'PST_EG[Q][f1]': 19,
    'PST_EG[Q][g1]': 13,
    'PST_EG[Q][h1]': -16,
    'PST_EG[Q][a2]': 72,
    'PST_EG[Q][b2]': 32,
    'PST_EG[Q][c2]': 39,
    'PST_EG[Q][d2]': 40,
    'PST_EG[Q][e2]': 40,
    'PST_EG[Q][f2]': 39,
    'PST_EG[Q][g2]': 32,
    'PST_EG[Q][h2]': 72,
    'PST_EG[Q][a3]': 45,
    'PST_EG[Q][b3]': 66,
    'PST_EG[Q][c3]': 93,
    'PST_EG[Q][d3]': 91,
    'PST_EG[Q][e3]': 91,
    'PST_EG[Q][f3]': 93,
    'PST_EG[Q][g3]': 66,
    'PST_EG[Q][h3]': 45,
    'PST_EG[Q][a4]': 89,
    'PST_EG[Q][b4]': 102,
    'PST_EG[Q][c4]': 99,
    'PST_EG[Q][d4]': 120,
    'PST_EG[Q][e4]': 120,
    'PST_EG[Q][f4]': 99,
    'PST_EG[Q][g4]': 102,
    'PST_EG[Q][h4]': 89,
    'PST_EG[Q][a5]': 91,
    'PST_EG[Q][b5]': 108,
    'PST_EG[Q][c5]': 122,
    'PST_EG[Q][d5]': 115,
    'PST_EG[Q][e5]': 115,
    'PST_EG[Q][f5]': 122,
    'PST_EG[Q][g5]': 108,
    'PST_EG[Q][h5]': 91,
    'PST_EG[Q][a6]': 99,
    'PST_EG[Q][b6]': 103,
    'PST_EG[Q][c6]': 108,
    'PST_EG[Q][d6]': 114,
    'PST_EG[Q][e6]': 114,
    'PST_EG[Q][f6]': 108,
    'PST_EG[Q][g6]': 103,
    'PST_EG[Q][h6]': 99,
    'PST_EG[Q][a7]': 88,
    'PST_EG[Q][b7]': 89,
    'PST_EG[Q][c7]': 88,
    'PST_EG[Q][d7]': 112,
    'PST_EG[Q][e7]': 112,
    'PST_EG[Q][f7]': 88,
    'PST_EG[Q][g7]': 89,
    'PST_EG[Q][h7]': 88,
    'PST_EG[Q][a8]': 92,
    'PST_EG[Q][b8]': 74,
    'PST_EG[Q][c8]': 55,
    'PST_EG[Q][d8]': 84,
    'PST_EG[Q][e8]': 84,
    'PST_EG[Q][f8]': 55,
    'PST_EG[Q][g8]': 74,
    'PST_EG[Q][h8]': 92,
    'PST_EG[K][a1]': -81,
    'PST_EG[K][b1]': -61,
    'PST_EG[K][c1]': -49,
    'PST_EG[K][d1]': -49,
    'PST_EG[K][e1]': -54,
    'PST_EG[K][f1]': -55,
    'PST_EG[K][g1]': -61,
    'PST_EG[K][h1]': -84,
    'PST_EG[K][a2]': -38,
    'PST_EG[K][b2]': -38,
    'PST_EG[K][c2]': -16,
    'PST_EG[K][d2]': -7,
    'PST_EG[K][e2]': -11,
    'PST_EG[K][f2]': -15,
    'PST_EG[K][g2]': -29,
    'PST_EG[K][h2]': -48,
    'PST_EG[K][a3]': -28,
    'PST_EG[K][b3]': 10,
    'PST_EG[K][c3]': 8,
    'PST_EG[K][d3]': 8,
    'PST_EG[K][e3]': 12,
    'PST_EG[K][f3]': -2,
    'PST_EG[K][g3]': 5,
    'PST_EG[K][h3]': -31,
    'PST_EG[K][a4]': 7,
    'PST_EG[K][b4]': 28,
    'PST_EG[K][c4]': 27,
    'PST_EG[K][d4]': 45,
    'PST_EG[K][e4]': 19,
    'PST_EG[K][f4]': 20,
    'PST_EG[K][g4]': 7,
    'PST_EG[K][h4]': -13,
    'PST_EG[K][a5]': 20,
    'PST_EG[K][b5]': 14,
    'PST_EG[K][c5]': 52,
    'PST_EG[K][d5]': 50,
    'PST_EG[K][e5]': 56,
    'PST_EG[K][f5]': 34,
    'PST_EG[K][g5]': -5,
    'PST_EG[K][h5]': 31,
    'PST_EG[K][a6]': 53,
    'PST_EG[K][b6]': 28,
    'PST_EG[K][c6]': 10,
    'PST_EG[K][d6]': 46,
    'PST_EG[K][e6]': 79,
    'PST_EG[K][f6]': 6,
    'PST_EG[K][g6]': 29,
    'PST_EG[K][h6]': 48,
    'PST_EG[K][a7]': 60,
    'PST_EG[K][b7]': 24,
    'PST_EG[K][c7]': 97,
    'PST_EG[K][d7]': 58,
    'PST_EG[K][e7]': 58,
    'PST_EG[K][f7]': 29,
    'PST_EG[K][g7]': 101,
    'PST_EG[K][h7]': 23,
    'PST_EG[K][a8]': -33,
    'PST_EG[K][b8]': 26,
    'PST_EG[K][c8]': 1,
    'PST_EG[K][d8]': -21,
    'PST_EG[K][e8]': 10,
    'PST_EG[K][f8]': -19,
    'PST_EG[K][g8]': 13,
    'PST_EG[K][h8]': -61,
    'MOB_EG[N]': 4,
    'MOB_EG[B]': 5,
    'MOB_EG[R]': 1,
    'MOB_EG[Q]': 7,
    'DOUBLED_EG': -25,
    'ISOLATED_EG': -7,
    'BISHOP_PAIR_EG': 55,
    'ROOK_OPEN_EG': 4,
    'ROOK_SEMI_EG': 34,
    'PASSED_EG[1]': 12,
    'PASSED_EG[2]': 10,
    'PASSED_EG[3]': 44,
    'PASSED_EG[4]': 64,
    'PASSED_EG[5]': 117,
    'PASSED_EG[6]': 153,
    'TEMPO': 7,
}

# Percent scales on whole evaluation terms (A1 D1-066), for SPSA #2: 100 = the weights above unchanged.
# TEMPO (the side-to-move bonus) is also a tunable module constant, set from the weights at import.
EVAL_SCALE_MOB = 100       # piece mobility (A5)
EVAL_SCALE_KING = 100      # king attack: pieces hitting the zone around the enemy king (A5)
EVAL_SCALE_PAWNS = 100     # doubled and isolated pawns (A4)
EVAL_SCALE_PASSED = 100    # passed pawns (A4)
EVAL_SCALE_SHELTER = 100   # pawn shelter in front of the king (A6)

VARIANT_PRESETS = {"crazyhouse": (100, 173, 169, 305, 394), "atomic": (100, 153, 192, 272, 557)}
KOTH_STEP = 40
CHECK_BONUS = 120

# ===== EVALUATION =====

PAWN_HASH = {}
_EVAL_TYPE = chess.Board
_EVAL_VARIANT = "chess"
_EVAL_EXTRAS = False
_EVAL_POCKETS = _EVAL_KOTH = _EVAL_CHECKS = False


def _build_material_tables(preset=None):
    global MG_W, EG_W, MG_B, EG_B, _POCKET_MG, _POCKET_EG

    def material(phase):
        return preset if preset is not None else tuple(W[f"MAT_{phase}[{s}]"] for s in "PNBRQ")

    def table(values, phase):
        rows = [None]
        for symbol, material in zip(_SYMBOLS[1:], (*values, 0)):
            rows.append(tuple(material + W[f"PST_{phase}[{symbol}][{sq}]"] for sq in chess.SQUARE_NAMES))
        return tuple(rows)

    _POCKET_MG, _POCKET_EG = material("MG"), material("EG")
    MG_W, EG_W = table(_POCKET_MG, "MG"), table(_POCKET_EG, "EG")
    MG_B = (None,) + tuple(tuple(row[sq ^ 56] for sq in chess.SQUARES) for row in MG_W[1:])
    EG_B = (None,) + tuple(tuple(row[sq ^ 56] for sq in chess.SQUARES) for row in EG_W[1:])


def _build_eval_tables():
    """Fold material into the PSTs and bind phase weights outside the hot loop."""
    global TEMPO, _DOUBLED, _ISOLATED, _BISHOP_PAIR
    global _ROOK_OPEN, _ROOK_SEMI, _PASSED_MG, _PASSED_EG, _MOB_MG, _MOB_EG
    global _SHELTER_PAWN, _SHELTER_OPEN, _CASTLE_RIGHTS, _UNDEVELOPED

    _build_material_tables(VARIANT_PRESETS.get(_EVAL_VARIANT))
    _DOUBLED, _ISOLATED, _BISHOP_PAIR, _ROOK_OPEN, _ROOK_SEMI = (
        (W[f"{name}_MG"], W[f"{name}_EG"])
        for name in ("DOUBLED", "ISOLATED", "BISHOP_PAIR", "ROOK_OPEN", "ROOK_SEMI")
    )
    _PASSED_MG = (0,) + tuple(W[f"PASSED_MG[{r}]"] for r in range(1, 7)) + (0,)
    _PASSED_EG = (0,) + tuple(W[f"PASSED_EG[{r}]"] for r in range(1, 7)) + (0,)
    _MOB_MG = (0, 0) + tuple(W[f"MOB_MG[{symbol}]"] for symbol in "NBRQ")
    _MOB_EG = (0, 0) + tuple(W[f"MOB_EG[{symbol}]"] for symbol in "NBRQ")
    _SHELTER_PAWN, _SHELTER_OPEN = W["SHELTER_PAWN_MG"], W["SHELTER_OPEN_MG"]
    _CASTLE_RIGHTS, _UNDEVELOPED, TEMPO = W["CASTLE_RIGHTS_MG"], W["UNDEVELOPED_MG"], W["TEMPO"]
    PAWN_HASH.clear()


_build_eval_tables()


def _switch_eval(board):
    global _EVAL_TYPE, _EVAL_VARIANT, _EVAL_EXTRAS, _EVAL_POCKETS, _EVAL_KOTH, _EVAL_CHECKS
    variant = board.uci_variant
    if VARIANT_PRESETS.get(variant) != VARIANT_PRESETS.get(_EVAL_VARIANT):
        _build_material_tables(VARIANT_PRESETS.get(variant))
    _EVAL_TYPE, _EVAL_VARIANT = type(board), variant
    _EVAL_POCKETS = hasattr(board, "pockets")
    _EVAL_KOTH = variant == "kingofthehill"
    _EVAL_CHECKS = variant == "3check"
    _EVAL_EXTRAS = _EVAL_POCKETS or _EVAL_KOTH or _EVAL_CHECKS


_CENTER_DISTANCE = tuple(min(chess.square_distance(sq, center)
                             for center in (chess.D4, chess.E4, chess.D5, chess.E5))
                         for sq in chess.SQUARES)


def _variant_terms(board):
    mg = eg = 0
    if _EVAL_POCKETS:
        white, black = board.pockets[chess.WHITE], board.pockets[chess.BLACK]
        for piece, mid, end in zip(range(1, 6), _POCKET_MG, _POCKET_EG):
            difference = white.count(piece) - black.count(piece)
            mg += difference * mid
            eg += difference * end
    bonus = 0
    if _EVAL_KOTH:
        wk, bk = board.king(chess.WHITE), board.king(chess.BLACK)
        if wk is not None and bk is not None:
            bonus += KOTH_STEP * (_CENTER_DISTANCE[bk] - _CENTER_DISTANCE[wk])
    if _EVAL_CHECKS:
        remaining = board.remaining_checks
        bonus += CHECK_BONUS * (remaining[chess.BLACK] - remaining[chess.WHITE])
    return mg + bonus, eg + bonus


def _nfill(bits):
    bits |= bits << 8
    bits |= bits << 16
    return (bits | bits << 32) & _FULL


def _sfill(bits):
    bits |= bits >> 8
    bits |= bits >> 16
    return bits | bits >> 32


def _adjacent(bits):
    return ((bits & ~_FILE_H) << 1) | ((bits & ~_FILE_A) >> 1)


def _pawn_terms(wp, bp):
    """Cache structure scores and rook file masks under the two pawn bitboards."""
    key = (wp, bp)
    saved = PAWN_HASH.get(key)
    if saved is not None:
        return saved

    wf, bf = _sfill(_nfill(wp)), _sfill(_nfill(bp))
    wfront, bfront = _nfill(wp << 8), _sfill(bp >> 8)
    doubled = (wp & wfront).bit_count() - (bp & bfront).bit_count()
    isolated = (wp & ~_adjacent(wf)).bit_count() - (bp & ~_adjacent(bf)).bit_count()
    mg = doubled * _DOUBLED[0] + isolated * _ISOLATED[0]
    eg = doubled * _DOUBLED[1] + isolated * _ISOLATED[1]
    pmg = peg = 0                                   # passed pawns, kept apart for EVAL_SCALE_PASSED
    wpass, bpass = wp & ~(bfront | _adjacent(bfront)), bp & ~(wfront | _adjacent(wfront))
    for sq in chess.scan_forward(wpass):
        rank = sq >> 3
        pmg += _PASSED_MG[rank]
        peg += _PASSED_EG[rank]
    for sq in chess.scan_forward(bpass):
        rank = 7 - (sq >> 3)
        pmg -= _PASSED_MG[rank]
        peg -= _PASSED_EG[rank]
    saved = (mg, eg, pmg, peg, ~(wf | bf) & _FULL, bf & ~wf, wf & ~bf, wpass, bpass)
    if len(PAWN_HASH) > PAWN_HASH_MAX:
        PAWN_HASH.clear()
    PAWN_HASH[key] = saved
    return saved


def _mobility(board, own, enemy_pawn_attacks, enemy_king):
    """Use a separate bit loop per piece type to keep dispatch outside the hot path."""
    occupied = board.occupied
    safe = ~(own | enemy_pawn_attacks)
    zone = 0 if enemy_king is None else _KA[enemy_king] | _SQ[enemy_king]
    attackers = units = union = 0

    bb = board.knights & own
    knight = -4 * bb.bit_count()
    while bb:
        bit = bb & -bb
        bb ^= bit
        attacks = _NA[bit.bit_length() - 1]
        union |= attacks
        knight += (attacks & safe).bit_count()
        hits = attacks & zone
        if hits:
            attackers += 1
            units += 2 * hits.bit_count()

    bb = board.bishops & own
    bishop = -6 * bb.bit_count()
    while bb:
        bit = bb & -bb
        bb ^= bit
        sq = bit.bit_length() - 1
        attacks = _DA[sq][_DM[sq] & occupied]
        union |= attacks
        bishop += (attacks & safe).bit_count()
        hits = attacks & zone
        if hits:
            attackers += 1
            units += 2 * hits.bit_count()

    bb = board.rooks & own
    rook = -6 * bb.bit_count()
    while bb:
        bit = bb & -bb
        bb ^= bit
        sq = bit.bit_length() - 1
        attacks = _RA[sq][_RM[sq] & occupied] | _FA[sq][_FM[sq] & occupied]
        union |= attacks
        rook += (attacks & safe).bit_count()
        hits = attacks & zone
        if hits:
            attackers += 1
            units += 3 * hits.bit_count()

    bb = board.queens & own
    queen = -12 * bb.bit_count()
    while bb:
        bit = bb & -bb
        bb ^= bit
        sq = bit.bit_length() - 1
        attacks = _DA[sq][_DM[sq] & occupied] | _RA[sq][_RM[sq] & occupied] | _FA[sq][_FM[sq] & occupied]
        union |= attacks
        queen += (attacks & safe).bit_count()
        hits = attacks & zone
        if hits:
            attackers += 1
            units += 5 * hits.bit_count()

    mg = _MOB_MG[2] * knight + _MOB_MG[3] * bishop + _MOB_MG[4] * rook + _MOB_MG[5] * queen
    eg = _MOB_EG[2] * knight + _MOB_EG[3] * bishop + _MOB_EG[4] * rook + _MOB_EG[5] * queen
    king = min(500, units * units // 4) if attackers >= 2 else 0
    return mg, eg, king, union


def _shelter_masks(color, sq):
    """Bind the nearby files and two front ranks for kings close to home."""
    rank, file = sq >> 3, sq & 7
    if not (rank <= 1 if color else rank >= 6):
        return ()
    step = 1 if color else -1
    front = chess.BB_RANKS[rank + step] | chess.BB_RANKS[rank + 2 * step]
    return tuple((front & chess.BB_FILES[f], chess.BB_FILES[f])
                 for f in range(max(0, file - 1), min(8, file + 2)))


_SHELTER_MASKS = tuple(tuple(_shelter_masks(color, sq) for sq in chess.SQUARES)
                       for color in (chess.BLACK, chess.WHITE))


def _shelter(color, king, pawns):
    if king is None:
        return 0
    mg = 0
    for front, file in _SHELTER_MASKS[color][king]:
        if pawns & front:
            mg += _SHELTER_PAWN
        elif not pawns & file:
            mg += _SHELTER_OPEN
    return mg


def _threats(minors, majors, occ_w, occ_b, wa, ba, wu, bu, wk, bk):
    """E1, white's view: pieces attacked by enemy pawns, and non-pawn pieces the enemy attacks
    that no own pawn defends (enemy attacks = pawns + pieces + king)."""
    wka = 0 if wk is None else _KA[wk]
    bka = 0 if bk is None else _KA[bk]
    s = (THREAT_MINOR * ((minors & occ_b & wa).bit_count() - (minors & occ_w & ba).bit_count())
         + THREAT_MAJOR * ((majors & occ_b & wa).bit_count() - (majors & occ_w & ba).bit_count()))
    hang_w = (minors | majors) & occ_w & (ba | bu | bka) & ~wa
    hang_b = (minors | majors) & occ_b & (wa | wu | wka) & ~ba
    return s + HANGING * (hang_b.bit_count() - hang_w.bit_count())


def _passer_king(board, wpass, bpass, occ_w, occ_b):
    """E2, white's view (endgame): a passed pawn is worth more with the enemy king far from its stop
    square and our king near; a blocked stop square halves the pawn's own bonus."""
    wk, bk = board.king(chess.WHITE), board.king(chess.BLACK)
    if wk is None or bk is None:
        return 0
    dist = chess.square_distance
    eg = 0
    for sq in chess.scan_forward(wpass):
        rank = sq >> 3
        if rank < 7:
            stop = sq + 8
            if rank > 2:
                eg += (rank - 2) * PASSER_KING * (5 * dist(bk, stop) - 3 * dist(wk, stop))
            if occ_b >> stop & 1:
                eg -= _PASSED_EG[rank] * EVAL_SCALE_PASSED // 200
    for sq in chess.scan_forward(bpass):
        rank = 7 - (sq >> 3)
        if rank < 7:
            stop = sq - 8
            if rank > 2:
                eg -= (rank - 2) * PASSER_KING * (5 * dist(wk, stop) - 3 * dist(bk, stop))
            if occ_w >> stop & 1:
                eg += _PASSED_EG[rank] * EVAL_SCALE_PASSED // 200
    return eg


def _shelter960(color, king, shelter, rights, pawns, own_pawns, enemy_heavy, own_rooks):
    """E3: (shelter, castling bonus) for one side; central king with rights, king-side files,
    rook trapped behind the king."""
    extra = 0
    if king is None:
        return shelter, extra
    file = king & 7
    if rights and file in (3, 4):
        shelter = shelter // 2 if shelter >= 0 else -(-shelter // 2)
        extra += CASTLE_CENTER * rights
    if enemy_heavy:
        for f in range(max(0, file - 1), min(8, file + 2)):
            fb = chess.BB_FILES[f]
            if not own_pawns & fb:
                extra -= KFILE_OPEN if not pawns & fb else KFILE_SEMI
    back = chess.BB_RANK_1 if color else chess.BB_RANK_8
    if not rights and _SQ[king] & back:
        # king on b/c with a rook on a/b to its left, or king on f/g with a rook on g/h to its right
        if file in (1, 2) and own_rooks & back & (_SQ[king] - 1) & 0x0303030303030303:
            extra -= ROOK_TRAPPED
        if file in (5, 6) and own_rooks & back & ~((_SQ[king] << 1) - 1) & 0xC0C0C0C0C0C0C0C0:
            extra -= ROOK_TRAPPED
    return shelter, extra


def _corridor(king, rook):
    """E6: squares that castling with this king and rook needs empty (both paths, destinations included,
    the two pieces' own squares excluded)."""
    base = king & 56
    left = (rook & 7) < (king & 7)
    kdest, rdest = base + (2 if left else 6), base + (3 if left else 5)
    mask = 0
    for a, b in ((king, kdest), (rook, rdest)):
        for sq in range(min(a, b), max(a, b) + 1):
            mask |= 1 << sq
    return mask & ~(1 << king) & ~(1 << rook)


_CORRIDOR = {(k, r): _corridor(k, r) for base in (0, 56) for k in range(base, base + 8)
             for r in range(base, base + 8) if k != r}


def _krel_tables():
    """E4: expand U . V into [king square 32][feature 384] mg and eg tables once, at import."""
    U, V = KREL_U, KREL_V
    r = KREL_RANK
    mg = [[0] * 384 for _ in range(32)]
    eg = [[0] * 384 for _ in range(32)]
    for kc in range(32):
        u = U[kc * r * 2:(kc + 1) * r * 2]
        for f in range(384):
            v = V[f * r:(f + 1) * r]
            mg[kc][f] = sum(u[2 * i] * v[i] for i in range(r)) // 4096
            eg[kc][f] = sum(u[2 * i + 1] * v[i] for i in range(r)) // 4096
    return mg, eg


_KR_MG, _KR_EG = _krel_tables()
# _KR_SQ[t][sq]: square index (rank * 4 + folded file) after the transform t = flip (0 / 56) | mirror (0 / 7)
_KR_SQ = {t: [((s ^ t) >> 3) * 4 + min((s ^ t) & 7, 7 - ((s ^ t) & 7)) for s in range(64)] for t in (0, 7, 56, 63)}


def _krel(board, occ_w, occ_b):
    """E4: (mg, eg) of the king-relative tables, White's view."""
    mg = eg = 0
    for side, own, sign in ((chess.WHITE, occ_w, 1), (chess.BLACK, occ_b, -1)):
        k = board.king(side)
        if k is None:
            return 0, 0
        flip = 0 if side else 56
        ks = k ^ flip
        mir = 7 if (ks & 7) > 3 else 0
        ks ^= mir
        kc = (ks >> 3) * 4 + (ks & 7)
        tm, te, sqm = _KR_MG[kc], _KR_EG[kc], _KR_SQ[flip | mir]
        smg = seg = 0
        for t, bb in ((0, board.pawns), (32, board.knights), (64, board.bishops), (96, board.rooks),
                      (128, board.queens), (160, board.kings)):
            b = bb & own
            while b:
                lsb = b & -b
                f = t + sqm[lsb.bit_length() - 1]
                smg += tm[f]
                seg += te[f]
                b ^= lsb
            b = bb & ~own & board.occupied
            while b:
                lsb = b & -b
                f = t + 192 + sqm[lsb.bit_length() - 1]
                smg += tm[f]
                seg += te[f]
                b ^= lsb
        mg += sign * smg
        eg += sign * seg
    return mg, eg


def _can_win(board, own):
    bishops = (board.bishops & own).bit_count()
    return own & (board.pawns | board.rooks | board.queens) or bishops >= 2 or (bishops and board.knights & own)


def _mop_up(strong, lone):
    file, rank = lone & 7, lone >> 3
    edge = max(3 - file, file - 4) + max(3 - rank, rank - 4)
    return 400 + 22 * edge - 14 * chess.square_distance(strong, lone)


def _endgame(board, score, white, black):
    """Suppress unwinnable advantages, encourage mate and fade near a rule draw."""
    clock = board.halfmove_clock
    if clock <= 20 and board.pawns & white and board.pawns & black:
        return score
    wk, bk = board.king(chess.WHITE), board.king(chess.BLACK)
    if score and not _can_win(board, white if score > 0 else black):
        score = 0
    if wk is not None and bk is not None:
        majors = board.rooks | board.queens
        if black == chess.BB_SQUARES[bk] and white & majors:
            score += _mop_up(wk, bk)
        if white == chess.BB_SQUARES[wk] and black & majors:
            score -= _mop_up(bk, wk)
    if clock > 20:
        s = score * (120 - clock)
        score = s // 100 if s >= 0 else -(-s // 100)
    return score


def evaluate(board):
    """Static score in centipawns, from the side to move's point of view.

    Tapered evaluation: a middlegame and an endgame score are summed separately and
    blended by the phase (how much non-pawn material is left: 24 = all, 0 = none)."""
    if type(board) is not _EVAL_TYPE:
        _switch_eval(board)
    occ_w = board.occupied_co[chess.WHITE]
    occ_b = board.occupied_co[chess.BLACK]
    pawns, knights, bishops, rooks, queens = board.pawns, board.knights, board.bishops, board.rooks, board.queens
    ps = board._psq if type(board) is FastBoard else None
    if ps is not None:                          # S3a: FastBoard keeps these sums up to date
        mg, eg = ps
    else:
        mg = eg = 0
        for pt, bb_all in ((1, pawns), (2, knights), (3, bishops), (4, rooks), (5, queens), (6, board.kings)):
            tm, te = MG_W[pt], EG_W[pt]
            bb = bb_all & occ_w
            while bb:                           # walk the set bits: lowest bit, square, clear it
                lsb = bb & -bb
                sq = lsb.bit_length() - 1
                mg += tm[sq]
                eg += te[sq]
                bb ^= lsb
            tm, te = MG_B[pt], EG_B[pt]
            bb = bb_all & occ_b
            while bb:
                lsb = bb & -bb
                sq = lsb.bit_length() - 1
                mg -= tm[sq]
                eg -= te[sq]
                bb ^= lsb
        if type(board) is FastBoard:
            board._psq = (mg, eg)
    if USE_EVAL_A4 or USE_EVAL_A5 or USE_EVAL_A6 or USE_EVAL_A7:
        wp, bp = pawns & occ_w, pawns & occ_b
        if USE_EVAL_A4 or USE_EVAL_A7:
            pawn_mg, pawn_eg, pass_mg, pass_eg, open_files, semi_w, semi_b, wpass, bpass = _pawn_terms(wp, bp)
            if USE_EVAL_A4:
                # x * S // 100 is exactly x at S = 100, so the default scales change nothing
                mg += pawn_mg * EVAL_SCALE_PAWNS // 100 + pass_mg * EVAL_SCALE_PASSED // 100
                eg += pawn_eg * EVAL_SCALE_PAWNS // 100 + pass_eg * EVAL_SCALE_PASSED // 100
            if USE_EVAL_A7:
                pair = ((bishops & occ_w).bit_count() >= 2) - ((bishops & occ_b).bit_count() >= 2)
                rooks_w, rooks_b = rooks & occ_w, rooks & occ_b
                open_count = (rooks_w & open_files).bit_count() - (rooks_b & open_files).bit_count()
                semi_count = (rooks_w & semi_w).bit_count() - (rooks_b & semi_b).bit_count()
                minors = knights | bishops
                back = ((minors & occ_w & chess.BB_RANK_1).bit_count()
                        - (minors & occ_b & chess.BB_RANK_8).bit_count())
                mg += pair * _BISHOP_PAIR[0] + open_count * _ROOK_OPEN[0] + semi_count * _ROOK_SEMI[0]
                mg += back * _UNDEVELOPED
                if USE_DEVDEF:
                    ph = knights.bit_count() + bishops.bit_count() + 2 * rooks.bit_count() + 4 * queens.bit_count()
                    if ph >= 16:
                        dev_w = (minors & occ_w & ~chess.BB_RANK_1).bit_count()
                        dev_b = (minors & occ_b & ~chess.BB_RANK_8).bit_count()
                        d = dev_b - dev_w
                        if d >= 2:
                            mg -= DEVDEF * d * d
                        elif d <= -2:
                            mg += DEVDEF * d * d
                eg += pair * _BISHOP_PAIR[1] + open_count * _ROOK_OPEN[1] + semi_count * _ROOK_SEMI[1]
        if USE_EVAL_A5 or USE_EVAL_A6:
            wk, bk = board.king(chess.WHITE), board.king(chess.BLACK)
            if USE_EVAL_A5:
                wa = (((wp & ~_FILE_A) << 7) | ((wp & ~_FILE_H) << 9)) & _FULL
                ba = ((bp & ~_FILE_A) >> 9) | ((bp & ~_FILE_H) >> 7)
                wm, we, wka, wu = _mobility(board, occ_w, ba, bk)
                bm, be, bka, bu = _mobility(board, occ_b, wa, wk)
                mg += (wm - bm) * EVAL_SCALE_MOB // 100 + (wka - bka) * EVAL_SCALE_KING // 100
                eg += (we - be) * EVAL_SCALE_MOB // 100
                if USE_THREATS:
                    t = _threats(knights | bishops, rooks | queens, occ_w, occ_b, wa, ba, wu, bu, wk, bk)
                    mg += t
                    eg += t
            if USE_EVAL_A6:
                ws, bs = _shelter(chess.WHITE, wk, wp), _shelter(chess.BLACK, bk, bp)
                rights = board.castling_rights
                wr, br = (rights & chess.BB_RANK_1).bit_count(), (rights & chess.BB_RANK_8).bit_count()
                if USE_CORRIDOR and rights:
                    occ = board.occupied
                    for r in chess.scan_forward(rights & (chess.BB_RANK_1 | chess.BB_RANK_8)):
                        k = wk if r < 8 else bk
                        if k is not None and (k >> 3) == (r >> 3) and k != r:
                            n = (occ & _CORRIDOR[(k, r)]).bit_count()
                            mg -= CORRIDOR_BLOCK * n if r < 8 else -CORRIDOR_BLOCK * n
                if USE_SHELTER960:
                    ws, wr2 = _shelter960(chess.WHITE, wk, ws, wr, wp | bp, wp, bool((rooks | queens) & occ_b), rooks & occ_w)
                    bs, br2 = _shelter960(chess.BLACK, bk, bs, br, wp | bp, bp, bool((rooks | queens) & occ_w), rooks & occ_b)
                    mg += wr2 - br2
                mg += (ws - bs) * EVAL_SCALE_SHELTER // 100
                mg += _CASTLE_RIGHTS * (wr - br)

        if USE_PASSER_KING and USE_EVAL_A4 and (wpass or bpass):
            eg += _passer_king(board, wpass, bpass, occ_w, occ_b)

    if USE_KREL:
        kmg, keg = _krel(board, occ_w, occ_b)
        mg += kmg
        eg += keg
    phase = knights.bit_count() + bishops.bit_count() + 2 * rooks.bit_count() + 4 * queens.bit_count()
    if phase > 24:
        phase = 24
    s = mg * phase + eg * (24 - phase)
    score = s // 24 if s >= 0 else -(-s // 24)  # round toward zero so mirrored positions score exactly opposite
    if USE_EVAL_A8:
        score = _endgame(board, score, occ_w, occ_b)
    if _EVAL_EXTRAS:
        mg, eg = _variant_terms(board)
        extra = mg * phase + eg * (24 - phase)
        score += extra // 24 if extra >= 0 else -(-extra // 24)
    return (score if board.turn == chess.WHITE else -score) + TEMPO


# ===== SEARCH =====

# What the last search did (depth, nodes, score, seconds, error), for tools/.
# The arena never reads it.
LAST_INFO = {}


class OutOfTime(Exception):
    """Raised inside the search once the hard deadline (or NODE_LIMIT) has passed."""


_clock = time.perf_counter

# Search state. The TT lives for the whole game (module globals persist between moves).
TT = [None] * TT_SIZE        # entries: (key, depth, flag, score, move_enc, gen, static eval or None)
GEN = 0                      # search generation: entries from older searches may be replaced
NODES = 0
HARD = 0.0                   # hard deadline of the running search (perf_counter seconds)
_CAP = 1 << 62               # node cap of the running search (NODE_LIMIT or "never")
_CHK = 0                     # S1: node count at which the clock is read next
_SEEN = [0.0, 0.0]           # S0c: the last clock reading, and when the deadline was seen to pass
KILLERS = [[0, 0] for _ in range(MAX_PLY)]                       # two quiet cutoff moves per ply
HISTORY = [[[0] * 64 for _ in range(64)] for _ in (0, 1)]        # [turn][from][to] quiet-move scores
REP = set()                  # keys of earlier game positions that can still repeat
_CONT = [CONTEMPT]           # Q7: the contempt of the move being searched
LAST_ROOT_SCORE = None       # Q7: the previous move's final root score (our point of view)
_PANIC = [0.0, 0.0, False]   # P1: normal deadline, panic deadline, panic allowed in this search
MTP = [0] * (MAX_PLY + 2)    # Q9: a mate-threat extension was used on the path down to this ply
MT_FIRES = [0]
PATH = []                    # keys of the positions on the current search path (root first)
ROOT_SCORES = {}             # root move -> score in the last finished iteration (draw guard)
TT_EVAL_CHECKED = [0]        # DEBUG_TT_EVAL: how many reused evals were checked
STATIC = [0] * (MAX_PLY + 1)  # static eval of each node on the path ("improving" compares ply - 2)
LMR = []                     # late-move reduction table, built by on_options_changed()


def _tick():
    """Clock and node-cap check, at the node count _CHK (every node unless USE_CLOCK_BATCH)."""
    global _CHK
    if NODES >= _CAP:
        raise OutOfTime
    t = _clock()
    if t > HARD:
        _SEEN[1] = t
        raise OutOfTime
    left = HARD - t
    # every node near the deadline: within CLOCK_NEAR, or within twice the last batch's duration (a slow
    # machine's 256 nodes can outlast the fixed window); variant boards have slow nodes: always every node
    batch = USE_CLOCK_BATCH and STANDARD and left > CLOCK_NEAR and left > 2 * (t - _SEEN[0])
    _SEEN[0] = t
    _CHK = NODES + (CLOCK_BATCH if batch else 1)


def on_options_changed():
    """Rebuild everything derived from the UPPERCASE tunables (tools/uci_bot.py calls this)."""
    global LMR, TT_SIZE, TT_MASK, TT
    # LMR[d][m]: reduce late moves more at higher depth and later in the move list.
    LMR = [[int(LMR_BASE + math.log(d) * math.log(m) / LMR_DIV) if d and m else 0
            for m in range(64)] for d in range(64)]
    if (1 << TT_BITS) != TT_SIZE:
        TT_SIZE = 1 << TT_BITS
        TT_MASK = TT_SIZE - 1
        TT = [None] * TT_SIZE


on_options_changed()


USE_FASTBOARD = True
class _Undo:
    __slots__ = ("piece", "victim", "occupied", "rights", "ep", "clock", "checks", "memo", "psq")

    def __init__(self, board, piece, victim):
        self.piece = piece
        self.victim = victim
        self.occupied = board.occupied
        self.rights = board.castling_rights
        self.ep = board.ep_square
        self.clock = board.halfmove_clock
        self.memo = board._memo
        self.checks = board._checks
        self.psq = board._psq


class FastBoard(chess.Board):
    """Search-only standard board. Rare special moves retain the library undo record."""
    _checks = None
    _memo = None
    _psq = None                        # S3a: incremental (mg, eg) material + PST, White's view; None = recompute
    _positions = {}
    _names = (None, "pawns", "knights", "bishops", "rooks", "queens", "kings")

    _types = None
    _types_suspended = False

    def __init__(self, *args, **kwargs):
        self._types_suspended = True
        super().__init__(*args, **kwargs)
        self._types_suspended = False

    def piece_type_at(self, square):
        types = self._types
        if types is None:
            if self._types_suspended:
                return super().piece_type_at(square)
            types = [None] * 64
            for pt, name in enumerate(self._names[1:], 1):
                for sq in chess.scan_forward(getattr(self, name)):
                    types[sq] = pt
            self._types = types
        return types[square]

    @classmethod
    def from_board(cls, board):
        if len(cls._positions) > 4096:     # between moves, before the clock-checked search starts
            cls._positions.clear()
        copy = board.copy()
        copy.__class__ = cls
        return copy

    def push(self, move):
        src, dst = move.from_square, move.to_square
        a, b = _SQ[src], _SQ[dst]
        us = self.turn
        if not move:
            self._stack.append(_Undo(self, 0, 0))
            self.move_stack.append(move)
            self.ep_square = None
            self.fullmove_number += not us
            self.halfmove_clock += 1
            self.turn = not us
            self._checks = self._memo = None
            return
        if (src == dst or move.promotion or move.drop or self.promoted & (a | b)
                or self.occupied_co[us] & b or self.ep_square == dst
                or (not self.chess960 and self.kings & a)
                or (not self._stack and self.clean_castling_rights() != self.castling_rights)):
            self._types = None
            self._types_suspended = True
            try:
                super().push(move)
            finally:
                self._types_suspended = False
            self._checks = self._memo = self._psq = None
            return
        pt = self.piece_type_at(src)
        name = self._names[pt]
        capture = bool(self.occupied & b)
        victim = self._names[self.piece_type_at(dst)] if capture else None
        vt = self._types[dst] or 0
        self._stack.append(_Undo(self, pt, vt))
        self._types[src], self._types[dst] = None, pt
        ps = self._psq
        if ps is not None:                 # S3a: move the piece's PST term, drop the victim's
            if us:
                tm, te = MG_W[pt], EG_W[pt]
                mg, eg = ps[0] + tm[dst] - tm[src], ps[1] + te[dst] - te[src]
                if vt:
                    mg += MG_B[vt][dst]
                    eg += EG_B[vt][dst]
            else:
                tm, te = MG_B[pt], EG_B[pt]
                mg, eg = ps[0] - tm[dst] + tm[src], ps[1] - te[dst] + te[src]
                if vt:
                    mg -= MG_W[vt][dst]
                    eg -= EG_W[vt][dst]
            self._psq = (mg, eg)
        self.move_stack.append(move)
        if capture:
            setattr(self, victim, getattr(self, victim) ^ b)
            self.occupied_co[not us] ^= b
        setattr(self, name, getattr(self, name) ^ (a | b))
        self.occupied_co[us] ^= a | b
        self.occupied = self.occupied_co[0] | self.occupied_co[1]
        self.castling_rights &= ~(a | b)
        if pt == chess.KING:
            self.castling_rights &= ~(chess.BB_RANK_1 if us else chess.BB_RANK_8)
        self.ep_square = (src + dst) // 2 if pt == chess.PAWN and abs(dst - src) == 16 else None
        self.halfmove_clock = 0 if capture or pt == chess.PAWN else self.halfmove_clock + 1
        self.fullmove_number += not us
        self.turn = not us
        self._checks = self._memo = None

    def pop(self):
        undo = self._stack[-1]
        if not isinstance(undo, _Undo):
            self._checks = self._memo = self._psq = None
            self._types = None
            return super().pop()
        self._stack.pop()
        move = self.move_stack.pop()
        if not undo.piece:
            self.fullmove_number -= self.turn
            self.turn = not self.turn
            self.halfmove_clock, self.ep_square = undo.clock, undo.ep
            self._checks, self._memo, self._psq = undo.checks, undo.memo, undo.psq
            return move
        if self._types is not None:
            self._types[move.from_square] = undo.piece
            self._types[move.to_square] = undo.victim or None
        b = _SQ[move.to_square]
        changed = _SQ[move.from_square] | b
        name = self._names[undo.piece]
        setattr(self, name, getattr(self, name) ^ changed)
        if undo.victim:
            victim = self._names[undo.victim]
            setattr(self, victim, getattr(self, victim) ^ b)
            self.occupied_co[self.turn] |= b
        self.fullmove_number -= self.turn
        self.turn = not self.turn
        self.occupied_co[self.turn] ^= changed
        self.occupied = undo.occupied
        self.castling_rights, self.ep_square = undo.rights, undo.ep
        self.halfmove_clock, self._checks, self._memo = undo.clock, undo.checks, undo.memo
        self._psq = undo.psq
        return move

    def root(self):
        board = self.copy()
        while board.move_stack:
            board.pop()
        return board

    def king(self, color):
        king = self.kings & self.occupied_co[color] & ~self.promoted
        return king.bit_length() - 1 if king else None

    def checkers_mask(self):
        if self._checks is None:
            memo = self._node()
            cached = memo.get("checkers")
            if cached is not None:
                self._checks = cached
                return cached
            king = self.king(self.turn)
            if king is None:
                self._checks = 0
            else:
                self._checks = self.attackers_mask(not self.turn, king)
            memo["checkers"] = self._checks
        return self._checks

    def attackers_mask(self, color, sq, occupied=None):
        side = self.occupied_co[color]
        if not side & ~self.kings:
            return _KA[sq] & side
        memo = self._node()
        key = (color, sq, occupied)
        result = memo.get(key)
        if result is not None:
            return result
        side = self.occupied_co[color]
        occ = self.occupied if occupied is None else occupied
        result = ((_NA[sq] & self.knights) | (_KA[sq] & self.kings)
                  | (chess.BB_PAWN_ATTACKS[not color][sq] & self.pawns)) & side
        diag = (self.bishops | self.queens) & side
        orth = (self.rooks | self.queens) & side
        if diag:
            result |= _DA[sq][_DM[sq] & occ] & diag
        if orth:
            result |= (_RA[sq][_RM[sq] & occ] | _FA[sq][_FM[sq] & occ]) & orth
        memo[key] = result
        return result

    def is_check(self):
        return bool(self.checkers_mask())

    @property
    def legal_moves(self):
        return list(self.generate_legal_moves())

    def _node(self):
        if self._memo is None:
            key = (self.pawns, self.knights, self.bishops, self.rooks, self.queens,
                   self.kings, self.occupied_co[1], self.turn, self.castling_rights,
                   self.ep_square, self.promoted, self.chess960)
            memo = self._positions.get(key)
            if memo is None:
                # Emptying a big cache frees every entry at once (gc is off): ~15 ms inside one node at
                # 16k entries. It is emptied between moves (from_board); this cap is only a memory guard.
                if len(self._positions) >= 131072:
                    self._positions.clear()
                self._positions[key] = memo = {}
            self._memo = memo
        return self._memo

    # Search treats Move objects as immutable. Pool ordinary moves to avoid
    # allocating them again at every node; promotion choices are infrequent.
    _moves = [[chess.Move(src, dst) for dst in range(64)] for src in range(64)]

    def _pseudo_list(self, from_mask, to_mask, captures, checks=None):
        us = self.turn
        own, enemy = self.occupied_co[us], self.occupied_co[not us]
        occ = self.occupied
        targets = to_mask & (enemy if captures else ~own)
        result = []
        pieces = own & from_mask & ~self.pawns
        while pieces:
            src = pieces.bit_length() - 1
            bit = _SQ[src]
            pieces ^= bit
            row = self._moves[src]
            if self.knights & bit:
                attacks = _NA[src]
            elif self.kings & bit:
                attacks = _KA[src]
            else:
                attacks = 0
                if not self.rooks & bit:
                    attacks = _DA[src][_DM[src] & occ]
                if not self.bishops & bit:
                    attacks |= _FA[src][_FM[src] & occ] | _RA[src][_RM[src] & occ]
            dests = attacks & targets
            if checks is not None and not checks[2] & bit:
                dests &= checks[1][self.piece_type_at(src)]
            while dests:
                dst = dests.bit_length() - 1
                dests ^= _SQ[dst]
                result.append(row[dst])
        if not captures and self.castling_rights & own and self.kings & own & from_mask:
            result.extend(self.generate_castling_moves(from_mask, to_mask))
        pawns = self.pawns & own & from_mask
        enemy_targets = enemy & to_mask
        # Only scan pawns that have a capture.
        origins = pawns & (((enemy_targets & ~_FILE_A) >> 9 | (enemy_targets & ~_FILE_H) >> 7)
                           if us else ((enemy_targets & ~_FILE_A) << 7 | (enemy_targets & ~_FILE_H) << 9))
        while origins:
            src = origins.bit_length() - 1
            origins ^= _SQ[src]
            dests = chess.BB_PAWN_ATTACKS[us][src] & enemy_targets
            while dests:
                dst = dests.bit_length() - 1
                dests ^= _SQ[dst]
                if 8 <= dst < 56:
                    result.append(self._moves[src][dst])
                else:
                    result.extend(chess.Move(src, dst, pt) for pt in (5, 4, 3, 2))
        if not captures:
            step = 8 if us else -8
            single = ((pawns << 8) if us else (pawns >> 8)) & ~occ & chess.BB_ALL
            double = ((single << 8 & chess.BB_RANK_4) if us else (single >> 8 & chess.BB_RANK_5)) & ~occ
            if checks is not None:
                direct = checks[1][chess.PAWN]
                discovered = pawns & checks[2]
                one = discovered << 8 if us else discovered >> 8
                two = one << 8 if us else one >> 8
                single &= direct | one
                double &= direct | two
            for dests, offset in ((single & to_mask, step), (double & to_mask, 2 * step)):
                while dests:
                    dst = dests.bit_length() - 1
                    dests ^= _SQ[dst]
                    src = dst - offset
                    if 8 <= dst < 56:
                        result.append(self._moves[src][dst])
                    else:
                        result.extend(chess.Move(src, dst, pt) for pt in (5, 4, 3, 2))
        if self.ep_square is not None:
            result.extend(self.generate_pseudo_legal_ep(from_mask, to_mask))
        return result

    def quiet_checks(self):
        if not self.occupied_co[self.turn] & ~self.kings:
            return ()
        memo = self._node()
        key = "quiet checks"
        saved = memo.get(key)
        if saved is not None:
            return saved
        info = check_info(self)
        moves = self._pseudo_list(self.occupied_co[self.turn], ~self.occupied, False, info)
        if moves:
            king = self.king(self.turn)
            pins = self._slider_blockers(king)
            moves = [m for m in moves if not m.promotion and not self.is_en_passant(m)
                     and self._is_safe(king, pins, m) and gives_check(self, m, info)]
        memo[key] = moves
        return moves

    def generate_pseudo_legal_captures(self, from_mask=chess.BB_ALL, to_mask=chess.BB_ALL):
        # All interior positions are reached by legal moves (or a legal
        # null-move probe), so the opposing king is never a capture target.
        if not self.occupied_co[not self.turn] & ~self.kings:
            return iter(())
        memo = self._node()
        key = "captures" if from_mask == to_mask == chess.BB_ALL else ("captures", from_mask, to_mask)
        moves = memo.get(key)
        if moves is None:
            memo[key] = moves = self._pseudo_list(from_mask, to_mask, True)
        return iter(moves)

    def generate_legal_moves(self, from_mask=chess.BB_ALL, to_mask=chess.BB_ALL):
        memo = self._node()
        key = "legal" if from_mask == to_mask == chess.BB_ALL else ("legal", from_mask, to_mask)
        moves = memo.get(key)
        if moves is None:
            memo[key] = moves = self._legal_list(from_mask, to_mask)
        return iter(moves)

    def _king_only_moves(self, king, from_mask, to_mask):
        """A lone king can only step. Compute enemy coverage once for all its targets."""
        if not from_mask & _SQ[king]:
            return []
        us = self.turn
        enemy = self.occupied_co[not us]
        targets = _KA[king] & to_mask
        occ = self.occupied ^ _SQ[king]
        enemy_king = self.king(not us)
        if enemy_king is not None:
            targets &= ~_KA[enemy_king]
        pawns = enemy & self.pawns
        if pawns:
            attacks = (((pawns & ~_FILE_A) >> 9 | (pawns & ~_FILE_H) >> 7) if us else
                       ((pawns & ~_FILE_A) << 7 | (pawns & ~_FILE_H) << 9))
            targets &= ~attacks
        others = enemy & ~(self.kings | self.pawns)
        while others and targets:
            sq = others.bit_length() - 1
            bit = _SQ[sq]
            others ^= bit
            if self.knights & bit:
                targets &= ~_NA[sq]
            else:
                if not self.rooks & bit:
                    targets &= ~_DA[sq][_DM[sq] & occ]
                if not self.bishops & bit:
                    targets &= ~(_RA[sq][_RM[sq] & occ] | _FA[sq][_FM[sq] & occ])
        row = self._moves[king]
        return [row[sq] for sq in chess.scan_reversed(targets)]

    def _legal_list(self, from_mask, to_mask):
        king = self.king(self.turn)
        if king is None:
            return list(self.generate_pseudo_legal_moves(from_mask, to_mask))
        if self.occupied_co[self.turn] == _SQ[king]:
            return self._king_only_moves(king, from_mask, to_mask)
        checkers = self.checkers_mask()
        blockers = self._slider_blockers(king)
        moves = (self._generate_evasions(king, checkers, from_mask, to_mask) if checkers
                 else self._pseudo_list(from_mask, to_mask, False))
        danger = blockers | _SQ[king]
        ep = self.ep_square
        return [m for m in moves if (not danger & _SQ[m.from_square] and m.to_square != ep)
                or self._is_safe(king, blockers, m)]

    def is_legal(self, move):
        # TT hits often revisit a node whose legal list was generated already.
        memo = self._node()
        key = "legal"
        moves = memo.get(key)
        return move in moves if moves is not None else super().is_legal(move)

    def is_en_passant(self, move):
        return self.ep_square == move.to_square and super().is_en_passant(move)

    def _slider_blockers(self, king):
        memo = self._node()
        cached = memo.get(("pins", king))
        if cached is not None:
            return cached
        own = self.occupied_co[self.turn]
        enemy = self.occupied_co[not self.turn]
        if own == _SQ[king]:
            return 0
        snipers = ((_DA[king][0] & (self.bishops | self.queens))
                   | ((_RA[king][0] | _FA[king][0]) & (self.rooks | self.queens))) & enemy
        pins = 0
        while snipers:
            sq = snipers.bit_length() - 1
            snipers ^= _SQ[sq]
            between = chess.between(king, sq) & self.occupied
            if between & own and not between & (between - 1):
                pins |= between
        memo[("pins", king)] = pins
        return pins

    def _is_safe(self, king, pins, move):
        src, dst = move.from_square, move.to_square
        if src == king:
            if self.occupied_co[self.turn] & _SQ[dst] or (not self.chess960 and self.is_castling(move)):
                return True
            return not self.attackers_mask(not self.turn, dst)
        if dst == self.ep_square and self.is_en_passant(move):
            return super()._is_safe(king, pins, move)
        return not pins & _SQ[src] or bool(chess.BB_RAYS[src][dst] & _SQ[king])

    def is_capture(self, move):
        return bool(self.occupied_co[not self.turn] & _SQ[move.to_square]
                    or (move.to_square == self.ep_square and self.is_en_passant(move)))

    def gives_check(self, move):
        src, dst = move.from_square, move.to_square
        if (move.promotion or not move or self.king(not self.turn) is None
                or (self.kings & _SQ[src] and self.is_castling(move))
                or (self.ep_square == dst and self.pawns & _SQ[src])):
            return super().gives_check(move)
        return self._direct_check(move, check_info(self))

    def _direct_check(self, move, info):
        king, checks, blockers = info
        src, dst = move.from_square, move.to_square
        pt = self.piece_type_at(src)
        return bool(checks[pt] & _SQ[dst] or
                    (blockers & _SQ[src] and not chess.BB_RAYS[king][src] & _SQ[dst]))


def _key_std(b):
    """Position key for standard boards (docs/ENGINE.md, "_key_std": en passant 64, top bits)."""
    p, n, bi, r, q, k, w = b.pawns, b.knights, b.bishops, b.rooks, b.queens, b.kings, b.occupied_co[chess.WHITE]
    top = (p >> 61 | (n >> 61) << 3 | (bi >> 61) << 6 | (r >> 61) << 9 | (q >> 61) << 12
           | (k >> 61) << 15 | (w >> 61) << 18)
    return hash((p, n, bi, r, q, k, w, top, b.turn,
                 b.clean_castling_rights(), b.ep_square if b.has_legal_en_passant() else 64))


def _key_fast(board):
    memo = board._node()
    key = memo.get("repetition key")
    if key is None:
        memo["repetition key"] = key = _key_std(board)
    return key


def _key_any(b):
    """Position key for rule variants (their _transposition_key adds pockets, checks...)."""
    k = b._transposition_key()          # same 2^61 - 1 fold as in _key_std: add the top bits
    top = 0
    for x in k:
        if isinstance(x, int):
            top = top << 3 | x >> 61
    return hash((k, top))


KEY = _key_std               # set per search: _key_std on a plain chess.Board, else _key_any
STANDARD = True              # set per search: the board plays standard (Chess960) rules


def enc(m):
    """A move as one int (TT and killers store ints, never Move objects: no GC pressure)."""
    return m.from_square | m.to_square << 6 | (m.promotion or 0) << 12 | (m.drop or 0) << 15


def dec(x):
    """Inverse of enc(). A decoded move is only played after board.is_legal() says yes."""
    return chess.Move(x & 63, x >> 6 & 63, (x >> 12 & 7) or None, (x >> 15 & 7) or None)


def to_tt(s, ply):
    """Mate scores are stored relative to the node (not the root) so they stay valid elsewhere."""
    return s + ply if s >= MATE_BOUND else s - ply if s <= -MATE_BOUND else s


def from_tt(s, ply):
    return s - ply if s >= MATE_BOUND else s + ply if s <= -MATE_BOUND else s


def draw_score(ply):
    """Contempt: a draw is slightly bad for the side to move at the root (even plies) and
    slightly good for the opponent, so we avoid draws when roughly level."""
    c = _CONT[0] if USE_WINCONT else CONTEMPT
    return -c if ply % 2 == 0 else c


def terminal_score(board, ply):
    """Score of a position with no legal moves, from board.outcome() (any rules)."""
    outcome = board.outcome()
    if outcome is None or outcome.winner is None:
        return draw_score(ply)
    return MATE - ply if outcome.winner == board.turn else ply - MATE


def _insufficient(board):
    """Insufficient material. In standard chess it is impossible while any pawn, rook or
    queen is left, so the (slower) python-chess call is skipped then; variants have their
    own rules and always ask."""
    if STANDARD and (board.pawns | board.rooks | board.queens):
        return False
    return board.is_insufficient_material()


def _hist_add(table, m, bonus):
    """History update with gravity: entries saturate at +/-16384 instead of growing forever."""
    row = table[m.from_square]
    h = row[m.to_square]
    row[m.to_square] = h + bonus - h * abs(bonus) // 16384


def see(board, m):
    """Static exchange evaluation of capture m, with x-rays (docs/ENGINE.md, "see")."""
    to = m.to_square
    occ = board.occupied ^ chess.BB_SQUARES[m.from_square]
    if board.is_en_passant(m):
        victim = SEE_VAL[chess.PAWN]
        occ ^= chess.BB_SQUARES[to - 8 if board.turn else to + 8]
    else:
        victim = SEE_VAL[board.piece_type_at(to) or 0]
    gain = [victim + (SEE_VAL[m.promotion] - SEE_VAL[chess.PAWN] if m.promotion else 0)]
    on_square = SEE_VAL[m.promotion or board.piece_type_at(m.from_square)]
    side = not board.turn
    while True:
        att = board.attackers_mask(side, to, occ) & occ
        if not att:
            break
        for pt in range(1, 7):                      # least valuable attacker first
            bb = att & board.pieces_mask(pt, side)
            if bb:
                break
        gain.append(on_square - gain[-1])           # what the recapturing side would gain
        on_square = SEE_VAL[pt]
        occ ^= bb & -bb
        side = not side
    for i in range(len(gain) - 1, 0, -1):           # back up: each side may decline to recapture
        gain[i - 1] = -max(-gain[i - 1], gain[i])
    return gain[0]


def check_info(board):
    if type(board) is FastBoard:
        memo = board._node()
        info = memo.get("check geometry")
        if info is None:
            memo["check geometry"] = info = _check_info(board)
        return info
    return _check_info(board)


def _check_info(board):
    """What gives_check() needs about the enemy king, computed once per node: its square, the
    squares each of our piece types would check it from, and our discovered-check blockers
    (our pieces that alone stand between one of our sliders and that king)."""
    us = board.turn
    ksq = board.king(not us)
    occ = board.occupied
    diag = chess.BB_DIAG_ATTACKS[ksq][chess.BB_DIAG_MASKS[ksq] & occ]
    orth = (chess.BB_RANK_ATTACKS[ksq][chess.BB_RANK_MASKS[ksq] & occ]
            | chess.BB_FILE_ATTACKS[ksq][chess.BB_FILE_MASKS[ksq] & occ])
    squares = (0, chess.BB_PAWN_ATTACKS[not us][ksq], chess.BB_KNIGHT_ATTACKS[ksq], diag, orth, diag | orth, 0)
    ours = board.occupied_co[us]
    snipers = ours & (((chess.BB_RANK_ATTACKS[ksq][0] | chess.BB_FILE_ATTACKS[ksq][0]) & (board.rooks | board.queens))
                      | (chess.BB_DIAG_ATTACKS[ksq][0] & (board.bishops | board.queens)))
    blockers = 0
    while snipers:
        b = snipers & -snipers
        snipers ^= b
        between = chess.between(ksq, b.bit_length() - 1) & occ
        if between and not between & (between - 1) and between & ours:   # exactly one piece, ours
            blockers |= between
    return ksq, squares, blockers


def gives_check(board, m, info):
    """board.gives_check(m) without pushing the move (standard rules; m must be legal)."""
    if type(board) is FastBoard and not m.promotion and m.to_square != board.ep_square:
        if not board.kings & _SQ[m.from_square] or not board.is_castling(m):
            return board._direct_check(m, info)
    ksq, squares, blockers = info
    frm, to = m.from_square, m.to_square
    pt = board.piece_type_at(frm)
    if m.promotion or (pt == chess.KING and board.is_castling(m)) or (pt == chess.PAWN and to == board.ep_square):
        return board.gives_check(m)
    if squares[pt] & chess.BB_SQUARES[to]:
        return True
    return bool(blockers & chess.BB_SQUARES[frm] and not chess.ray(ksq, frm) & chess.BB_SQUARES[to])


def order_moves(board, moves, ply):
    """Most promising first: captures by MVV-LVA (most valuable victim, least valuable
    attacker), queen promotions, the two killer moves of this ply, then quiets by history."""
    k1, k2 = KILLERS[ply]
    hist = HISTORY[board.turn]
    piece_type_at = board.piece_type_at
    is_capture = board.is_capture
    scored = []
    for m in moves:
        if is_capture(m):
            victim = piece_type_at(m.to_square) or chess.PAWN       # empty target: en passant
            attacker = m.drop or piece_type_at(m.from_square)
            s = 10 * SEE_VAL[victim] - SEE_VAL[attacker]
            # Captures that lose material (by SEE) go after all quiet moves.
            if (USE_SEE and STANDARD and SEE_VAL[attacker] > SEE_VAL[victim]
                    and see(board, m) < 0):
                s -= 1_000_000
            else:
                s += 2_000_000
        elif m.promotion == chess.QUEEN:
            s = 1_900_000
        else:
            e = enc(m)
            if e == k1:
                s = 1_000_000
            elif e == k2:
                s = 990_000
            else:
                s = hist[m.from_square][m.to_square]
        scored.append((s, m))
    scored.sort(key=itemgetter(0), reverse=True)
    return [m for _, m in scored]


def qsearch(board, alpha, beta, ply, qply=0):
    """Quiescence; with USE_QS_TT it probes the main TT first and stores a depth-0 entry after."""
    if not USE_QS_TT:
        return _qs(board, alpha, beta, ply, qply)
    key = KEY(board)
    slot = key & TT_MASK
    entry = TT[slot]
    ttm = 0
    if entry is not None and entry[0] == key:
        ttm = entry[4]
        s = from_tt(entry[3], ply)
        flag = entry[2]
        if flag == EXACT or (flag == LOWER and s >= beta) or (flag == UPPER and s <= alpha):
            return s
    info = [0, False]                  # best move, and whether pruning skipped a move
    best = _qs(board, alpha, beta, ply, qply, info, ttm)
    flag = LOWER if best >= beta else EXACT if best > alpha else UPPER
    score = best
    if info[1]:                        # a skipped move might have scored more: claim only what is sure
        if flag == UPPER:
            score = alpha
        elif flag == EXACT:
            flag = LOWER
    old = TT[slot]
    if old is None or old[1] <= 0:     # never overwrite a deeper entry
        TT[slot] = (key, 0, flag, to_tt(score, ply), info[0], GEN, None)
    return best


def _qs(board, alpha, beta, ply, qply=0, info=None, ttm=0):
    """Quiescence: captures, queen promotions, all evasions in check, quiet checks at qply 0."""
    global NODES
    NODES += 1
    if NODES >= _CHK:
        _tick()
    if _insufficient(board):
        return draw_score(ply)
    if not STANDARD and board.is_variant_end():   # e.g. atomic king exploded, king on the hill
        return terminal_score(board, ply)
    if ply >= MAX_PLY - 1:
        return evaluate(board)

    if board.is_check():               # no stand-pat in check: the side to move must escape
        moves = list(board.legal_moves)
        if not moves:
            return terminal_score(board, ply)
        best = -INF
        moves = order_moves(board, moves, ply)
        if ttm:
            moves.sort(key=lambda m: enc(m) != ttm)
        for m in moves:
            board.push(m)
            try:
                s = -qsearch(board, -beta, -alpha, ply + 1, qply + 1)
            finally:
                board.pop()
            if s > best:
                best = s
                if info is not None:
                    info[0] = enc(m)
                if s > alpha:
                    alpha = s
                    if alpha >= beta:
                        break
        return best

    # Stand pat: the side to move may decline every capture, so the static score is a floor.
    stand = evaluate(board)
    if stand >= beta:
        return stand
    if stand > alpha:
        alpha = stand
    best = stand

    turn = board.turn
    piece_type_at = board.piece_type_at
    # Pseudo-legal captures: legality is checked below, only for captures that survive pruning.
    moves = list(board.generate_pseudo_legal_captures())
    promo_from = board.pawns & board.occupied_co[turn] & (chess.BB_RANK_7 if turn else chess.BB_RANK_2)
    if promo_from:                     # non-capturing queen promotions also change the material
        for m in board.generate_legal_moves(from_mask=promo_from):
            if m.promotion == chess.QUEEN and not board.is_capture(m):
                moves.append(m)
    if not moves and not (USE_QS_CHECKS and qply == 0 and STANDARD):
        if info is not None and USE_QS_CHECKS and STANDARD:
            info[1] = True
        return best

    scored = []
    for m in moves:
        capture = board.is_capture(m)
        victim = SEE_VAL[piece_type_at(m.to_square) or chess.PAWN] if capture else 0
        attacker = SEE_VAL[piece_type_at(m.from_square)]
        s = 10 * victim - attacker + (9000 if m.promotion else 0)
        if ttm and enc(m) == ttm:
            s += 100_000
        scored.append((s, victim, attacker, capture, m))
    scored.sort(key=itemgetter(0), reverse=True)

    king = blockers = None
    for _, victim, attacker, capture, m in scored:
        # Delta pruning: even winning this piece (plus a margin) can't reach alpha.
        if not m.promotion and stand + victim + DELTA_MARGIN < alpha:
            if info is not None:
                info[1] = True
            continue
        # SEE pruning: a capture that loses material in the exchange is not worth searching.
        if USE_SEE and STANDARD and capture and attacker > victim and see(board, m) < 0:
            if info is not None:
                info[1] = True
            continue
        if capture:                    # pseudo-legal: may leave our king in check (not in check here)
            if not STANDARD:
                if not board.is_legal(m):
                    continue
            else:
                if king is None:
                    king = board.king(turn)
                    blockers = board._slider_blockers(king)
                if not board._is_safe(king, blockers, m):
                    continue
        board.push(m)
        try:
            s = -qsearch(board, -beta, -alpha, ply + 1, qply + 1)
        finally:
            board.pop()
        if s >= beta:
            if info is not None:
                info[0] = enc(m)
            return s
        if s > best:
            best = s
            if info is not None:
                info[0] = enc(m)
            if s > alpha:
                alpha = s

    if info is not None and USE_QS_CHECKS and STANDARD and not (qply == 0 and stand + QS_CHECK_MARGIN >= alpha):
        info[1] = True
    # Quiet checks, first quiescence ply only: the reply is searched with every evasion.
    if USE_QS_CHECKS and qply == 0 and STANDARD and stand + QS_CHECK_MARGIN >= alpha:
        if isinstance(board, FastBoard):
            checks = board.quiet_checks()
        else:
            cinfo = check_info(board)
            checks = (m for m in board.generate_legal_moves(board.occupied_co[turn], ~board.occupied)
                      if not m.promotion and not board.is_en_passant(m) and gives_check(board, m, cinfo))
        for m in checks:
            if QS_CHECK_SEE and see(board, m) < 0:
                if info is not None:
                    info[1] = True
                continue
            board.push(m)
            try:
                s = -qsearch(board, -beta, -alpha, ply + 1, qply + 1)
            finally:
                board.pop()
            if s >= beta:
                if info is not None:
                    info[0] = enc(m)
                return s
            if s > best:
                best = s
                if info is not None:
                    info[0] = enc(m)
                if s > alpha:
                    alpha = s
    return best


def negamax(board, depth, alpha, beta, ply, pv):
    """Fail-soft alpha-beta from the side to move's point of view. pv: this node is on
    the principal variation (no transposition-table cutoffs there)."""
    global NODES
    NODES += 1
    if NODES >= _CHK:
        _tick()

    # Draws: a position seen earlier in the game (since the last irreversible move) or on
    # the current path counts as a draw by repetition; so do the 50-move rule, the 200-ply
    # game limit and insufficient material.
    key = KEY(board)
    if key in REP or key in PATH:
        return draw_score(ply)
    if board.halfmove_clock >= 100 or board.ply() >= 200:
        # The referee checks checkmate before these limits: a mate on the move that
        # reaches them still wins, so look for "no legal moves" first.
        if not any(board.generate_legal_moves()):
            return terminal_score(board, ply)
        return draw_score(ply)
    if _insufficient(board):
        return draw_score(ply)
    if not STANDARD and board.is_variant_end():   # generic rules mode (BUILD_SPEC 4b)
        return terminal_score(board, ply)

    # Mate distance pruning: no line from here can beat a mate already found closer to the root.
    if ply - MATE > alpha:
        alpha = ply - MATE
    if MATE - ply - 1 < beta:
        beta = MATE - ply - 1
    if alpha >= beta:
        return alpha

    in_check = board.is_check()
    if in_check:
        depth += 1                     # check extension: don't let a check push a threat past the horizon
    if depth <= 0 or ply >= MAX_PLY - 1:
        return qsearch(board, alpha, beta, ply)

    # Transposition table: reuse an earlier search of this position (cutoffs off the PV only).
    slot = key & TT_MASK
    entry = TT[slot]
    tt_move = 0
    if entry is not None and entry[0] == key:
        tt_move = entry[4]
        if not pv and entry[1] >= depth:
            s = from_tt(entry[3], ply)
            flag = entry[2]
            if flag == EXACT or (flag == LOWER and s >= beta) or (flag == UPPER and s <= alpha):
                return s

    # Internal iterative reduction: with no TT move to try first, this node will be searched
    # with poor ordering; a shallower search is cheaper and leaves a TT move for next time.
    if USE_IIR and not pv and not tt_move and depth >= IIR_DEPTH:
        depth -= 1

    # Static eval cached in the TT, reused only while the halfmove clock is <= 20 (docs/ENGINE.md).
    clock_ok = board.halfmove_clock <= 20
    if in_check:
        static = -INF
    elif clock_ok and entry is not None and entry[0] == key and entry[6] is not None:
        static = entry[6]
        if DEBUG_TT_EVAL:
            TT_EVAL_CHECKED[0] += 1
            assert static == evaluate(board), (board.fen(), static, evaluate(board))
    else:
        static = evaluate(board)
    STATIC[ply] = static
    # "Improving": our static eval is better than two plies ago, so prune and reduce less.
    improving = not in_check and ply >= 2 and static > STATIC[ply - 2]
    prune_ok = not pv and not in_check and STANDARD
    if USE_MTEXT:
        MTP[ply + 1] = MTP[ply]        # Q9: children inherit whether the path already extended

    if prune_ok and abs(beta) < MATE_BOUND:
        # Reverse futility pruning: near the leaves, if the static eval beats beta by a margin
        # that grows with depth, assume the opponent can't recover and cut.
        if USE_RFP and depth <= RFP_DEPTH:
            margin = RFP_MARGIN * depth - (RFP_IMPROVING if improving else 0)
            if static - margin >= beta:
                return static
        # Null-move pruning: not after a null move, not with pawns only (zugzwang).
        stack = board.move_stack
        if (USE_NMP and depth >= NMP_MIN_DEPTH and static >= beta and stack and stack[-1]
                and (board.knights | board.bishops | board.rooks | board.queens)
                & board.occupied_co[board.turn]):
            r = NMP_BASE + depth // NMP_DIV
            board.push(chess.Move.null())
            PATH.append(key)
            try:
                s = -negamax(board, depth - 1 - r, -beta, -beta + 1, ply + 1, False)
            finally:
                PATH.pop()
                board.pop()
            if s >= beta:
                return beta if s >= MATE_BOUND else s   # don't trust a mate score from a null line
            if USE_MTEXT and s <= -MATE_BOUND and not MTP[ply]:
                depth += 1                 # Q9: passing gets us mated: look one ply deeper here
                MTP[ply + 1] = 1           # MTP[ply] is the parent's flag for this ply; children see ply + 1
                MT_FIRES[0] += 1

    a0 = alpha
    best = -INF
    best_move = 0
    searched = 0
    quiets = []
    killers = KILLERS[ply]
    is_capture = board.is_capture
    PATH.append(key)
    try:
        # The TT move is tried before the move list is even generated: it often cuts off at once.
        first = None
        if tt_move:
            m = dec(tt_move)
            if board.is_legal(m):
                first = m
        batch = [first] if first is not None else []
        cinfo = None                   # check_info(board), computed when first needed
        generated = False
        cut = False
        while True:
            for m in batch:
                quiet = not m.promotion and not is_capture(m)
                checks = None
                # Q6: shallow SEE pruning of clearly losing captures
                if USE_FSEE and prune_ok and searched and depth <= 2 and not quiet and not m.promotion:
                    att = SEE_VAL[board.piece_type_at(m.from_square)]
                    vic = SEE_VAL[board.piece_type_at(m.to_square) or chess.PAWN]
                    if att > vic and see(board, m) < -FSEE_MARGIN * depth:
                        continue
                # Futility pruning: a quiet move that doesn't give check can't lift a static
                # eval this far below alpha within the remaining depth.
                if (USE_FUT and prune_ok and quiet and depth <= FUT_DEPTH and best > -MATE_BOUND
                        and static + FUT_MARGIN * depth <= alpha):
                    if cinfo is None:
                        cinfo = check_info(board)
                    checks = gives_check(board, m, cinfo)
                    if not checks:
                        continue
                # Late move reductions (p1-07): late quiet non-check, non-killer moves; fail high re-searches.
                r = 0
                if (USE_LMR and quiet and depth >= LMR_MIN_DEPTH and searched >= (3 if pv else 2)
                        and enc(m) not in killers):
                    if checks is None:
                        if STANDARD:
                            if cinfo is None:
                                cinfo = check_info(board)
                            checks = gives_check(board, m, cinfo)
                        else:
                            checks = board.gives_check(m)
                    if not checks:
                        r = LMR[min(depth, 63)][min(searched, 63)] + (0 if pv else 1) - improving
                        if USE_HLMR:       # Q4: history-good quiets one ply less, history-bad one more
                            h = HISTORY[board.turn][m.from_square][m.to_square]
                            r -= max(-1, min(1, int(h / LMR_HIST_DIV)))
                        r = max(0, min(r, depth - 2, 1 if depth < LMR_SHALLOW else depth))
                board.push(m)
                try:
                    if searched == 0:
                        s = -negamax(board, depth - 1, -beta, -alpha, ply + 1, pv)
                    elif r > 0:
                        s = -negamax(board, depth - 1 - r, -alpha - 1, -alpha, ply + 1, False)
                        if s > alpha:
                            s = -negamax(board, depth - 1, -beta, -alpha, ply + 1, False)
                    else:
                        s = -negamax(board, depth - 1, -beta, -alpha, ply + 1, False)
                finally:
                    board.pop()
                searched += 1
                if s > best:
                    best = s
                    best_move = enc(m)
                    if s > alpha:
                        alpha = s
                        if alpha >= beta:
                            if quiet:
                                # Killers and history remember quiet moves that refuted a position.
                                if best_move != killers[0]:
                                    killers[1] = killers[0]
                                    killers[0] = best_move
                                bonus = depth * depth
                                hist = HISTORY[board.turn]
                                _hist_add(hist, m, bonus)
                                for q in quiets:
                                    _hist_add(hist, q, -bonus)
                            cut = True
                            break
                if quiet:
                    quiets.append(m)
            if cut or generated:
                break
            generated = True
            batch = [m for m in board.legal_moves if m != first]
            if not batch:
                if searched == 0:
                    return terminal_score(board, ply)
                break
            batch = order_moves(board, batch, ply)
    finally:
        PATH.pop()

    flag = LOWER if best >= beta else EXACT if best > a0 else UPPER
    old = TT[slot]
    # Replace empty slots, the same position, entries from older searches, or shallower ones.
    if old is None or old[0] == key or old[5] != GEN or depth >= old[1]:
        # USE_TT_KEEP: an upper bound's "best" move is only the least bad of moves that all failed
        # low, so a stored move from an earlier search of the same position is kept instead.
        if USE_TT_KEEP and flag == UPPER and old is not None and old[0] == key:
            best_move = old[4]
        TT[slot] = (key, depth, flag, to_tt(best, ply), best_move, GEN,
                    static if clock_ok and not in_check else None)
    return best


def _root(board, root_moves, depth, alpha, beta, result, scores):
    """One iteration over the root moves. A root move whose search finished at this depth
    with a score above every other finished move is adopted at once, so even an iteration
    cut short by the clock can improve the answer. An interrupted move is never adopted."""
    best = -INF
    best_move = None
    for m in root_moves:
        board.push(m)
        try:
            if best_move is None:
                s = -negamax(board, depth - 1, -beta, -alpha, 1, True)
            else:
                s = -negamax(board, depth - 1, -beta, -alpha, 1, False)
        finally:
            board.pop()
        scores[m] = s
        if s > best:
            best, best_move = s, m
        if s > alpha:
            alpha = s
            result["move"], result["score"] = m, s
            if alpha >= beta:
                break
    return best, best_move


def _panic(on):
    """P1: switch the running search's deadline between normal and panic."""
    global HARD, _CHK
    HARD = _PANIC[1] if on else _PANIC[0]
    _CHK = NODES + 1                   # re-read the clock against the new deadline at the next node
    if on:
        LAST_INFO["panic"] = LAST_INFO.get("panic", 0) + 1


def _build_rep(board):
    """REP = keys of the earlier game positions that can still recur: walk back through the
    move history up to the last capture or pawn move (the halfmove clock counts them)."""
    global KEY, STANDARD
    STANDARD = type(board) in (chess.Board, FastBoard)
    KEY = _key_fast if type(board) is FastBoard else _key_std if STANDARD else _key_any
    REP.clear()
    b = board.copy()
    for _ in range(min(b.halfmove_clock, len(b.move_stack))):
        b.pop()
        REP.add(KEY(b))


def _iterate(board, root_moves, result, max_depth):
    """Iterative deepening: search depth 1, 2, 3... Each iteration fills the TT, killers and
    history that make the next one cheaper, and leaves a finished answer behind."""
    key = KEY(board)
    PATH.clear()
    PATH.append(key)
    # Root order: TT move first, then captures (MVV-LVA), then the rest.
    root_moves[:] = order_moves(board, root_moves, 0)
    entry = TT[key & TT_MASK]
    if entry is not None and entry[0] == key and entry[4]:
        m = dec(entry[4])
        if m in root_moves:
            root_moves.remove(m)
            root_moves.insert(0, m)
    ROOT_SCORES.clear()
    prev = None
    for depth in range(1, max_depth + 1):
        scores = {}
        alpha, beta = -INF, INF
        delta = ASP_WINDOW
        # Aspiration windows: expect this iteration's score near the last one and search a
        # narrow window around it (more cutoffs); widen x4 on a miss, full window after 3.
        if USE_ASP and depth >= 4 and prev is not None and abs(prev) < MATE_BOUND:
            alpha, beta = prev - delta, prev + delta
        fails = 0
        while True:
            score, move = _root(board, root_moves, depth, alpha, beta, result, scores)
            if alpha < score < beta:
                break
            if score <= alpha and _PANIC[2] and depth >= 5:
                _panic(True)               # P1: the root failed low: take extra time
            fails += 1
            delta *= 4
            if score <= alpha:
                alpha = -INF if fails >= 3 else max(-INF, prev - delta)
            else:
                beta = INF if fails >= 3 else min(INF, prev + delta)
                root_moves.remove(move)    # the move that failed high goes first in the re-search
                root_moves.insert(0, move)
        if _PANIC[2] and depth >= 5 and prev is not None:
            if score <= prev - PANIC_DROP:
                if LAST_INFO.get("panic_ref") is None:
                    LAST_INFO["panic_ref"] = prev
                _panic(True)
            elif LAST_INFO.get("panic_ref") is not None and score >= LAST_INFO["panic_ref"] - PANIC_DROP:
                _panic(False)              # recovered: back to the normal deadline
        prev = score
        ROOT_SCORES.clear()
        ROOT_SCORES.update(scores)
        result["move"], result["score"], result["depth"], result["nodes"] = move, score, depth, NODES
        root_moves.remove(move)        # the best move is searched first next time
        root_moves.insert(0, move)
        TT[key & TT_MASK] = (key, depth, EXACT, score, enc(move), GEN, None)


def search(board, root_moves, result, hard_deadline, soft_deadline):
    """Find the best move; result["move"] always holds the best legal root move so far."""
    global GEN, NODES, HARD, _CAP, _CHK
    GEN += 1
    NODES = _CHK = 0
    HARD = hard_deadline
    _CAP = NODE_LIMIT if NODE_LIMIT is not None else 1 << 62
    for k in KILLERS:
        k[0] = k[1] = 0
    for side in HISTORY:               # age the history: older evidence counts half
        for row in side:
            row[:] = [h // 2 if h >= 0 else -(-h // 2) for h in row]
    _build_rep(board)
    MTP[1] = 0
    try:
        _iterate(board, root_moves, result, MAX_PLY - 1)
    finally:
        result["nodes"] = NODES


def bench_search(board, depth):
    """Deterministic fixed-depth search for tools/bench.py: fresh tables, no time limit.
    Returns (best_move, score, nodes)."""
    global GEN, NODES, HARD, _CAP, _CHK
    if USE_FASTBOARD and type(board) is chess.Board:
        board = FastBoard.from_board(board)
    TT[:] = [None] * TT_SIZE
    GEN, NODES, HARD, _CAP, _CHK = 1, 0, float("inf"), 1 << 62, 0
    for k in KILLERS:
        k[0] = k[1] = 0
    for side in HISTORY:
        for row in side:
            row[:] = [0] * 64
    _build_rep(board)
    result = {}
    _iterate(board, list(board.legal_moves), result, depth)
    return result["move"], result["score"], NODES


# ===== ENTRY POINT =====

def _draws_at_once(board, m):
    """Does playing m end the game in a draw right away (stalemate, dead position,
    threefold repetition, 50-move rule, 200-ply limit)? A decisive ending comes first: a
    mate on the move that reaches a limit still wins (the referee checks mate first)."""
    b = board.copy()
    b.push(m)
    o = b.outcome()                    # mate, stalemate, insufficient material, variant ends
    if o is not None:
        return o.winner is None
    return b.is_repetition(3) or b.halfmove_clock >= 100 or b.ply() >= 200


def _draw_guard(board, move, score):
    """Root draw guard: when winning, avoid a move that draws at once (docs/ENGINE.md)."""
    if not _draws_at_once(board, move):
        return move
    for m, s in sorted(ROOT_SCORES.items(), key=itemgetter(1), reverse=True):
        if m != move and s >= score - GUARD_LOSS and not _draws_at_once(board, m):
            return m
    return move


def _use_r2():
    """R2a: Round 2 (time_limit >= 0.45 s): put in the values fitted at 0.5 s, once per game."""
    global RFP_MARGIN, RFP_IMPROVING, NMP_BASE, NMP_DIV, FUT_MARGIN, LMR_BASE, LMR_DIV, LMR_SHALLOW
    global IIR_DEPTH, DELTA_MARGIN, CONTEMPT, TEMPO, EVAL_SCALE_MOB, EVAL_SCALE_KING, EVAL_SCALE_PAWNS
    global EVAL_SCALE_PASSED, EVAL_SCALE_SHELTER, ASP_WINDOW, QS_CHECK_MARGIN
    p = R2_PARAMS
    RFP_MARGIN = p.get("RFP_MARGIN", RFP_MARGIN)
    RFP_IMPROVING = p.get("RFP_IMPROVING", RFP_IMPROVING)
    NMP_BASE = p.get("NMP_BASE", NMP_BASE)
    NMP_DIV = p.get("NMP_DIV", NMP_DIV)
    FUT_MARGIN = p.get("FUT_MARGIN", FUT_MARGIN)
    LMR_BASE = p.get("LMR_BASE", LMR_BASE)
    LMR_DIV = p.get("LMR_DIV", LMR_DIV)
    LMR_SHALLOW = p.get("LMR_SHALLOW", LMR_SHALLOW)
    IIR_DEPTH = p.get("IIR_DEPTH", IIR_DEPTH)
    DELTA_MARGIN = p.get("DELTA_MARGIN", DELTA_MARGIN)
    ASP_WINDOW = p.get("ASP_WINDOW", ASP_WINDOW)
    QS_CHECK_MARGIN = p.get("QS_CHECK_MARGIN", QS_CHECK_MARGIN)
    CONTEMPT = p.get("CONTEMPT", CONTEMPT)
    TEMPO = p.get("TEMPO", TEMPO)
    EVAL_SCALE_MOB = p.get("EVAL_SCALE_MOB", EVAL_SCALE_MOB)
    EVAL_SCALE_KING = p.get("EVAL_SCALE_KING", EVAL_SCALE_KING)
    EVAL_SCALE_PAWNS = p.get("EVAL_SCALE_PAWNS", EVAL_SCALE_PAWNS)
    EVAL_SCALE_PASSED = p.get("EVAL_SCALE_PASSED", EVAL_SCALE_PASSED)
    EVAL_SCALE_SHELTER = p.get("EVAL_SCALE_SHELTER", EVAL_SCALE_SHELTER)
    R2_PARAMS.clear()                   # applied: later moves skip this
    on_options_changed()                # the LMR table from LMR_BASE / LMR_DIV (evaluate reads the scales directly)


def get_move(board: chess.Board, time_limit: float) -> chess.Move:
    if R2_PARAMS and time_limit >= 0.45:
        _use_r2()
    if USE_FASTBOARD and type(board) is chess.Board:
        start = time.perf_counter()
        try:
            # the clock started before the copy: from_board's time counts against this move's deadline
            move = _choose_move(FastBoard.from_board(board), time_limit, start)
            if "error" not in LAST_INFO and "fallback" not in LAST_INFO and move in board.legal_moves:
                return move
        except Exception:
            pass
        # The fast answer was rejected. With at least half the time left, search again on the
        # referee's board; otherwise play the best move of the last finished iteration that is
        # legal on the referee's board (a full re-search would only have the margin left).
        left = time_limit - (time.perf_counter() - start)
        legal = list(board.legal_moves)
        move = None
        if left >= time_limit / 2:
            move = _choose_move(board.copy(), left)
        else:
            for m, _ in sorted(ROOT_SCORES.items(), key=itemgetter(1), reverse=True):
                if m in legal:
                    move = m
                    break
        if move not in legal:
            move = legal[0]
        LAST_INFO["fast_fallback"] = True   # set after the re-search (it clears LAST_INFO)
        return move
    return _choose_move(board, time_limit)


def _choose_move(board, time_limit, start=None):
    global LAST_ROOT_SCORE
    if start is None:
        start = time.perf_counter()
    hard_deadline = start + min(HARD_STOP * time_limit, time_limit - HARD_MARGIN)
    soft_deadline = start + SOFT_STOP * time_limit
    if USE_WINCONT:                     # Q7: fixed for the whole move
        last = LAST_ROOT_SCORE
        _CONT[0] = CONTEMPT if last is None or last <= 150 else CONTEMPT + min(25, (last - 150) // 8)
    # P1: panic deadline limit - (HARD_MARGIN - 10 ms), never closer than 20 ms to the limit
    _PANIC[0], _PANIC[1] = hard_deadline, max(hard_deadline, start + time_limit - max(0.020, HARD_MARGIN - 0.010))
    _PANIC[2] = USE_PANIC

    root_moves = list(board.legal_moves)
    if not root_moves:                  # never happens: the referee only asks while the game is on
        return chess.Move.null()

    result = {"move": root_moves[0]}    # a legal answer exists from the first microsecond
    sticky = LAST_INFO.get("fast_fallback")
    LAST_INFO.clear()
    if sticky:                          # a FastBoard fallback stays recorded for the whole game
        LAST_INFO["fast_fallback"] = True
    stack_size = len(board.move_stack)
    _SEEN[0] = _SEEN[1] = 0.0
    try:
        if len(root_moves) > 1:
            search(board, root_moves, result, hard_deadline, soft_deadline)
            _PANIC[2] = False
        else:
            _PANIC[2] = False
            # Forced move: spend the time searching the opponent's reply instead, which
            # fills the transposition table for our next move.
            board.push(root_moves[0])
            replies = list(board.legal_moves)
            if replies:
                search(board, replies, {}, hard_deadline, soft_deadline)
    except OutOfTime:
        pass
    except Exception as exc:            # a bug in the search must never cost the game
        LAST_INFO["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        while len(board.move_stack) > stack_size:   # undo whatever the search left pushed
            board.pop()

    move = result.get("move")
    if move in root_moves and len(root_moves) > 1 and result.get("score", 0) >= GUARD_SCORE:
        move = _draw_guard(board, move, result["score"])
    if move not in root_moves:          # null move, stale table move, hash collision...
        move = root_moves[0]
        LAST_INFO["fallback"] = True
    for key in ("depth", "nodes", "score"):
        if key in result:
            LAST_INFO[key] = result[key]
    _PANIC[2] = False
    if isinstance(result.get("score"), int):
        LAST_ROOT_SCORE = result["score"]
    end = time.perf_counter()
    LAST_INFO["seconds"] = end - start
    if _SEEN[1]:                       # S0c: deadline seen how late (slow node or stall), and time after it
        LAST_INFO["late_ms"] = round(1000 * (_SEEN[1] - hard_deadline), 2)
        LAST_INFO["gap_ms"] = round(1000 * (_SEEN[1] - _SEEN[0]), 2)
        LAST_INFO["post_ms"] = round(1000 * (end - _SEEN[1]), 2)
    return move


def _warm_up():
    """p1-16: one short search at import, then every table reset (docs/ENGINE.md, "_warm_up")."""
    global GEN
    if WARM_UP <= 0:
        return
    board = chess.Board("r1bq1rk1/pp2bppp/2n1pn2/2pp4/3P4/2PBPN2/PP1N1PPP/R1BQ1RK1 w - - 0 8", chess960=True)
    get_move(board, WARM_UP + HARD_MARGIN)
    TT[:] = [None] * TT_SIZE
    GEN = 0
    for k in KILLERS:
        k[0] = k[1] = 0
    for side in HISTORY:
        for row in side:
            row[:] = [0] * 64
    STATIC[:] = [0] * len(STATIC)
    ROOT_SCORES.clear()
    LAST_INFO.clear()


_warm_up()
