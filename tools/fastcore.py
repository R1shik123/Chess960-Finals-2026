"""
fastcore: our own Chess960 board core for the search (S3, A1, 8 Dec). Pure Python 3.11, no allocations per node
beyond small ints and one undo tuple.

Squares 0..63 (a1 = 0). Pieces: 1 P, 2 N, 3 B, 4 R, 5 Q, 6 K; colour 0 white, 1 black; mailbox code = colour * 8 + type.
Moves are ints: from | to << 6 | promo << 12 | flag << 15 with flag 0 normal, 1 castling (to = the rook's square,
python-chess's Chess960 convention), 2 en passant, 3 double push.
Slider attacks use python-chess's own precomputed tables (masked-occupancy lookups).
"""

import random

import chess

BB = [1 << s for s in range(64)]
KN = [chess.BB_KNIGHT_ATTACKS[s] for s in range(64)]
KG = [chess.BB_KING_ATTACKS[s] for s in range(64)]
PA = [[chess.BB_PAWN_ATTACKS[chess.WHITE][s] for s in range(64)], [chess.BB_PAWN_ATTACKS[chess.BLACK][s] for s in range(64)]]
DM, FM, RM = chess.BB_DIAG_MASKS, chess.BB_FILE_MASKS, chess.BB_RANK_MASKS
DA, FA, RA = chess.BB_DIAG_ATTACKS, chess.BB_FILE_ATTACKS, chess.BB_RANK_ATTACKS
BETWEEN = [[chess.between(a, b) for b in range(64)] for a in range(64)]
RANK1, RANK8 = chess.BB_RANK_1, chess.BB_RANK_8

_rng = random.Random(960)
Z_PC = [[_rng.getrandbits(64) for _ in range(64)] for _ in range(16)]
Z_CASTLE = [_rng.getrandbits(64) for _ in range(64)]
Z_EP = [_rng.getrandbits(64) for _ in range(8)]
Z_SIDE = _rng.getrandbits(64)


def bishop_att(s, occ):
    return DA[s][occ & DM[s]]


def rook_att(s, occ):
    return RA[s][occ & RM[s]] | FA[s][occ & FM[s]]


