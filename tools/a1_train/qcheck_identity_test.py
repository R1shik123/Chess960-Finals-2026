import random, time, importlib.util, chess
spec = importlib.util.spec_from_file_location("bot", "./my_bot/bot.py"); bot = importlib.util.module_from_spec(spec); spec.loader.exec_module(bot)
rng = random.Random(77); pos = []
for g in range(400):
    b = chess.Board.from_chess960_pos(rng.randrange(960)); b.chess960 = True
    for _ in range(rng.randrange(0, 160)):
        ms = list(b.legal_moves)
        if not ms or b.is_game_over(): break
        b.push(rng.choice(ms))
        if not b.is_check(): pos.append(bot.Core(b))
for fen in ("6k1/8/8/8/8/8/1Q6/6K1 w - - 0 1", "8/8/4k3/8/8/2Q5/8/4K3 w - - 0 1", "6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1"):
    pos.append(bot.Core(chess.Board(fen, chess960=True)))
bad = 0; nchk = 0
for c in pos:
    bot.USE_QCHECK_GEN = False; a = bot._c_quiet_checks(c)
    bot.USE_QCHECK_GEN = True;  b2 = bot._c_quiet_checks(c)
    nchk += len(a)
    if a != b2: bad += 1
print(f"positions {len(pos)}, quiet checks {nchk}, list mismatches (order included) {bad}")
for flag in (False, True):
    bot.USE_QCHECK_GEN = flag; t = time.perf_counter()
    for _ in range(3):
        for c in pos: bot._c_quiet_checks(c)
    print(f"USE_QCHECK_GEN={flag}: {(time.perf_counter() - t) / (3 * len(pos)) * 1e6:.1f} us per call")
