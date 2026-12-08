import chess, chess.engine, chess.pgn, random, time, importlib.util, subprocess, sys, os
ELO, LIMIT, NGAMES, BUDGET = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), 270
commit = subprocess.run(["git", "-C", "/home/claude/live", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
spec = importlib.util.spec_from_file_location("bot", "./my_bot/bot.py"); bot = importlib.util.module_from_spec(spec); spec.loader.exec_module(bot)
sf = chess.engine.SimpleEngine.popen_uci("/usr/games/stockfish")
sf.configure({"UCI_LimitStrength": True, "UCI_Elo": ELO, "Threads": 1, "Hash": 16})
starts = [" ".join(l.split()[:4]) + " 0 1" for l in open("./tools/books/chess960_holdout.epd")]
rng = random.Random(int(time.time())); t0 = time.time(); n = 0
while n < NGAMES and time.time() - t0 < BUDGET:
    fen = rng.choice(starts); ours_white = rng.random() < 0.5
    b = chess.Board(fen, chess960=True); g = chess.pgn.Game(); g.setup(b); node = g
    while not b.is_game_over(claim_draw=False) and b.ply() < 200:
        if b.turn == ours_white:
            t = time.perf_counter(); m = bot.get_move(b.copy(), LIMIT); dt = time.perf_counter() - t
            inf = bot.LAST_INFO; cmt = f"ours {inf.get('score', '?')} cp d{inf.get('depth', '?')} {inf.get('nodes', '?')} nodes {dt*1000:.0f} ms"
        else:
            r = sf.play(b, chess.engine.Limit(time=LIMIT / 2)); m = r.move; cmt = ""
        b.push(m); node = node.add_variation(m)
        if cmt: node.comment = cmt
    res = b.result(claim_draw=False) if b.is_game_over(claim_draw=False) else "1/2-1/2"
    g.headers.update({"Event": f"A1 sandbox: main {commit} vs Stockfish 16 UCI_Elo {ELO}", "White": f"YSL main {commit}" if ours_white else f"stockfish{ELO}",
                      "Black": f"stockfish{ELO}" if ours_white else f"YSL main {commit}", "Result": res, "TimeControl": f"{LIMIT}s/move (Stockfish {LIMIT/2}s)", "Variant": "Chess960"})
    lost = (res == "0-1" and ours_white) or (res == "1-0" and not ours_white)
    with open("docs/analysis/a1_pilot_all.pgn", "a") as fh: print(g, file=fh, end="\n\n")
    if lost:
        with open("docs/analysis/a1_pilot_losses.pgn", "a") as fh: print(g, file=fh, end="\n\n")
    n += 1; print(f"game {n}: {'White' if ours_white else 'Black'} -> {res}{'  LOSS' if lost else ''}, {b.ply()} plies", flush=True)
sf.quit()
