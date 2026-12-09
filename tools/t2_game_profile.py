"""T2-speed E2: the real workload for py-spy: 100 timed 0.25 s get_move calls on positions from self-play on the first
25 tuning starts (as t2_game_nodes.py).  py-spy record -r 1000 -f raw -o game.txt -- python tools/t2_game_profile.py .
Then keep the stacks under timed_moves (t2_spy_summary.py looks for bench_search). Local tooling (daf6), never submitted."""
import sys, chess
from pathlib import Path
BASE = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve(); sys.path.insert(0, str(BASE / "tools"))
from _common import load_bot
starts = [l.split(" c0")[0].strip() for l in open(BASE / "tools/books/chess960_tune.epd") if l.strip()]
gen = load_bot(BASE / "my_bot/bot.py"); gen.NODE_LIMIT = 1000; pos = []
for fen in starts[:25]:
    b = chess.Board(fen + " 0 1", chess960=True)
    for ply in range(1, 41):
        if b.is_game_over(): break
        b.push(gen.get_move(b, 30.0))
        if ply % 10 == 0: pos.append(b.copy())
bot = load_bot(BASE / "my_bot/bot.py")
def timed_moves():
    for b in pos:
        bot.get_move(b.copy(), 0.25)
timed_moves()
