"""fastcore checks: perft(3) vs python-chess on 40 positions, legal-move sets + incremental key over random
Chess960 games, and perft(4) speed vs python-chess. Run: python tools/fastcore_test.py"""
import sys, time, random
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chess
from fastcore import Core, perft

def pc_perft(b, d):
    if d == 0: return 1
    n = 0
    for m in b.legal_moves:
        b.push(m); n += pc_perft(b, d - 1); b.pop()
    return n

rng = random.Random(7)
boards = [chess.Board.from_chess960_pos(i) for i in rng.sample(range(960), 12)]
for g in range(30):                       # positions from random games: lost rights, ep, promotions
    b = chess.Board.from_chess960_pos(rng.randrange(960))
    for _ in range(rng.randrange(8, 90)):
        ms = list(b.legal_moves)
        if not ms: break
        b.push(rng.choice(ms))
    if not b.is_game_over(): boards.append(b)
bad = 0
for b in boards:
    ref = pc_perft(b.copy(), 3)
    got = perft(Core(b), 3)
    if ref != got:
        bad += 1; print("MISMATCH", b.fen(), ref, got)
print(f"perft(3) on {len(boards)} positions: {len(boards) - bad} equal, {bad} mismatches")
# legal move sets + key consistency along random playouts
mism = 0; plies = 0
for g in range(150):
    b = chess.Board.from_chess960_pos(rng.randrange(960)); c = Core(b)
    while not b.is_game_over() and plies < 10**9:
        want = set(b.legal_moves)
        got = {Core.to_move(m) for m in c.legal()}
        # python-chess writes castling as king->rook in chess960 mode: same convention
        if want != got:
            mism += 1; print("SET MISMATCH", b.fen(), sorted(x.uci() for x in want ^ got)); break
        if c.key != c.full_key(): mism += 1; print("KEY DRIFT", b.fen()); break
        mv = rng.choice(sorted(c.legal()))
        b.push(Core.to_move(mv)); c.make(mv); plies += 1
        if len(b.move_stack) > 200: break
print(f"playouts: {plies} plies, {mism} problems")
# speed: perft 4 from 4 start positions, push/pop at every node in both
tot_pc = tot_fc = 0; n_pc = n_fc = 0
for i in (0, 518, 300, 777):
    b = chess.Board.from_chess960_pos(i)
    t = time.perf_counter(); n_pc += pc_perft(b, 4); tot_pc += time.perf_counter() - t
    c = Core(b); t = time.perf_counter(); n_fc += perft(c, 4); tot_fc += time.perf_counter() - t
print(f"perft(4) x4: python-chess {n_pc} nodes {n_pc/tot_pc:,.0f} n/s | fastcore {n_fc} nodes {n_fc/tot_fc:,.0f} n/s | speed-up {tot_pc/tot_fc:.2f}x")

# ---- v2 helper parity: see vs bot.see, gives_check, is_capture, insufficient material, null move ----
import importlib.util
spec = importlib.util.spec_from_file_location("botmod", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "my_bot", "bot.py"))
botmod = importlib.util.module_from_spec(spec); spec.loader.exec_module(botmod)
rng2 = random.Random(11); n_see = n_gc = n_ins = n_null = 0; bad2 = []
for g in range(120):
    b = chess.Board.from_chess960_pos(rng2.randrange(960)); c = Core(b)
    for ply in range(rng2.randrange(10, 140)):
        ms = c.legal()
        if not ms: break
        for m in ms:
            pm = Core.to_move(m)
            if b.is_capture(pm) != c.is_capture(m): bad2.append(("is_capture", b.fen(), pm.uci()))
            if b.is_capture(pm) and not b.is_castling(pm):
                n_see += 1
                if botmod.see(b, pm) != c.see(m): bad2.append(("see", b.fen(), pm.uci(), botmod.see(b, pm), c.see(m)))
            n_gc += 1
            if b.gives_check(pm) != c.gives_check(m): bad2.append(("gives_check", b.fen(), pm.uci()))
        n_ins += 1
        if b.is_insufficient_material() != c.insufficient_material(): bad2.append(("insufficient", b.fen()))
        if not c.in_check() and rng2.random() < 0.2:
            n_null += 1; b.push(chess.Move.null()); c.make_null()
            if {Core.to_move(x) for x in c.legal()} != set(b.legal_moves) or c.key != c.full_key(): bad2.append(("null", b.fen()))
            b.pop(); c.unmake_null()
        m = rng2.choice(ms); b.push(Core.to_move(m)); c.make(m)
print(f"v2 parity: see {n_see}, gives_check {n_gc}, insufficient {n_ins}, null {n_null} checks; problems: {len(bad2)}", bad2[:3])