class Core:
    __slots__ = ("bb", "occ", "box", "side", "castle", "ep", "half", "key", "stack")

    def __init__(self, board):
        self.bb = [[0] * 7, [0] * 7]               # bb[colour][type]
        self.occ = [0, 0]
        self.box = [0] * 64
        for s, p in board.piece_map().items():
            c = 0 if p.color else 1
            self.bb[c][p.piece_type] |= BB[s]
            self.occ[c] |= BB[s]
            self.box[s] = c * 8 + p.piece_type
        self.side = 0 if board.turn else 1
        self.castle = board.clean_castling_rights()  # bitboard of rook squares with rights
        self.ep = board.ep_square if board.ep_square is not None and board.has_legal_en_passant() else -1
        self.half = board.halfmove_clock
        self.stack = []
        self.key = self.full_key()

    def full_key(self):
        k = 0
        for s in range(64):
            if self.box[s]:
                k ^= Z_PC[self.box[s]][s]
        c = self.castle
        while c:
            l = c & -c
            k ^= Z_CASTLE[l.bit_length() - 1]
            c ^= l
        if self.ep >= 0:
            k ^= Z_EP[self.ep & 7]
        return k ^ (Z_SIDE if self.side else 0)

    def attacked(self, s, by):
        occ = self.occ[0] | self.occ[1]
        b = self.bb[by]
        return bool((KN[s] & b[2]) or (KG[s] & b[6]) or (PA[by ^ 1][s] & b[1])
                    or (bishop_att(s, occ) & (b[3] | b[5])) or (rook_att(s, occ) & (b[4] | b[5])))

    def king(self, c):
        return self.bb[c][6].bit_length() - 1

    def in_check(self):
        return self.attacked(self.king(self.side), self.side ^ 1)

    def gen(self, captures_only=False):
        """Pseudo-legal moves as ints (castling only when legal to start; legality of the rest via make + check)."""
        c = self.side
        o = c ^ 1
        b = self.bb[c]
        own, opp = self.occ[c], self.occ[o]
        occ = own | opp
        out = []
        ap = out.append
        tgt = opp if captures_only else ~own
        # pawns
        pawns = b[1]
        if c == 0:
            one = (pawns << 8) & ~occ
            two = ((one & chess.BB_RANK_3) << 8) & ~occ
            prom_rank, step = RANK8, 8
        else:
            one = (pawns >> 8) & ~occ
            two = ((one & chess.BB_RANK_6) >> 8) & ~occ
            prom_rank, step = RANK1, -8
        while pawns:
            l = pawns & -pawns
            f = l.bit_length() - 1
            pawns ^= l
            att = PA[c][f] & opp
            while att:
                al = att & -att
                t = al.bit_length() - 1
                att ^= al
                if BB[t] & prom_rank:
                    for pr in (5, 4, 3, 2):
                        ap(f | t << 6 | pr << 12)
                else:
                    ap(f | t << 6)
            if self.ep >= 0 and PA[c][f] & BB[self.ep]:
                ap(f | self.ep << 6 | 2 << 15)
        if not captures_only:
            m = one
            while m:
                l = m & -m
                t = l.bit_length() - 1
                m ^= l
                f = t - step
                if l & prom_rank:
                    for pr in (5, 4, 3, 2):
                        ap(f | t << 6 | pr << 12)
                else:
                    ap(f | t << 6)
            m = two
            while m:
                l = m & -m
                t = l.bit_length() - 1
                m ^= l
                ap((t - 2 * step) | t << 6 | 3 << 15)
        else:
            m = one & prom_rank                    # queen promotions count as tactical moves
            while m:
                l = m & -m
                t = l.bit_length() - 1
                m ^= l
                ap((t - step) | t << 6 | 5 << 12)
        # pieces
        for pt in (2, 3, 4, 5, 6):
            pcs = b[pt]
            while pcs:
                l = pcs & -pcs
                f = l.bit_length() - 1
                pcs ^= l
                if pt == 2:
                    a = KN[f]
                elif pt == 3:
                    a = bishop_att(f, occ)
                elif pt == 4:
                    a = rook_att(f, occ)
                elif pt == 5:
                    a = bishop_att(f, occ) | rook_att(f, occ)
                else:
                    a = KG[f]
                a &= tgt
                while a:
                    al = a & -a
                    a ^= al
                    ap(f | (al.bit_length() - 1) << 6)
        if not captures_only:
            self._castles(out, c, occ)
        return out

    def _castles(self, out, c, occ):
        back = RANK1 if c == 0 else RANK8
        rights = self.castle & back
        if not rights:
            return
        k = self.king(c)
        if not (BB[k] & back):
            return
        o = c ^ 1
        if self.attacked(k, o):
            return
        base = 0 if c == 0 else 56
        while rights:
            l = rights & -rights
            r = l.bit_length() - 1
            rights ^= l
            if r < k:
                kd, rd = base + 2, base + 3        # queenside: king c, rook d
            else:
                kd, rd = base + 6, base + 5        # kingside: king g, rook f
            path = (BETWEEN[k][kd] | BB[kd] | BETWEEN[r][rd] | BB[rd]) & ~(BB[k] | BB[r])
            if path & occ:
                continue
            walk = BETWEEN[k][kd] | BB[kd]
            ok = True
            occ2 = occ & ~BB[r] & ~BB[k]               # rook and king move: attacks through them
            while walk:
                wl = walk & -walk
                ws = wl.bit_length() - 1
                walk ^= wl
                if self._attacked_occ(ws, o, occ2):
                    ok = False
                    break
            if ok and not self._attacked_occ(kd, o, occ2):
                out.append(k | r << 6 | 1 << 15)

    def _attacked_occ(self, s, by, occ):
        b = self.bb[by]
        return bool((KN[s] & b[2]) or (KG[s] & b[6]) or (PA[by ^ 1][s] & b[1])
                    or (bishop_att(s, occ) & (b[3] | b[5])) or (rook_att(s, occ) & (b[4] | b[5])))

    def make(self, m):
        c = self.side
        o = c ^ 1
        f = m & 63
        t = (m >> 6) & 63
        flag = m >> 15
        box, bb, occ = self.box, self.bb, self.occ
        key = self.key
        pc = box[f]
        pt = pc & 7
        cap = 0
        self.stack.append((m, self.castle, self.ep, self.half, key, 0))
        if self.ep >= 0:
            key ^= Z_EP[self.ep & 7]
        self.ep = -1
        if flag == 1:                              # castling: king f, rook t
            base = 0 if c == 0 else 56
            kd, rd = (base + 2, base + 3) if t < f else (base + 6, base + 5)
            rc = c * 8 + 4
            k6, k4 = bb[c][6] & ~BB[f], bb[c][4] & ~BB[t]   # clear-then-set: in Chess960 a piece may stay put
            bb[c][6] = k6 | BB[kd]
            bb[c][4] = k4 | BB[rd]
            occ[c] = (occ[c] & ~(BB[f] | BB[t])) | BB[kd] | BB[rd]
            box[f] = 0
            box[t] = 0
            box[kd] = pc
            box[rd] = rc
            key ^= Z_PC[pc][f] ^ Z_PC[pc][kd] ^ Z_PC[rc][t] ^ Z_PC[rc][rd]
            self.half += 1
        else:
            if flag == 2:                          # en passant
                cs = t - 8 if c == 0 else t + 8
                cap = box[cs]
                bb[o][1] ^= BB[cs]
                occ[o] ^= BB[cs]
                box[cs] = 0
                key ^= Z_PC[cap][cs]
            else:
                cap = box[t]
                if cap:
                    bb[o][cap & 7] ^= BB[t]
                    occ[o] ^= BB[t]
                    key ^= Z_PC[cap][t]
            bb[c][pt] ^= BB[f]
            occ[c] ^= BB[f] | BB[t]
            key ^= Z_PC[pc][f]
            box[f] = 0
            promo = (m >> 12) & 7
            if promo:
                npc = c * 8 + promo
                bb[c][promo] |= BB[t]
                box[t] = npc
                key ^= Z_PC[npc][t]
            else:
                bb[c][pt] |= BB[t]
                box[t] = pc
                key ^= Z_PC[pc][t]
            if flag == 3:                          # double push: ep square only if an enemy pawn can take
                es = (f + t) >> 1
                if PA[c][es] & bb[o][1]:
                    self.ep = es
                    key ^= Z_EP[es & 7]
            self.half = 0 if (pt == 1 or cap) else self.half + 1
        # castling rights: a king move clears its side's rights; a rook leaving or being taken clears that square
        cr = self.castle
        if cr:
            new = cr
            if pt == 6:
                new &= ~(RANK1 if c == 0 else RANK8)
            new &= ~(BB[f] | BB[t])
            if new != cr:
                d = cr ^ new
                while d:
                    l = d & -d
                    key ^= Z_CASTLE[l.bit_length() - 1]
                    d ^= l
                self.castle = new
        if cap:
            self.stack[-1] = self.stack[-1][:5] + (cap,)
        self.side = o
        self.key = key ^ Z_SIDE

    def unmake(self):
        m, castle, ep, half, key, cap = self.stack.pop()
        self.side ^= 1
        c = self.side
        o = c ^ 1
        f = m & 63
        t = (m >> 6) & 63
        flag = m >> 15
        box, bb, occ = self.box, self.bb, self.occ
        if flag == 1:
            base = 0 if c == 0 else 56
            kd, rd = (base + 2, base + 3) if t < f else (base + 6, base + 5)
            bb[c][6] = (bb[c][6] & ~BB[kd]) | BB[f]
            bb[c][4] = (bb[c][4] & ~BB[rd]) | BB[t]
            occ[c] &= ~(BB[kd] | BB[rd])
            occ[c] |= BB[f] | BB[t]
            box[kd] = 0
            box[rd] = 0
            box[f] = c * 8 + 6
            box[t] = c * 8 + 4
        else:
            pc = box[t]
            promo = (m >> 12) & 7
            if promo:
                bb[c][promo] ^= BB[t]
                pc = c * 8 + 1
                bb[c][1] |= BB[f]
            else:
                bb[c][pc & 7] ^= BB[t] | BB[f]
            occ[c] ^= BB[t] | BB[f]
            box[f] = pc
            box[t] = 0
            if cap:
                cs = (t - 8 if c == 0 else t + 8) if flag == 2 else t
                bb[o][cap & 7] |= BB[cs]
                occ[o] |= BB[cs]
                box[cs] = cap
        self.castle, self.ep, self.half, self.key = castle, ep, half, key

    def legal(self):
        """Legal moves (pseudo-legal filtered by make + own-king test)."""
        out = []
        c = self.side
        for m in self.gen():
            self.make(m)
            if not self.attacked(self.king(c), c ^ 1):
                out.append(m)
            self.unmake()
        return out

    @staticmethod
    def to_move(m):
        promo = (m >> 12) & 7
        return chess.Move(m & 63, (m >> 6) & 63, promo or None)


