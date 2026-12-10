"""Alternate engine order and require fixed-depth move, score and node parity at each clock."""
import argparse
import gc
import json
import sys
import time

from bench import BENCH
from _common import chess960_board, load_bot, resolve_bot


def measure(path, fen, clock, depth):
    engine = load_bot(path)
    try:
        engine._use_r2(clock)
        board = chess960_board(fen)
        start = time.perf_counter_ns()
        move, score, nodes = engine.bench_search(board, depth)
        elapsed = time.perf_counter_ns() - start
        return (move.uci(), score, nodes), elapsed
    finally:
        sys.modules.pop(engine.__name__, None)
        del engine
        gc.collect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent")
    parser.add_argument("candidate")
    parser.add_argument("--depth", type=int, default=5)
    parser.add_argument("--rounds", type=int, choices=(2, 4, 6, 8), default=4)
    args = parser.parse_args()
    paths = [resolve_bot(args.parent), resolve_bot(args.candidate)]
    for clock in (0.25, 0.5):
        elapsed = [0, 0]
        nodes = 0
        for repeat in range(args.rounds):
            for index, (name, fen) in enumerate(BENCH):
                results = [None, None]
                order = (0, 1) if (index + repeat) % 2 == 0 else (1, 0)
                for arm in order:
                    results[arm], ns = measure(paths[arm], fen, clock, args.depth)
                    elapsed[arm] += ns
                if results[0] != results[1]:
                    sys.exit(f"Parity failed at {clock}s on {name}: {results}")
                nodes += results[0][2]
        print(json.dumps(dict(clock=clock, positions=len(BENCH), rounds=args.rounds, nodes=nodes,
                              nps=[round(nodes*1e9/t) for t in elapsed],
                              speedup_pct=round(100*(elapsed[0]/elapsed[1]-1), 2))), flush=True)
