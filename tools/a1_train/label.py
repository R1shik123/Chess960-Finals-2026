"""Label positions with the current bot's search at NODES nodes (score from White's view). Resumable; stops after
BUDGET seconds so each run fits in one tool call."""
import csv, os, sys, time, importlib.util, chess
NODES, BUDGET = 2000, 270
spec = importlib.util.spec_from_file_location("bot", "./my_bot/bot.py"); bot = importlib.util.module_from_spec(spec); spec.loader.exec_module(bot)
bot.NODE_LIMIT = NODES
rows = list(csv.reader(open("runs/a1_train/positions.csv")))
done = sum(1 for _ in open("runs/a1_train/labels.csv")) if os.path.exists("runs/a1_train/labels.csv") else 0
t0 = time.time(); n = 0
with open("runs/a1_train/labels.csv", "a", newline="") as fh:
    w = csv.writer(fh)
    for gid, fen, res in rows[done:]:
        b = chess.Board(fen, chess960=True)
        bot.get_move(b, 30.0)
        s = bot.LAST_INFO.get("score", 0)
        w.writerow((gid, fen, res, s if b.turn else -s))
        n += 1
        if time.time() - t0 > BUDGET: break
print(f"labelled {n} this run, {done + n} / {len(rows)} total, {n / (time.time() - t0):.1f} positions/s")