def perft(core, depth):
    if depth == 0:
        return 1
    n = 0
    c = core.side
    for m in core.gen():
        core.make(m)
        if not core.attacked(core.king(c), c ^ 1):
            n += 1 if depth == 1 else perft(core, depth - 1)
        core.unmake()
    return n


# ---- v2 (A1, 8 Dec): helpers the search needs, each checked against python-chess / bot.py in fastcore_test.py ----
SEE_VAL = (0, 100, 320, 330, 500, 900, 20000)
DARK = chess.BB_DARK_SQUARES
LIGHT = chess.BB_LIGHT_SQUARES


def _attackers(self, side, s, occ):
    b = self.bb[side]
    return ((KN[s] & b[2]) | (KG[s] & b[6]) | (PA[side ^ 1][s] & b[1])
            | (bishop_att(s, occ) & (b[3] | b[5])) | (rook_att(s, occ) & (b[4] | b[5])))


def see(self, m):
    """Static exchange evaluation, the same algorithm and values as bot.see (x-rays, least valuable attacker)."""
    f = m & 63
    t = (m >> 6) & 63
    flag = m >> 15
    if flag == 1:
        return 0
    occ = (self.occ[0] | self.occ[1]) ^ BB[f]
    side = self.side
    if flag == 2:
        victim = 100
        occ ^= BB[t - 8 if side == 0 else t + 8]
    else:
        victim = SEE_VAL[self.box[t] & 7]
    promo = (m >> 12) & 7
    gain = [victim + (SEE_VAL[promo] - 100 if promo else 0)]
    on_sq = SEE_VAL[promo or (self.box[f] & 7)]
    side ^= 1
    while True:
        att = _attackers(self, side, t, occ) & occ
        if not att:
            break
        b = self.bb[side]
        for pt in range(1, 7):
            x = att & b[pt]
            if x:
                break
        gain.append(on_sq - gain[-1])
        on_sq = SEE_VAL[pt]
        occ ^= x & -x
        side ^= 1
    for i in range(len(gain) - 1, 0, -1):
        gain[i - 1] = -max(-gain[i - 1], gain[i])
    return gain[0]


