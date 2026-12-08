"""Two of the offline suites from the data plan, built from the 5,560 archived games with the CURRENT bot:
1. ply-6 / ply-8 balanced Chess960 opening suite (|score| <= 80 at 1,500 nodes), unique FENs;
2. conversion-audit suite: positions where our side stood >= +300 (static, confirmed by a 1,500-node search) and did
   not win the game. Our side = any player whose name isn't Stockfish."""
import gzip, glob, csv, time, importlib.util, chess, chess.pgn
spec = importlib.util.spec_from_file_location("bot", "./my_bot/bot.py"); bot = importlib.util.module_from_spec(spec); spec.loader.exec_module(bot)
bot.NODE_LIMIT = 1500
def score_white(b):
    bot.get_move(b, 30.0); s = bot.LAST_INFO.get("score", 0); return s if b.turn else -s
openings, conv = {}, []
t0 = time.time()
for f in sorted(glob.glob("runs/a1_train/pgn/*.pgn.gz")):
    with gzip.open(f, "rt", errors="replace") as fh:
        while True:
            g = chess.pgn.read_game(fh)
            if g is None: break
            res = g.headers.get("Result"); wn, bn = g.headers.get("White", ""), g.headers.get("Black", "")
            ours = [c for c, n in ((True, wn), (False, bn)) if "stockfish" not in n.lower()]
            b = g.board(); flagged = set()
            for i, mv in enumerate(g.mainline_moves()):
                b.push(mv); ply = i + 1
                if ply in (6, 8) and not b.is_check():
                    openings.setdefault(b.fen(), None)
                if ply >= 30 and ply % 2 == 0 and not b.is_check() and not b.is_game_over():
                    e = bot.evaluate(bot.Core(b)); e = e if b.turn else -e
                    for side in ours:
                        if side in flagged: continue
                        won = (res == "1-0" and side) or (res == "0-1" and not side)
                        if not won and (e if side else -e) >= 300:
                            conv.append((b.fen(), "white" if side else "black", res, ply)); flagged.add(side)
print(f"scan done in {time.time() - t0:.0f} s: {len(openings)} opening FENs, {len(conv)} conversion candidates")
keep = []
for fen in list(openings)[:4000]:
    s = score_white(chess.Board(fen, chess960=True))
    if abs(s) <= 80: keep.append(fen)
with open("runs/a1_train/chess960_ply68.epd", "w") as fh:
    fh.write("".join(" ".join(f.split()[:4]) + f' c0 "ply6-8 balanced, |score| <= 80 at 1500 nodes";\n' for f in keep))
conf = []
for fen, side, res, ply in conv:
    s = score_white(chess.Board(fen, chess960=True))
    if (s if side == "white" else -s) >= 300: conf.append((fen, side, res, ply, s))
with open("runs/a1_train/conversion_audit.epd", "w") as fh:
    for fen, side, res, ply, s in conf:
        fh.write(" ".join(fen.split()[:4]) + f' c0 "ours={side} result={res} ply={ply} score_white={s}";\n')
print(f"opening suite: {len(keep)} of {min(4000, len(openings))} checked FENs balanced | conversion audit: {len(conf)} of {len(conv)} confirmed | {time.time() - t0:.0f} s")
