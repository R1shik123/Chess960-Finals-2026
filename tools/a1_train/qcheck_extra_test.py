"""C3 part 2 property test (A1): with USE_QCHECK_EXTRA on, the legal quiet checks must equal python-chess's legal
non-capture checks with no / knight promotion (incl. checking castles), the old list must be an unchanged prefix, and
both generation paths must agree. Usage: python tools/a1_train/qcheck_extra_test.py [bot.py] -> PASS / FAIL"""
import sys, random, importlib.util, chess
path = sys.argv[1] if len(sys.argv) > 1 else "my_bot/bot.py"
spec = importlib.util.spec_from_file_location("bot", path); B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
if not hasattr(B, "USE_QCHECK_EXTRA"):
    print("SKIP: this bot has no USE_QCHECK_EXTRA"); sys.exit(0)
rng = random.Random(5); pos = []
for g in range(300):
    b = chess.Board.from_chess960_pos(rng.randrange(960))
    for _ in range(rng.randrange(0, 200)):
        ms = list(b.legal_moves)
        if not ms or b.is_game_over(): break
        b.push(rng.choice(ms))
        if not b.is_check() and rng.random() < 0.3: pos.append(b.copy())
for f in ("8/4P3/3k4/8/8/8/8/4K3 w - - 0 1", "5k2/8/8/8/8/8/8/4K2R w K - 0 1", "3k4/8/8/8/8/8/8/R3K3 w Q - 0 1"):
    pos.append(chess.Board(f, chess960=True))
bad = 0
for b in pos:
    c = B.Core(b)
    B.USE_QCHECK_EXTRA = False; base = B._c_quiet_checks(c)
    B.USE_QCHECK_EXTRA = True; full = B._c_quiet_checks(c)
    B.USE_QCHECK_GEN = not B.USE_QCHECK_GEN; other = B._c_quiet_checks(c); B.USE_QCHECK_GEN = not B.USE_QCHECK_GEN
    got = set()
    for m in full:
        c.make(m)
        if not c.attacked(c.bb[c.side ^ 1][6].bit_length() - 1, c.side): got.add(B._c_move(m, True).uci())
        c.unmake()
    ref = {m.uci() for m in b.legal_moves if not b.is_capture(m) and not b.is_en_passant(m) and m.promotion in (None, chess.KNIGHT) and b.gives_check(m)}
    bad += got != ref or full[:len(base)] != base or other != full
B.USE_QCHECK_EXTRA = False
print(f"{len(pos)} positions, {bad} failures"); print("PASS" if not bad else "FAIL"); sys.exit(1 if bad else 0)