def gives_check(self, m):
    """Does pseudo-legal move m give check? (make / test / unmake: cheap on Core)."""
    self.make(m)
    r = self.attacked(self.king(self.side), self.side ^ 1)
    self.unmake()
    return r


def is_capture(self, m):
    return bool((m >> 15) == 2 or ((m >> 15) != 1 and self.box[(m >> 6) & 63]))


def make_null(self):
    self.stack.append((-1, self.castle, self.ep, self.half, self.key, 0))
    key = self.key
    if self.ep >= 0:
        key ^= Z_EP[self.ep & 7]
        self.ep = -1
    self.half += 1
    self.side ^= 1
    self.key = key ^ Z_SIDE


def unmake_null(self):
    _, self.castle, self.ep, self.half, self.key, _ = self.stack.pop()
    self.side ^= 1


def has_non_pawn(self, c):
    b = self.bb[c]
    return bool(b[2] | b[3] | b[4] | b[5])


def _insufficient(self, c):
    """python-chess's has_insufficient_material(colour), ported exactly."""
    o = c ^ 1
    b, bo = self.bb[c], self.bb[o]
    if self.occ[c] & (b[1] | b[4] | b[5]):
        return False
    if b[2]:
        return self.occ[c].bit_count() <= 2 and not (self.occ[o] & ~bo[6] & ~bo[5])
    if b[3]:
        bishops = b[3] | bo[3]
        same_colour = (not bishops & DARK) or (not bishops & LIGHT)
        return same_colour and not (b[1] | bo[1]) and not (b[2] | bo[2])
    return True


def insufficient_material(self):
    return _insufficient(self, 0) and _insufficient(self, 1)


for _f in (see, gives_check, is_capture, make_null, unmake_null, has_non_pawn, insufficient_material):
    setattr(Core, _f.__name__, _f)
