"""T2-speed: how often evaluate() scores a position (same Zobrist key, clock <= 20) already scored in the same
depth-5 bench search, i.e. the most an eval cache could save. Local tooling (improver chat daf6), never submitted.

    python tools/t2_eval_repeats.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import chess960_board, load_bot, resolve_bot  # noqa: E402
import bench  # noqa: E402

calls = repeats = 0
for _, fen in bench.BENCH:
    bot = load_bot(resolve_bot("my_bot"))
    seen, f = set(), bot.evaluate

    def counted(b, _f=f, _seen=seen):
        global calls, repeats
        calls += 1
        k = (b.key, b.half <= 20)
        repeats += k in _seen
        _seen.add(k)
        return _f(b)

    bot.evaluate = counted
    bot.bench_search(chess960_board(fen), 5)
print(f"evaluate calls {calls}, repeats of a position already scored in the same search {repeats} "
      f"({100 * repeats / calls:.1f}%)")
