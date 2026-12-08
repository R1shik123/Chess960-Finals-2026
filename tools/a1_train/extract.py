"""Quiet positions from the archived games: ply >= 16, not in check, no capture that wins material (SEE > 0),
up to 6 per game, with the game result from White's view. Output: positions.csv (game, fen, result)."""
import gzip, glob, random, csv, importlib.util, chess, chess.pgn
spec = importlib.util.spec_from_file_location("bot", "./my_bot/bot.py"); bot = importlib.util.module_from_spec(spec); spec.loader.exec_module(bot)
rng = random.Random(42); out = []; gid = 0
RES = {"1-0": 1.0, "0-1": 0.0, "1/2-1/2": 0.5}
for f in sorted(glob.glob("runs/a1_train/pgn/*.pgn.gz")):
    with gzip.open(f, "rt", errors="replace") as fh:
        while True:
            g = chess.pgn.read_game(fh)
            if g is None: break
            r = RES.get(g.headers.get("Result"))
            if r is None: continue
            gid += 1
            b = g.board(); cands = []
            for i, mv in enumerate(g.mainline_moves()):
                b.push(mv)
                if i + 1 >= 16 and not b.is_check() and not b.is_game_over() and len(b.piece_map()) > 4:
                    if not any(b.is_capture(m) and bot.see(b, m) > 0 for m in b.legal_moves):
                        cands.append(b.fen())
            for fen in rng.sample(cands, min(6, len(cands))):
                out.append((gid, fen, r))
with open("runs/a1_train/positions.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerows(out)
print("games", gid, "positions", len(out))
